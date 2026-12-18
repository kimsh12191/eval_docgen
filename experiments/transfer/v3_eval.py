import csv, hashlib, json, time
from pathlib import Path
from PIL import Image, ImageOps
from astra_eval.core.vision import OCR, observe
from experiments.prepare import D
import numpy as np
"""Template-balanced stress test on additional images."""
from astra_eval.engine import evaluate,public
from experiments.snapshots.baseline import semantic as previous
import sys
V3=D.parent/'dataset_v3'
root=Path('results/transfer/v3-extra' if '--remaining' in sys.argv else 'results/transfer/v3')
def source(side,e):
    return sorted((V3/side/e).glob('*.png'))
def run():
    root.mkdir(exist_ok=True)
    o=OCR()
    cases=json.loads((D/'ground_truth/v3_v7.json').read_text(encoding='utf8'))['cases']
    chosen={}
    for r in sorted(cases,key=lambda r:hashlib.sha256(r['id'].encode()).digest()):
        chosen.setdefault(r['template'],[]).append(r['id'])
    ids=[e for group in chosen.values() for e in group[2 if '--remaining' in sys.argv else 0:None if '--remaining' in sys.argv else 2]]
    (root/'ids.json').write_text(json.dumps(ids))
    try:
        for e in ids:
            f=root/(e+'.json')
            if f.exists():continue
            start=time.perf_counter()
            a,b=([observe(t,i,o) for i,t in enumerate(source(s,e),1)] for s in ('src','gen'))
            if any(p['error'] for p in a+b):raise ValueError('OCR failure')
            obs=public(dict(src=a,gen=b))
            obs['elapsed']=time.perf_counter()-start
            f.write_text(json.dumps(obs,ensure_ascii=False),encoding='utf8')
            print(e,flush=True)
    finally:o.close()

def test():
    labels={r['id']:r for r in json.loads((D/'ground_truth/v3_v7.json').read_text(encoding='utf8'))['cases']}
    result=[]
    for e in json.loads((root/'ids.json').read_text()):
        j=json.loads((root/(e+'.json')).read_text(encoding='utf8'))
        for s in ['src','gen']:
            for p,f in zip(j[s],source(s,e),strict=True):
                with Image.open(f) as raw:
                    bg=Image.new('RGBA',raw.size,'white')
                    bg.alpha_composite(ImageOps.exif_transpose(raw).convert('RGBA'))
                    p['_gray']=np.asarray(bg.convert('L'))
                assert hashlib.sha256(p['_gray'].tobytes()).hexdigest()==p['digest']
        old=public(evaluate(j['src'],j['gen'], semantic_fn=previous)['metrics'])
        start=time.perf_counter()
        fresh=public(evaluate(j['src'],j['gen'])['metrics'])
        sec=time.perf_counter()-start+j['elapsed']
        assert all(fresh[k]==old[k] for k in ('M2','M3'))
        (root/(e+'.m1.json')).write_text(json.dumps(fresh['M1'],ensure_ascii=False),encoding='utf8')
        for i,k in enumerate('AB'):
            def label(m):
                part=m['M1'][k]
                return '?' if part['score'] is None else ('down' if part['defects'] else 'keep')
            result.append(dict(eid=e,template=labels[e]['template'],axis=k,truth=labels[e]['expected'][i],
                previous=label(old),current=label(fresh),seconds=round(sec,3),
                calls=len(j['src'])+len(j['gen']),m2_m3_identical=True))
    with (root/'audit.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(result[0]))
        w.writeheader()
        w.writerows(result)
if __name__=='__main__':
    if '--test' in sys.argv:test()
    else:run()
