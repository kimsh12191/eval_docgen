"""M3 채점: 스킬의 m6_layout.py를 CLI로 호출. (a) 원천 대 후보, (b) 같은 이미지 재판독 잡음 바닥."""
import json, os, subprocess, sys
E = 'experiments/skill_validation_20261202'; key = json.load(open(f'{E}/blind_key.json')); jobs = json.load(open(f'{E}/jobs.json'))
CALC = 'skills/docgen-m3-global/scripts/m6_layout.py'; os.makedirs(f'{E}/results/m3', exist_ok=True)
ref = {v['form']: k for k, v in key.items() if v['role'] == 'reference'}
def run(a, b, out):
    r = subprocess.run([sys.executable, CALC, '--reference', a, '--candidate', b, '--output', out], capture_output=True, text=True)
    if r.returncode: return {'error': (r.stderr.strip().splitlines() or ['?'])[-1][:300]}
    d = json.load(open(out)); return {'status': d.get('status'), 'score': d.get('score'), 'observed_scope_score': d.get('observed_scope_score')}
res = {'pairs': {}, 'noise': {}}
rd = lambda b, r: f'{E}/reads/m3/{b}_r{r}.json'
for b, v in key.items():
    if v['role'] != 'candidate': continue
    res['pairs'][b] = {'form': v['form'], 'scenario': v['scenario'], **run(rd(ref[v['form']], 1), rd(b, 1), f'{E}/results/m3/{b}_vs_ref.json')}
for x in jobs['struct']:
    if x['rep'] == 2:
        res['noise'][x['blind']] = {'form': x['form'], 'scenario': key[x['blind']]['scenario'], **run(rd(x['blind'], 1), rd(x['blind'], 2), f"{E}/results/m3/{x['blind']}_noise.json")}
json.dump(res, open(f'{E}/results/m3_summary.json', 'w'), ensure_ascii=False, indent=1)
for k, v in res['pairs'].items(): print(v['form'][:12], v['scenario'], v.get('error') or round(v['score'], 3) if v.get('score') is not None else v)
print('noise:', {k: (v['form'][:8], v['scenario'], v.get('score')) for k, v in res['noise'].items()})
