"""Offline analysis: isolate the new component with frozen observations."""
import csv, json, sys, time
from pathlib import Path
from astra_eval.engine import evaluate, public
from experiments.bench import load
from experiments.prepare import cases, controls_holdout, reserve
from astra_eval.m1.transport import compare
from astra_eval.core.matching import annotate
from experiments.snapshots.baseline import semantic as previous

def examples(dev):
    if dev:
        with open('results/m1_study/current/audit.csv',encoding='utf-8-sig') as f:
            return list(dict.fromkeys(r['eid'] for r in csv.DictReader(f)))
    if '--stability' in sys.argv:
        chosen=json.loads(Path('results/transfer/stability_ids.json').read_text())
        assert chosen==controls_holdout()
        return chosen
    selected=json.loads(Path('results/transfer/split.json').read_text())
    assert selected==reserve()
    return list(selected)

def run_one(e,dev):
    j=load(e)
    src,gen=j['src'],j['gen']
    for p in (src,gen):annotate(p)
    if dev:
        frozen=json.loads(Path('results/m1_study/current',e+'.json').read_text(encoding='utf8'))
    else:
        frozen=public(evaluate(src,gen, semantic_fn=previous)['metrics'])
    old=frozen['M1']
    import copy
    start=time.perf_counter()
    if '--full' in sys.argv:
        fresh=public(evaluate(src,gen)['metrics'])
        assert all(fresh[k]==frozen[k] for k in ('M2','M3')),e
        new=fresh['M1']
    else:
        new=compare(src,gen,copy.deepcopy(old))
    return old,new,time.perf_counter()-start

if __name__=='__main__':
    dev=not set(['--reserve','--stability']).intersection(sys.argv)
    out=Path('results/transfer')/sys.argv[1]
    out.mkdir(exist_ok=True)
    truth={r['eid']:r for r in cases()}
    rows=[]
    for e in examples(dev):
        old,m,s=run_one(e,dev)
        audit=m.get('transport',{})
        (out/(e+'.json')).write_text(json.dumps(public(audit),ensure_ascii=False),encoding='utf8')
        if '--full' in sys.argv:
            (out/(e+'.m1.json')).write_text(json.dumps(public(m),ensure_ascii=False),encoding='utf8')
        for i,axis in enumerate('AB'):
            r=dict(eid=e,axis=axis,truth=truth[e]['M1_A' if not i else 'M1_B_schema'],seconds=round(s,4),structural_regression_checked='--full' in sys.argv,status=m[axis]['status'])
            for k,t in [('prev',old),('current',m)]:
                a=t[axis]
                r[k]='?' if a['score'] is None else 'down' if a['defects'] else 'keep'
            r['signals']='|'.join(v['reason']+' '+v['key'] for v in audit.get('evidence',[[],[]])[i])
            rows.append(r)
    with (out/'audit.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
