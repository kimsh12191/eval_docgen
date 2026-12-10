import json, os, sys
E_ = 'experiments/skill_validation_20261202'
j = json.load(open(f'{E_}/jobs.json')); key = json.load(open(f'{E_}/blind_key.json'))
def out(kind, x): return [f"{E_}/reads/m1/{x['blind']}_r{x['rep']}.json"] if kind == 'm1' else [f"{E_}/reads/m2/{x['blind']}_r{x['rep']}.json", f"{E_}/reads/m3/{x['blind']}_r{x['rep']}.json"]
for kind, jobs in (('m1', j['m1']), ('struct', j['struct'])):
    done = [x for x in jobs if all(os.path.exists(p) for p in out(kind, x))]
    todo = [x for x in jobs if x not in done]
    print(kind, 'done', len(done), '/', len(jobs))
    if len(sys.argv) > 1: [print('  TODO', x['blind'], x['form'], x['rep']) for x in todo]
