"""M1 채점: 스킬의 계산기(semantic_calculator.py)를 CLI로 그대로 호출한다. 판독 파일은 고치지 않는다. 오류는 기록한다."""
import json, os, subprocess, sys, glob
E = 'experiments/skill_validation_20261202'; D = 'datasets/validation_20261202'
CALC = 'skills/docgen-m1-semantic/scripts/semantic_calculator.py'
key = json.load(open(f'{E}/blind_key.json')); os.makedirs(f'{E}/results/m1', exist_ok=True)
summary = {}
for p in sorted(glob.glob(f'{E}/reads/m1/*.json')):
    name = os.path.basename(p)[:-5]; bid, rep = name.rsplit('_', 1); k = key[bid]
    out = f'{E}/results/m1/{name}.json'
    r = subprocess.run([sys.executable, CALC, '--expected', f"{D}/sources/{k['form']}/expected.json", '--observed', p, '--output', out],
                       capture_output=True, text=True)
    row = {'form': k['form'], 'scenario': k['scenario'], 'rep': rep, 'role': k['role']}
    if r.returncode != 0:
        row['error'] = (r.stderr.strip().splitlines() or ['?'])[-1][:300]
    else:
        d = json.load(open(out)); row.update({kk: d.get(kk) for kk in ('status', 'score_scope', 'consistency')})
        row['content_fidelity'] = d.get('content_fidelity'); row['counts'] = d.get('counts')
    summary[name] = row
json.dump(summary, open(f'{E}/results/m1_summary.json', 'w'), ensure_ascii=False, indent=1)
for n, r in summary.items(): print(n, r['form'][:10], r['scenario'], r.get('error') or json.dumps(r.get('content_fidelity'))[:140])
