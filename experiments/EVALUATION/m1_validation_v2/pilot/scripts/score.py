"""층 B 채점·집계: 정렬 산출물(contract/observed) + 학습 라벨 → 계산기 → 사전 등록 기준 판정.
python scripts/score.py  → results/rows.json, results/summary.json, 표준 출력 요약
"""
import json, random, re, sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXP = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(EXP.parents[3] / 'skills/docgen-m1-semantic/scripts'))
from training_semantic import score_training
from spec import AFFECTED, DEFECTS

OUT = EXP / 'results'
OUT.mkdir(exist_ok=True)
key = json.loads((EXP / 'blind_key.json').read_text(encoding='utf-8'))
manifest = {(m['form'], m['variant']): m for m in map(json.loads, (EXP / 'manifest.jsonl').read_text(encoding='utf-8').splitlines())}


def rx(p):
    return re.compile('^' + re.escape(p).replace(r'\*', r'[^.]+') + '$')


def in_scope(contract, k):
    return any(rx(f['id']).match(k) for f in contract['fields'])


def ann(contract, label, doc_id):
    return {'schema_version': 'docgen-semantic-v1', 'input_id': contract['input_id'], 'document_id': doc_id,
            'complete': True, 'facts': [{'id': k, 'state': 'filled', 'value': v} for k, v in label.items() if in_scope(contract, k)]}


def corrupt(v):
    return v[:-1] + ('9' if v[-1:] != '9' else '8') if re.search(r'\d', v) else v + '갑'


def label_defects(contract, label, rng):
    scoped = sorted(k for k in label if in_scope(contract, k))
    out = {}
    if not scoped:
        return out
    k = rng.choice(scoped)
    lab = dict(label); lab[k] = corrupt(lab[k]); out['D21'] = (lab, [k])
    pairs = [(a, b) for i, a in enumerate(scoped) for b in scoped[i + 1:] if label[a] != label[b]]
    if pairs:
        a, b = rng.choice(pairs); lab = dict(label); lab[a], lab[b] = label[b], label[a]; out['D22'] = (lab, [a, b])
    k = rng.choice(scoped); lab = dict(label); lab.pop(k); out['D23'] = (lab, [k])
    return out


def flagged(r):
    se, rl, ag = r['semantic_elements'], r['semantic_relations'], r['image_label_agreement']
    return {'elements': set(se.get('failed', {})) | set(se.get('unknown', [])),
            'relations': {d['field_id'] for d in rl.get('failed', [])} | {d['field_id'] for d in rl.get('unknown', [])},
            'labels': set(ag.get('failed', {})) | set(ag.get('unknown', []))}


def check_state(r):
    return {'elements': r['semantic_elements']['consistency'], 'relations': r['semantic_relations']['consistency'],
            'labels': r['image_label_agreement']['consistency']}


def hits(keys, pats):
    rs = [rx(p) for p in pats]
    return sorted(k for k in keys if any(x.match(k) for x in rs))


def main():
    rng = random.Random(20261204)
    rows = []
    for bid, info in sorted(key.items(), key=lambda x: (x[1]['form'], x[1]['slot'], x[1]['model'])):
        if info['kind'] != 'candidate':
            continue
        form, slot = info['form'], info['slot']
        W = EXP / 'align' / form
        base = {'bid': bid, 'form': form, 'slot': slot, 'model': info['model']}
        try:
            C = json.loads((W / 'contract.json').read_text(encoding='utf-8'))
            O = json.loads((W / f'observed_{bid}.json').read_text(encoding='utf-8'))
        except FileNotFoundError as e:
            rows.append(dict(base, error='missing ' + Path(e.filename).name)); continue
        label = json.loads((EXP / 'candidates' / form / slot.replace('+', '_') / 'label.json').read_text(encoding='utf-8'))
        conds = [(slot, label, None)]
        if slot == 'C0':
            for d, (lab, bad) in label_defects(C, label, rng).items():
                conds.append((d, lab, bad))
        for cond, lab, bad in conds:
            try:
                r = score_training(C, O, ann(C, lab, bid))
            except Exception as e:
                rows.append(dict(base, cond=cond, error=repr(e))); continue
            (OUT / 'm1').mkdir(exist_ok=True)
            (OUT / 'm1' / f'{form}_{cond.replace("+", "_")}_{bid}.json').write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding='utf-8')
            m = manifest.get((form, slot), {})
            if bad is not None:
                quad, defect, affected = 'L', cond, bad
                exp = {'check': 'labels', 'detect': 'yes'}
            else:
                quad, defect = m.get('quadrant'), m.get('defect')
                affected = AFFECTED.get((form, slot), [])
                exp = {'check': m.get('expected_check'), 'detect': m.get('expected_detect')}
            fl = flagged(r)
            rows.append(dict(base, cond=cond, quadrant=quad, defect=defect,
                             support=DEFECTS[defect]['support'] if defect in DEFECTS else None,
                             expected=exp, consistency=r['consistency'], status=r['status'], checks=check_state(r),
                             f1=r['image_label_agreement'].get('score'),
                             rel_acc=r['semantic_relations'].get('score'),
                             flagged={k: sorted(v) for k, v in fl.items()},
                             affected=affected, affected_hit={k: hits(v, affected) for k, v in fl.items()},
                             observed_complete=O.get('complete'), relations_complete=O.get('relations_complete')))
    (OUT / 'rows.json').write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding='utf-8')
    summarize(rows)


def detect_status(row, baseline_flags):
    """탐지: 전체 fail(또는 partial 이면서 known failure) + 닿는 필드가 실패/unknown 목록에 있음.
    닿는 필드가 없는 결함(A3/B17)은 같은 서식 C0 보다 새로 생긴 실패가 있는지로 본다."""
    if row['consistency'] == 'pass':
        return 'missed'
    hit_any = any(row['affected_hit'][c] for c in row['affected_hit'])
    if row['affected']:
        if hit_any:
            return 'detected'
        return 'fail_elsewhere' if row['consistency'] == 'fail' else 'null'
    new = {c: set(row['flagged'][c]) - baseline_flags.get(c, set()) for c in row['flagged']}
    return 'new_failure' if any(new.values()) else 'no_new_failure'


def summarize(rows):
    ok = [r for r in rows if 'error' not in r]
    base = defaultdict(lambda: defaultdict(set))
    for r in ok:
        if r['cond'] == 'C0':
            for c, v in r['flagged'].items():
                base[r['form']][c] |= set(v)
    out = {'errors': [r for r in rows if 'error' in r], 'Q1': [], 'Q2': [], 'Q3': [], 'Q4': [], 'L': [], 'noise': {}}
    for r in ok:
        q = r['quadrant']
        if q in ('Q1', 'Q2'):
            out[q].append({'form': r['form'], 'slot': r['slot'], 'model': r['model'], 'consistency': r['consistency'],
                           **r['checks'], 'f1': r['f1']})
        elif q in ('Q3', 'Q4', 'L'):
            st = detect_status(r, base[r['form']])
            which = [c for c in r['affected_hit'] if r['affected_hit'][c]]
            out[q].append({'form': r['form'], 'slot': r['slot'], 'defect': r['defect'], 'support': r['support'],
                           'model': r['model'], 'expected': r['expected'], 'result': st, 'reacting_checks': which,
                           'checks': r['checks'], 'f1': r['f1']})
    # 판독 잡음: 같은 C0 이미지를 세 모델이 읽은 판정 일치
    by = defaultdict(dict)
    for r in ok:
        if r['cond'] == 'C0':
            by[r['form']][r['model']] = (r['checks'], r['f1'])
    out['noise'] = {f: {m: {'checks': c, 'f1': f1} for m, (c, f1) in v.items()} for f, v in by.items()}
    (OUT / 'summary.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    print('errors', len(out['errors']))
    for q in ('Q1', 'Q2'):
        n = len(out[q]); p = sum(x['consistency'] == 'pass' for x in out[q])
        pe = sum(x['elements'] == 'pass' for x in out[q]); pr = sum(x['relations'] == 'pass' for x in out[q])
        print(f'{q}: overall pass {p}/{n}, elements pass {pe}/{n}, relations pass {pr}/{n}')
    for q in ('Q3', 'Q4', 'L'):
        agg = defaultdict(lambda: defaultdict(int))
        for x in out[q]:
            agg[x['defect']][x['result']] += 1
        print(q, {d: dict(v) for d, v in sorted(agg.items())})


if __name__ == '__main__':
    main()
