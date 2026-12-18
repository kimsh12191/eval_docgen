"""Replay frozen M1 observation and measure incremental decisions."""
import csv, json
from pathlib import Path
from experiments.bench import load
from astra_eval.m1.instance_evidence import add_instance_evidence
import copy

def ablate(m,src,gen):
    after=add_instance_evidence(src,gen,copy.deepcopy(m))
    rows=[]
    for axis in ('A','B'):
        def label(model):
            p=model[axis]
            return '?' if p['score'] is None else 'down' if p['defects'] else 'keep'
        rows.append(dict(axis=axis,old=label(m),new=label(after),witness='|'.join(
            ev['reason'] for ev in after.get('instance_candidates',{}).get(axis,[]))))
    return rows,after

if __name__=='__main__':
    rows=[]
    for group in ('final201','final92','stability40'):
        root=Path('results/transfer')/group
        with (root/'audit.csv').open(encoding='utf-8-sig') as f:
            truth={(r['eid'],r['axis']):r['truth'] for r in csv.DictReader(f)}
        for e in sorted({k[0] for k in truth}):
            m=json.loads((root/(e+'.m1.json')).read_text(encoding='utf8'))
            doc=load(e)
            changes,result=ablate(m,doc['src'],doc['gen'])
            for r in changes:
                r.update(eid=e,truth=truth[e,r['axis']],group=group)
                rows.append(r)
                if r['old']!=r['new']:print(e,r['axis'],r['truth'],r['witness'][:55],flush=True)
    with Path('results/transfer/instances.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
