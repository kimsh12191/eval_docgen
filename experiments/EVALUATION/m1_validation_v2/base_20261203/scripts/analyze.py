"""층 B 집계: 사전 등록 기준(탐지/오탐/미결), 검사별 반응, 기준선 대비 ΔF1, 재판독 일치, 실패 원인 분류."""
import json, os
from pathlib import Path

EXP = Path(__file__).resolve().parents[1]
LB = Path(os.environ.get('M1_OUT_DIR', EXP / 'results/layer_b'))
rows = json.loads((LB / 'summary.json').read_text(encoding='utf-8'))
by = {(r['form'], r['slot']): r for r in rows}
forms = sorted({r['form'] for r in rows})


def det(r):
    if r['verdict'] == 'null':
        return 'null'
    if r['verdict'] == 'fail' and r['injected_flagged']:
        return 'detected'
    if r['verdict'] == 'fail':
        return 'fail_but_injected_not_flagged'
    return 'missed'


out = {'baseline': [], 'image_defects': [], 'label_defects': [], 'reliability': [], 'delta_f1': []}
for f in forms:
    for s in ('C0', 'C0r', 'I1'):
        r = by[(f, s)]; sm = r['summary']
        out['baseline'].append({'form': f, 'cond': s, 'verdict': r['verdict'], 'elements': sm['elements'],
                                'relations': sm['relations'], 'f1': sm['f1'], 'label_failed': sm['label_failed']})
    for s in ('E1', 'E2', 'R1', 'R2'):
        r = by[(f, s)]; sm = r['summary']
        out['image_defects'].append({'form': f, 'cond': s, 'result': det(r), 'elements': sm['elements'], 'relations': sm['relations'],
                                     'f1': sm['f1'], 'status': sm['status'], 'injected': len(r['injected']),
                                     'injected_flagged': len(r['injected_flagged']), 'missing': sm['missing']})
    for base in ('C0', 'C0r'):
        b = by[(f, base)]['summary']['f1']
        for L in ('L1', 'L2'):
            cond = L + ('' if base == 'C0' else 'r')
            r = by[(f, cond)]
            n = r['label_facts_in_scope']; k = len(r['injected'])
            out['label_defects'].append({'form': f, 'cond': cond, 'result': det(r), 'f1': r['summary']['f1']})
            out['delta_f1'].append({'form': f, 'cond': cond, 'baseline_f1': b, 'f1': r['summary']['f1'], 'n': n, 'k': k,
                                    'delta': None if b is None or r['summary']['f1'] is None else r['summary']['f1'] - b,
                                    'expected_delta': -k / n})
    a, b = by[(f, 'C0')]['summary'], by[(f, 'C0r')]['summary']
    out['reliability'].append({'form': f, 'same_verdicts': all(a[x] == b[x] for x in ('elements', 'relations', 'consistency')),
                               'f1_C0': a['f1'], 'f1_C0r': b['f1'], 'label_failed_C0': a['label_failed'], 'label_failed_C0r': b['label_failed']})


def count(xs, key, val):
    return sum(1 for x in xs if x[key] == val)


out['totals'] = {
    'baseline_pass': count(out['baseline'], 'verdict', 'pass'), 'baseline_n': len(out['baseline']),
    'baseline_elements_pass': count(out['baseline'], 'elements', 'pass'),
    'baseline_relations_pass': count(out['baseline'], 'relations', 'pass'),
    'image_detected': count(out['image_defects'], 'result', 'detected'), 'image_n': len(out['image_defects']),
    'image_null': count(out['image_defects'], 'result', 'null'),
    'label_detected': count(out['label_defects'], 'result', 'detected'), 'label_n': len(out['label_defects']),
    'delta_exact': sum(1 for d in out['delta_f1'] if d['delta'] is not None and abs(d['delta'] - d['expected_delta']) < 0.03),
    'reliability_same': sum(1 for x in out['reliability'] if x['same_verdicts']),
}
(LB.parent / ('analysis.json' if LB.name == 'layer_b' else LB.name + '_analysis.json')).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
print(json.dumps(out['totals'], indent=1))
for d in out['delta_f1']:
    print(d['form'][:18], d['cond'], 'base', round(d['baseline_f1'], 3), 'f1', round(d['f1'], 3), 'Δ', round(d['delta'], 3), 'exp', round(d['expected_delta'], 3))
for x in out['image_defects']:
    print(x['form'][:18], x['cond'], x['result'], x['elements'], x['relations'], x['f1'] and round(x['f1'], 3), f"{x['injected_flagged']}/{x['injected']}")
