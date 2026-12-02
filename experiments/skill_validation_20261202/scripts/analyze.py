"""사전 등록 가설 H1~H14 판정. 입력은 results/*.json(계산기 출력)과 reads/. 계산기 출력 외의 숫자를 만들지 않는다.
사후로 정한 기준은 'POST'로 표시한다."""
import json, glob, collections, itertools, statistics as st
E = 'experiments/skill_validation_20261202'; D = 'datasets/validation_20261202'
key = json.load(open(f'{E}/blind_key.json')); jobs = json.load(open(f'{E}/jobs.json'))
m1 = json.load(open(f'{E}/results/m1_summary.json')); m2 = json.load(open(f'{E}/results/m2_summary.json')); m3 = json.load(open(f'{E}/results/m3_summary.json'))
rev = json.load(open(f'{E}/reviewer_judgments.json')); probes = json.load(open(f'{D}/probes.json'))
forms = sorted({v['form'] for v in key.values()}); bid = {(v['form'], v['scenario']): k for k, v in key.items()}
A = {}
def cf(form, s):
    r = m1.get(f'{bid[(form, s)]}_r1', {}); c = r.get('content_fidelity') or {}
    return c
# ---- M1
tab = {f: {s: (cf(f, s).get('score'), cf(f, s).get('precision'), cf(f, s).get('recall'), cf(f, s).get('status')) for s in ('SRC', 'F', 'R', 'Q')} for f in forms}
A['m1_table'] = tab
f1 = lambda f, s: tab[f][s][0]
A['H1'] = {'F>=0.90': [f for f in forms if (f1(f, 'F') or 0) >= 0.90], 'count': sum((f1(f, 'F') or 0) >= 0.9 for f in forms), 'pass': sum((f1(f, 'F') or 0) >= 0.9 for f in forms) >= 6}
A['H1']['baseline_source_scores'] = {f: f1(f, 'SRC') for f in forms}
d = {f: (f1(f, 'R') - f1(f, 'F')) for f in forms if f1(f, 'R') is not None and f1(f, 'F') is not None}
A['H2'] = {'R_minus_F': d, 'min': min(d.values()), 'pass': min(d.values()) > -0.10}
low = [f for f in forms if f1(f, 'Q') is not None and f1(f, 'F') is not None and f1(f, 'Q') < f1(f, 'F')]
cmp_ = [f for f in forms if f1(f, 'Q') is not None]
A['H3'] = {'Q_lower_than_F': low, 'comparable': len(cmp_), 'null_Q': [f for f in forms if f1(f, 'Q') is None], 'pass': len(low) >= 6}
# probes
pr = {}
for k, v in probes.items():
    form, s = k.split('/'); b = bid[(form, s)]; c = (m1[f'{b}_r1'].get('content_fidelity') or {}); base = cf(form, 'F')
    nf = collections.Counter(c.get('failed', {}).values()); nb = collections.Counter(base.get('failed', {}).values())
    delta = {c2: nf[c2] - nb.get(c2, 0) for c2 in set(nf) | set(nb) if c2 != 'extra'}
    pr[k] = {'kind': v['kind'], 'injected': v['injected_count'] if v['kind'] != 'row' else len(v['affected_ids']), 'status': c.get('status'), 'score': c.get('score'),
             'failed_vs_F_baseline': delta, 'unknown': c.get('unknown'), 'confirmed_recall': c.get('confirmed_recall'), 'F_score': base.get('score')}
A['probes'] = pr
sw = [pr[k] for k in pr if pr[k]['kind'] == 'swap']; dr = [pr[k] for k in pr if pr[k]['kind'] == 'drop']; rw = [pr[k] for k in pr if pr[k]['kind'] == 'row']
tot = lambda p: sum(v for k, v in p['failed_vs_F_baseline'].items())
A['H4'] = {'detail': [(tot(p)) for p in sw], 'pass': all(abs(tot(p) - 2) <= 1 for p in sw)}
A['H5'] = {'detail': [(tot(p)) for p in dr], 'pass': all(abs(tot(p) - 3) <= 1 for p in dr)}
A['H6'] = {'detail': [{'errors_vs_F': tot(p) if p['status'] == 'compared' else None, 'status': p['status'], 'affected_ids_recorded': len(probes[k]['affected_ids'])} for k, p in zip([k for k in pr if pr[k]['kind'] == 'row'], rw)]}
bank = [p for p in rw if p['status'] == 'compared']
A['H6']['pass'] = bool(bank) and all(tot(p) <= 2 * len(probes['bank_statement/P_row']['affected_ids']) for p in bank)
# H7 repeated reads
def facts(b, r): return {f['id']: (f['state'], f['value']) for f in json.load(open(f'{E}/reads/m1/{b}_r{r}.json'))['facts']}
H7 = {}
for x in jobs['m1']:
    if x['rep'] == 2:
        a, c = facts(x['blind'], 1), facts(x['blind'], 2); cat = {i for i in set(a) | set(c) if not i.startswith('extra:')}; ex = [i for i in set(a) | set(c) if i.startswith('extra:')]
        ea = {i for i in a if i.startswith('extra:')}; ec = {i for i in c if i.startswith('extra:')}
        H7[key[x['blind']]['form']] = {'catalog_ids': len(cat), 'catalog_identical': sum(a.get(i) == c.get(i) for i in cat), 'catalog_agreement': sum(a.get(i) == c.get(i) for i in cat) / len(cat),
                                       'extras_r1': len(ea), 'extras_r2': len(ec), 'extra_id_names_identical': len(ea & ec)}
A['H7'] = {'detail': H7, 'pass': all(v['catalog_agreement'] >= 0.98 for v in H7.values()), 'note': '같은 모델(sonnet) 새 문맥 재판독. 다른 모델 가족 간 일치는 측정하지 않음.'}
# ---- M3
L = lambda f, s: (m3['pairs'][bid[(f, s)]].get('score'))
A['m3_table'] = {f: {s: L(f, s) for s in 'FRQ'} for f in forms}
A['H11'] = {'F>R and F>Q': [f for f in forms if L(f, 'F') > L(f, 'R') and L(f, 'F') > L(f, 'Q')], 'pass': sum(L(f, 'F') > L(f, 'R') and L(f, 'F') > L(f, 'Q') for f in forms) >= 6}
nz3 = {k: v['score'] for k, v in m3['noise'].items()}
A['H12'] = {'noise_scores': nz3, 'noise_distance_max': max(1 - s for s in nz3.values()),
            'FR_gap': {f: L(f, 'F') - L(f, 'R') for f in forms}, 'FQ_gap': {f: L(f, 'F') - L(f, 'Q') for f in forms}}
A['H12']['pass'] = all(g > A['H12']['noise_distance_max'] for g in A['H12']['FR_gap'].values())
# ---- M2
def t(f, s):
    p = m2['pairs'].get(bid[(f, s)]);
    if not p or 'error' in p: return None, None, 'error'
    tp = p['topology']; return tp['score'], tp['lower'], p['status']
A['m2_table'] = {f: {s: t(f, s) for s in 'FRQ'} for f in forms}
A['m2_errors'] = {m2['pairs'][b]['form'] + '/' + m2['pairs'][b]['scenario']: m2['pairs'][b]['error'] for b in m2['pairs'] if 'error' in m2['pairs'][b]}
def topo(f, s): sc, lo, stt = t(f, s); return sc if sc is not None else lo
A['H9'] = {'F strictly above Q and R (partial uses lower bound)': [f for f in forms if topo(f, 'R') is not None and topo(f, 'F') > topo(f, 'Q') and topo(f, 'F') > topo(f, 'R')]}
A['H9']['pass'] = len(A['H9']['F strictly above Q and R (partial uses lower bound)']) >= 6
A['H9_R_lowest'] = {'forms where R below F and Q': [f for f in forms if topo(f, 'R') is not None and topo(f, 'R') < min(topo(f, 'F'), topo(f, 'Q'))], 'R_no_score': [f for f in forms if topo(f, 'R') is None]}
A['H10'] = {k: {'topology': v['topology']['score'], 'geometry': v['geometry']['score'], 'n_r1': v['n_r1'], 'n_r2': v['n_r2'], 'n_pairs': v['n_pairs']} for k, v in m2['noise'].items() if 'error' not in v}
fr_topo = [1 - topo(f, 'R') for f in forms if topo(f, 'R') is not None]
A['H10']['pass'] = max(1 - v['topology'] for v in A['H10'].values() if isinstance(v, dict) and 'topology' in v and v['topology'] is not None) < min(fr_topo)
# ---- H13 (POST thresholds): same >=0.8, different <0.5, moderate otherwise
lvl = lambda x: None if x is None else ('same' if x >= 0.8 else 'different' if x < 0.5 else 'moderate')
ag = {'M3': [], 'M2_topology': [], 'M2_geometry': []}
for f in forms:
    for s in 'FRQ':
        ag['M3'].append((f, s, lvl(L(f, s)), rev['layout_vs_source'][f][s]))
        p = m2['pairs'].get(bid[(f, s)], {}); tp = p.get('topology', {}); gp = p.get('geometry', {})
        ag['M2_topology'].append((f, s, lvl(tp.get('score')) if tp else None, rev['table_structure_vs_source'][f][s], p.get('status') or 'error'))
        ag['M2_geometry'].append((f, s, lvl(gp.get('score')) if gp else None, rev['table_structure_vs_source'][f][s], p.get('status') or 'error'))
H13 = {}
for k, rows in ag.items():
    comp = [r for r in rows if r[2] is not None]; ok = [r for r in comp if r[2] == r[3]]
    H13[k] = {'cells': len(rows), 'scorable': len(comp), 'not_scorable(partial/error)': len(rows) - len(comp), 'agree': len(ok), 'rate_over_scorable': len(ok) / len(comp) if comp else None,
              'disagreements': [r[:4] for r in comp if r[2] != r[3]]}
A['H13'] = {'thresholds_POST': 'same>=0.8, different<0.5, else moderate', **H13}
# ---- H14: M3 raw distance among candidates vs noise floor
cc = {}
for f in forms:
    for a_, b_ in itertools.combinations('FRQ', 2):
        pass
import subprocess, sys
H14 = {}
for f in forms:
    for a_, b_ in itertools.combinations('FRQ', 2):
        x, y = bid[(f, a_)], bid[(f, b_)]; op = f'{E}/results/m3/{x}_vs_{y}.json'
        subprocess.run([sys.executable, 'skills/docgen-m3-global/scripts/m6_layout.py', '--reference', f'{E}/reads/m3/{x}_r1.json', '--candidate', f'{E}/reads/m3/{y}_r1.json', '--output', op], check=True, capture_output=True)
        H14[f'{f}/{a_}-{b_}'] = 1 - json.load(open(op))['score']
nmax = A['H12']['noise_distance_max']
A['H14'] = {'m3_pair_distance': H14, 'noise_distance_max': nmax, 'pairs_above_noise': sum(v > nmax for v in H14.values()), 'pairs': len(H14),
            'FQ_pairs_above_noise': sum(v > nmax for k, v in H14.items() if k.endswith('F-Q')), 'FR_pairs_above_noise': sum(v > nmax for k, v in H14.items() if k.endswith('F-R')),
            'note': 'M2 후보-후보 원시 거리는 후보끼리의 표 대응(추가 매핑 단계)이 없어 계산하지 않음.'}
A['H14']['pass'] = A['H14']['pairs_above_noise'] / A['H14']['pairs'] >= 0.7
json.dump(A, open(f'{E}/results/analysis.json', 'w'), ensure_ascii=False, indent=1, default=str)
def show(k): print(k, json.dumps(A[k], ensure_ascii=False, default=str)[:900])
for k in ('H1', 'H2', 'H3', 'H4', 'H5', 'H6', 'H7', 'H9', 'H9_R_lowest', 'H10', 'H11', 'H12', 'H14'): show(k)
print('H13', json.dumps({k: {kk: vv for kk, vv in v.items() if kk != 'disagreements'} for k, v in A['H13'].items() if isinstance(v, dict)}, ensure_ascii=False))
