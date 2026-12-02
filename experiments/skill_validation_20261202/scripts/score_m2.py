"""M2 채점: (1) 매핑 에이전트의 대응표로 공유 ID를 붙인 입력을 만들고 (2) 스킬의 m4_geometry.py(Topology+Geometry)를 CLI로 호출.
격자·가장자리는 고치지 않는다. 모호한 대응은 스킬 규칙대로 unknown으로 보류한다. 재판독 잡음은 같은 이미지의 좌표 겹침(IoU>=0.5)으로 대응."""
import json, os, subprocess, sys
E = 'experiments/skill_validation_20261202'; key = json.load(open(f'{E}/blind_key.json')); jobs = json.load(open(f'{E}/jobs.json'))
CALC = 'skills/docgen-m2-local/scripts/m4_geometry.py'
for d in ('inputs', 'results'): os.makedirs(f'{E}/results/m2/{d}', exist_ok=True)
ref = {v['form']: k for k, v in key.items() if v['role'] == 'reference'}
rd = lambda b, r: json.load(open(f'{E}/reads/m2/{b}_r{r}.json'))
def run(refdoc, canddoc, name):
    rp, cp, op = (f'{E}/results/m2/inputs/{name}_ref.json', f'{E}/results/m2/inputs/{name}_cand.json', f'{E}/results/m2/{name}.json')
    json.dump(refdoc, open(rp, 'w'), ensure_ascii=False); json.dump(canddoc, open(cp, 'w'), ensure_ascii=False)
    r = subprocess.run([sys.executable, CALC, '--reference', rp, '--candidate', cp, '--output', op], capture_output=True, text=True)
    if r.returncode: return {'error': (r.stderr.strip().splitlines() or ['?'])[-1][:300]}
    d = json.load(open(op)); t, g = d['topology'], d['geometry']
    return {'status': d['status'], 'topology': {k: t.get(k) for k in ('status', 'score', 'lower', 'upper', 'unknown_tables', 'expected_or_extra_tables')},
            'geometry': {k: g.get(k) for k in ('status', 'score', 'lower', 'upper', 'unknown_tables', 'expected_or_extra_tables')},
            'per_table': {i: {'status': x['status'], 'topology': x['score'], 'geometry': g['tables'].get(i, {}).get('score')} for i, x in t['tables'].items()}}
def bbox(t):
    if not t.get('x_edges') or not t.get('y_edges'): return None
    return t['x_edges'][0], t['y_edges'][0], t['x_edges'][-1], t['y_edges'][-1]
def iou(a, b):
    ix = max(0, min(a[2], b[2]) - max(a[0], b[0])); iy = max(0, min(a[3], b[3]) - max(a[1], b[1])); i = ix * iy
    u = (a[2]-a[0])*(a[3]-a[1]) + (b[2]-b[0])*(b[3]-b[1]) - i; return i / u if u else 0
res = {'pairs': {}, 'noise': {}}
for b, v in key.items():
    if v['role'] != 'candidate': continue
    mp = f'{E}/reads/m2map/{b}.json'
    if not os.path.exists(mp): continue
    R, C, M = rd(ref[v['form']], 1), rd(b, 1), json.load(open(mp))
    cmap = {p['cand']: p['ref'] for p in M.get('pairs', [])}
    amb_r = {i for a in M.get('ambiguous', []) for i in a.get('ref', [])}; amb_c = {i for a in M.get('ambiguous', []) for i in a.get('cand', [])}
    rt = [t for t in R['tables'] if t['id'] not in amb_r]
    ct = []
    for t in C['tables']:
        if t['id'] in amb_c: continue
        ct.append({**t, 'id': cmap.get(t['id'], f"extra:{t['id']}")})
    refdoc = {**R, 'tables': rt, 'unknown_ids': list(R.get('unknown_ids', [])) + sorted(amb_r)}
    canddoc = {**C, 'tables': ct, 'unknown_ids': list(C.get('unknown_ids', [])) + [f'extra:{i}' for i in sorted(amb_c)]}
    res['pairs'][b] = {'form': v['form'], 'scenario': v['scenario'], 'n_ref_tables': len(R['tables']), 'n_cand_tables': len(C['tables']),
                       'n_pairs': len(cmap), 'n_ambiguous_groups': len(M.get('ambiguous', [])), **run(refdoc, canddoc, b)}
for x in jobs['struct']:
    if x['rep'] != 2: continue
    b = x['blind']; A, B = rd(b, 1), rd(b, 2); used = set(); cm = {}
    for t in B['tables']:
        bb = bbox(t); best = (0.5, None)
        for s in A['tables']:
            if s['id'] in used or not bb or not bbox(s): continue
            q = iou(bbox(s), bb)
            if q > best[0]: best = (q, s['id'])
        if best[1]: used.add(best[1]); cm[t['id']] = best[1]
    canddoc = {**B, 'tables': [{**t, 'id': cm.get(t['id'], f"extra:{t['id']}")} for t in B['tables']]}
    res['noise'][b] = {'form': x['form'], 'scenario': key[b]['scenario'], 'n_r1': len(A['tables']), 'n_r2': len(B['tables']), 'n_pairs': len(cm), **run(A, canddoc, f'{b}_noise')}
json.dump(res, open(f'{E}/results/m2_summary.json', 'w'), ensure_ascii=False, indent=1)
f = lambda s: None if s is None else round(s, 3)
for b, v in res['pairs'].items():
    print(v['form'][:12], v['scenario'], f"tables ref={v['n_ref_tables']} cand={v['n_cand_tables']} pairs={v['n_pairs']} amb={v['n_ambiguous_groups']}", v.get('error') or (v['status'], f(v['topology']['score']), f(v['topology']['lower']), f(v['geometry']['score'])))
for b, v in res['noise'].items(): print('noise', v['form'][:10], v['scenario'], v['n_r1'], v['n_r2'], v['n_pairs'], v.get('error') or (v['status'], f(v['topology']['score']), f(v['geometry']['score'])))
