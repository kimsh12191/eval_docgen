"""층 A: 오라클 관찰값으로 M1 계산기를 실행하고 사전 등록 기대값과 정확히 비교한다.
오라클 = 후보 렌더 DOM 의 data-field → 표시 텍스트(화면 위치 기준 ID), 역할 = 화면 구획(R2 제목 교환 반영)."""
import hashlib, json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXP = HERE.parent
REPO = EXP.parents[3]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(REPO / 'skills/docgen-m1-semantic/scripts'))
from spec import FORMS, role_of
from training_semantic import score_training

OUT = EXP / 'results' / 'layer_a'
OUT.mkdir(parents=True, exist_ok=True)


def pat_rx(p):
    return re.compile('^' + re.escape(p).replace(r'\*', r'([^.]+)') + '$')


def matching_rule(form, key):
    for p in FORMS[form]['fields']:
        m = pat_rx(p).match(key)
        if m:
            return p, m
    return None, None


def contract(form):
    cfg = FORMS[form]
    fields, rels = [], []
    for p, kind in cfg['fields'].items():
        fields.append({'id': p, 'meaning': p, 'kind': kind, 'required': True})
        r = role_of(form, p)
        if r:
            rels.append({'id': p + '.role', 'field': p, 'predicate': 'role_of', 'target': r, 'meaning': 'visible party role'})
        elif '*' in p:
            rels.append({'id': p + '.owner', 'field': p, 'predicate': 'belongs_to', 'target': p.split('.*')[0] + '.*',
                         'meaning': 'visible record owning this value'})
    return {'schema_version': 'docgen-training-contract-v1', 'input_id': form, 'fields': fields, 'relations': rels}


def corrupt(v):
    """결정적 값 손상: 마지막 숫자를 +1, 숫자가 없으면 마지막 글자를 다른 글자로."""
    for i in range(len(v) - 1, -1, -1):
        if v[i].isdigit():
            return v[:i] + str((int(v[i]) + 1) % 10) + v[i + 1:]
    for i in range(len(v) - 1, -1, -1):
        c = v[i]
        if not c.isspace():
            n = chr(ord(c) + 1) if c not in 'zZ힣' else 'a'
            return v[:i] + n + v[i + 1:]
    return v + 'x'


def observed(form, dom, variant, doc_id):
    cfg = FORMS[form]
    swap = {}
    if variant == 'R2' and cfg['R2']['kind'] == 'heading_swap':
        a, b = cfg['R2']['swap_roles']; swap = {a: b, b: a}
    facts, rels = [], []
    for k, v in dom.items():
        p, m = matching_rule(form, k)
        if p is None or not v.strip():
            continue
        facts.append({'id': k, 'state': 'filled', 'value': v, 'page': 1, 'bbox': [0, 0, 1, 1], 'evidence': 'oracle:DOM ' + k})
        r = role_of(form, p)
        if r:
            rels.append({'rule_id': p + '.role', 'field_id': k, 'state': 'observed', 'target': swap.get(r, r),
                         'page': 1, 'bbox': [0, 0, 1, 1], 'evidence': 'oracle:block'})
        elif '*' in p:
            rels.append({'rule_id': p + '.owner', 'field_id': k, 'state': 'observed',
                         'target': p.split('.*')[0] + '.' + m.group(1), 'page': 1, 'bbox': [0, 0, 1, 1], 'evidence': 'oracle:row'})
    return {'schema_version': 'docgen-semantic-v1', 'input_id': form, 'document_id': doc_id, 'complete': True,
            'page_count': 1, 'facts': facts, 'relations_complete': True, 'relations': rels}


def annotation(form, label, doc_id):
    facts = [{'id': k, 'state': 'filled', 'value': v} for k, v in label.items() if matching_rule(form, k)[0]]
    return {'schema_version': 'docgen-semantic-v1', 'input_id': form, 'document_id': doc_id, 'complete': True, 'facts': facts}


def lkeys(keys, k):
    return sorted(keys, key=lambda x: hashlib.sha1(x.encode()).hexdigest())[:k]


def summarize(r):
    se, rl, ag = r['semantic_elements'], r['semantic_relations'], r['image_label_agreement']
    return {'elements': se['consistency'], 'missing': sorted(se['failed']),
            'relations': rl['consistency'], 'relation_failed': sorted((d['field_id'], d['state']) for d in rl.get('failed', [])),
            'f1': ag.get('score'), 'label_failed': sorted(ag.get('failed', {})), 'consistency': r['consistency'], 'status': r['status']}


def main():
    rows, checks = [], []
    sweeps = {}
    for form in FORMS:
        C = contract(form)
        (OUT / f'{form}_contract.json').write_text(json.dumps(C, ensure_ascii=False, indent=1), encoding='utf-8')
        base = json.loads((EXP / f'candidates/{form}/C0/perturbation.json').read_text(encoding='utf-8'))
        base_label = json.loads((EXP / f'candidates/{form}/C0/label.json').read_text(encoding='utf-8'))
        scoped = [k for k in base_label if matching_rule(form, k)[0]]
        n = len(scoped)
        runs = {}
        for v in ['C0', 'I1', 'E1', 'E2', 'R1', 'R2']:
            pert = json.loads((EXP / f'candidates/{form}/{v}/perturbation.json').read_text(encoding='utf-8'))
            label = json.loads((EXP / f'candidates/{form}/{v}/label.json').read_text(encoding='utf-8'))
            runs[v] = (observed(form, pert['dom'], v, f'{form}-{v}'), annotation(form, label, f'{form}-{v}'), pert)
        for v, k in (('L1', 1), ('L2', round(n / 3))):
            obs = observed(form, base['dom'], 'C0', f'{form}-{v}')
            lab = dict(base_label)
            bad = lkeys(scoped, k)
            for key in bad:
                lab[key] = corrupt(lab[key])
            runs[v] = (obs, annotation(form, lab, f'{form}-{v}'), {'corrupted': bad})
        for v, (o, a, pert) in runs.items():
            r = score_training(C, o, a)
            s = summarize(r)
            (OUT / f'{form}_{v}_m1.json').write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding='utf-8')
            nv = len(a['facts'])
            # 사전 등록 기대값
            exp = {'elements': 'pass', 'relations': 'pass', 'f1': 1.0, 'consistency': 'pass', 'missing': []}
            if v in ('E1', 'E2'):
                exp.update(elements='fail', missing=sorted(pert['deleted']), consistency='fail')
                deleted_role = [d for d in pert['deleted'] if role_of(form, matching_rule(form, d)[0]) or '*' in matching_rule(form, d)[0]]
                exp['relations'] = 'fail' if deleted_role else 'pass'
            if v == 'R1':
                exp.update(f1=(nv - 2) / nv, consistency='fail')
            if v == 'R2':
                if FORMS[form]['R2']['kind'] == 'heading_swap':
                    exp.update(relations='fail', consistency='fail')
                else:
                    exp.update(f1=(nv - 6) / nv, consistency='fail')
            if v in ('L1', 'L2'):
                exp.update(f1=(nv - len(pert['corrupted'])) / nv, consistency='fail')
            ok = {key: (abs(s[key] - exp[key]) < 1e-9 if key == 'f1' and s[key] is not None else s[key] == exp[key]) for key in exp}
            rows.append({'form': form, 'variant': v, 'n_label_facts': nv, 'observed': s, 'expected': exp,
                         'match': all(ok.values()), 'mismatched': [k for k, x in ok.items() if not x]})
        # 용량-반응: 삭제 k / 라벨 손상 k = 0..n
        o0, a0, _ = runs['C0'][0], runs['C0'][1], None
        sw = []
        for k in range(0, n + 1):
            dk = set(lkeys(scoped, k))
            oE = dict(o0, facts=[f for f in o0['facts'] if f['id'] not in dk], relations=[x for x in o0['relations'] if x['field_id'] not in dk])
            aE = dict(a0, facts=[f for f in a0['facts'] if f['id'] not in dk])
            rE = summarize(score_training(C, oE, aE))
            lab = {f['id']: f['value'] for f in a0['facts']}
            for key in dk:
                lab[key] = corrupt(lab[key])
            rL = summarize(score_training(C, o0, annotation(form, lab, a0['document_id'])))
            sw.append({'k': k, 'E_missing': len(rE['missing']), 'E_f1': rE['f1'], 'L_f1': rL['f1'], 'L_expected': (n - k) / n})
        sweeps[form] = {'n': n, 'points': sw,
                        'E_missing_equals_k': all(p['E_missing'] == p['k'] or ('*' in str(p)) for p in sw),
                        'L_exact': all(p['L_f1'] is not None and abs(p['L_f1'] - p['L_expected']) < 1e-9 for p in sw)}
    (OUT / 'summary.json').write_text(json.dumps({'rows': rows, 'sweeps': sweeps}, ensure_ascii=False, indent=1), encoding='utf-8')
    for r in rows:
        print(f"{r['form'][:22]:22} {r['variant']:3} n={r['n_label_facts']:2} match={r['match']} {r['mismatched']} "
              f"obs: el={r['observed']['elements']} rel={r['observed']['relations']} f1={r['observed']['f1']} cons={r['observed']['consistency']}")
    for f, s in sweeps.items():
        print(f, 'n=', s['n'], 'E_missing==k', s['E_missing_equals_k'], 'L exact', s['L_exact'])


if __name__ == '__main__':
    main()
