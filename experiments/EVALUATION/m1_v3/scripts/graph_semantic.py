"""M1 v3 — 시맨틱 구조 일치 계산기.

문서를 "필드(노드)와 소속 관계(간선)" 그래프로 보고, 있어야 할 그래프와 같은지만 본다.
값이 맞는지는 보지 않는다(값 정확성은 별도 지표).

보는 것 네 가지
  missing   빠진 필드   : 있어야 할 필드가 이미지에 없다
  extra     남는 필드   : 있어야 할 그래프에 없는 필드·레코드가 이미지에 있다
  relation  틀린 소속   : 필드가 다른 역할·구획·레코드에 붙어 있다
  records   레코드 수   : 1:N 관계의 레코드 개수가 다르다

있어야 할 그래프 = 계약(원천 서식에서 도출한 필드·관계 규칙) + 이 문서의 라벨(레코드 수, 있는 키).
이미지 그래프 = 정렬된 관측(observed: 필드 ID, 관계 대상) + 정렬기가 남긴 "바인딩 없는 화면 항목".

판정: 네 목록이 모두 비면 pass, 하나라도 있으면 fail, 목록은 비었는데 확인 못 한 항목이 있으면 unknown.
"""
import re

VERSION = 'docgen-graph-semantic-v3'


def rx(pattern):
    return re.compile('^' + re.escape(pattern).replace(r'\*', r'([^.]+)') + '$')


def group_of(field_id):
    """'rows.*.kind' -> 'rows', 'a.*.b.*.c' -> 'a' (가장 바깥 반복만 센다)."""
    head, _, _ = field_id.partition('.*')
    return head if '*' in field_id else None


def norm_label(s):
    return re.sub(r'[\s()（）\[\]:·.,_\-]', '', s or '')


def score_graph(contract, observed, label, unbound=(), baseline_labels=frozenset()):
    fields = contract['fields']
    pats = [(f, rx(f['id'])) for f in fields]
    facts = {x['id']: x for x in observed['facts']}
    absent = {a['id'] for a in observed.get('absent', [])}
    complete = bool(observed.get('complete'))
    rel_complete = bool(observed.get('relations_complete'))
    label_keys = set(label)
    out = {'missing': [], 'extra': [], 'relation': [], 'records': [], 'unknown': []}

    def in_contract(k):
        return any(p.match(k) for _, p in pats)

    # 레코드 그룹: 계약의 반복 필드에서
    groups = sorted({g for f, _ in pats if (g := group_of(f['id']))})

    def indices(keys, g):
        r = re.compile('^' + re.escape(g) + r'\.([^.]+)\.')
        return {m.group(1) for k in keys if (m := r.match(k))}

    exp_idx = {g: indices([k for k in label_keys if in_contract(k)], g) for g in groups}
    # 빈 행(값 없는 칸만 있는 행)은 레코드가 아니다: 채워진 칸이 하나라도 있어야 센다
    obs_idx = {g: indices([k for k, v in facts.items() if v.get('state') == 'filled'], g) for g in groups}

    # 1) 빠진 필드: 단일 필수 필드 + 라벨에 있는 레코드의 필수 하위 필드
    expected_nodes = []
    for f, p in pats:
        if not f.get('required'):
            continue
        if '*' not in f['id']:
            expected_nodes.append(f['id'])
        else:
            g = group_of(f['id'])
            for i in sorted(exp_idx.get(g, ())):
                cid = f['id'].replace('*', i, 1)
                if '*' in cid:   # 중첩 반복은 라벨에 있는 키로만 펼친다
                    expected_nodes += [k for k in label_keys if rx(cid).match(k)]
                elif cid in label_keys:   # 라벨에 값이 있는 하위 필드만 있어야 할 노드로 본다
                    expected_nodes.append(cid)
    for k in sorted(set(expected_nodes)):
        if k in facts:
            if facts[k].get('state') == 'unreadable':
                out['unknown'].append({'check': 'missing', 'id': k, 'why': '판독 불가'})
            continue
        if complete or k in absent:
            out['missing'].append({'id': k})
        else:
            out['unknown'].append({'check': 'missing', 'id': k, 'why': '관측이 부분적'})

    # 2) 남는 필드: (a) 관측에 있는데 라벨에 없는 노드  (b) 원본 서식에 없던 이름표가 붙은 화면 항목
    for k, v in facts.items():
        if v.get('state') in ('filled',) and k not in label_keys:
            out['extra'].append({'id': k, 'kind': 'node', 'value': v.get('value')})
    for u in unbound:
        lab = norm_label(u.get('label'))
        val = u.get('value') if u.get('value') is not None else u.get('value_read')
        if not lab or not (val or '').strip() or u.get('state') == 'empty':
            continue
        if lab not in baseline_labels:
            out['extra'].append({'id': u.get('label'), 'kind': 'unbound', 'value': val})

    # 3) 틀린 소속: 관계 규칙별 관측 대상 비교 (빠진 필드는 1)에서 이미 셈)
    reads = {(r['rule_id'], r['field_id']): r for r in observed.get('relations', [])}
    for rule in contract.get('relations', []):
        rp = rx(rule['field'])
        for k in sorted(x for x in facts if rp.match(x)):
            if facts[k].get('state') == 'unreadable':
                continue
            m = rp.match(k)
            target = rule['target']
            if '*' in target:
                target = target.replace('*', m.group(1), 1)
            r = reads.get((rule['id'], k))
            if r is None and facts[k].get('state') != 'filled':
                continue   # 빈 칸(빈 행 포함)은 소속을 따지지 않는다
            if r is None and rel_complete:
                out['relation'].append({'id': k, 'expected': target, 'observed': None})
            elif r is None or r.get('state') != 'observed':
                out['unknown'].append({'check': 'relation', 'id': k, 'why': '소속 근거를 못 읽음'})
            elif r['target'] != target:
                out['relation'].append({'id': k, 'expected': target, 'observed': r['target']})

    # 4) 레코드 수
    for g in groups:
        e, o = len(exp_idx[g]), len(obs_idx[g])
        if e == o:
            continue
        if o < e and not complete:
            out['unknown'].append({'check': 'records', 'id': g, 'why': f'관측이 부분적({o}/{e})'})
        else:
            out['records'].append({'id': g, 'expected': e, 'observed': o})

    flagged = any(out[k] for k in ('missing', 'extra', 'relation', 'records'))
    out['consistency'] = 'fail' if flagged else ('unknown' if out['unknown'] else 'pass')
    out['counts'] = {k: len(out[k]) for k in ('missing', 'extra', 'relation', 'records', 'unknown')}
    out['scope'] = {'nodes': len(set(expected_nodes)), 'relation_rules': len(contract.get('relations', [])),
                    'record_groups': groups}
    out['calculator_version'] = VERSION
    return out
