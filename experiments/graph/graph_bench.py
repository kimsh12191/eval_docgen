"""Compare frozen M1 v1 with graph v2. Never import this module in inference."""
import csv, json, sys, time
from pathlib import Path
from collections import Counter
from astra_eval.engine import evaluate, public
from experiments.bench import load
from experiments.prepare import additional, cases, challenge, selection
from experiments.snapshots.baseline_semantic import semantic as baseline
from astra_eval.core.matching import annotate
import hashlib

def run(folder,sets):
    folder.mkdir(exist_ok=True,parents=True)
    lookup={x['eid']:x for x in cases()}
    rows=[]
    for group,ids in sets:
        for e in ids:
            path=folder/(e+'.json')
            obs=load(e)
            src,gen=obs['src'],obs['gen']
            for side in (src,gen):annotate(side)
            start=time.perf_counter()
            base=public(baseline(src,gen))
            oldtime=time.perf_counter()-start
            start=time.perf_counter()
            result=evaluate(src,gen)
            elapsed=time.perf_counter()-start
            new=public(result['metrics'])
            if group in ('dev81','extra30'):
                saved=json.loads(Path('results',group,e+'.json').read_text(encoding='utf8'))
                assert saved['M1']==base,e
                for k in ['M2','M3']:assert saved[k]==new[k],(e,k)
            else:
                saved=public(evaluate(src,gen, semantic_fn=baseline)['metrics'])
                for k in ['M2','M3']:assert saved[k]==new[k],(e,k)
            path.write_text(json.dumps(new,ensure_ascii=False),encoding='utf8')
            for axis in 'AB':
                key='M1_A' if axis=='A' else 'M1_B_schema'
                truth=lookup[e][key]
                row=dict(group=group,eid=e,mutation=lookup[e]['mutation'],axis=axis,truth=truth,
                    m2_equal=True,m3_equal=True,seconds=round(obs['seconds']+elapsed,4),
                    original_semantic_seconds=round(oldtime,4),ocr=len(src)+len(gen))
                for name,m in [('v1',base),('v2',new['M1'])]:
                    v=m[axis]
                    pred='?' if v['score'] is None else 'down' if v['defects'] else 'keep'
                    row[name]=pred
                    row[name+'_review']=len(v['review'])
                    row[name+'_events']=' / '.join(t['reason']+' '+t.get('key','') for t in v['events'])
                rows.append(row)
        print(group,flush=True)
        stats([r for r in rows if r['group']==group])
    with (folder/'audit.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    stats(rows)

def stats(rows):
    for axis in 'AB':
        for version in ['v1','v2']:
            c=Counter((r['truth'],r[version]) for r in rows if r['axis']==axis)
            print(axis,version,*[c[t,p] for t in ['down','keep'] for p in ['down','keep','?']],flush=True)

if __name__=='__main__':
    sets=[('dev81',selection()),('extra30',additional())]
    if '--all' in sys.argv:sets.append(('challenge',challenge()))
    if '--second' in sys.argv:sets.append(('confirmation',challenge(True)))
    run(Path(sys.argv[1]),sets)
