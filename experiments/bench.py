import csv, hashlib, json, time
from pathlib import Path
from PIL import Image
from experiments.prepare import D, OUT, additional, cases, pages, selection
import numpy as np
"""Offline experiment driver. Only this layer consumes expectations."""
from astra_eval.engine import evaluate,public
import statistics,sys
from collections import Counter
KEYS=['M1_A','M1_B_schema','M2_A','M2_B','M3_A','M3_B']
W=D.parent/'work'/'combined_research_sonnet'
def load(e):
    j=json.loads((OUT/(e+'.json')).read_text(encoding='utf8'))
    for s in ['src','gen']:
        for p,f in zip(j[s],pages(s,e),strict=True):
            img=Image.open(f).convert('RGBA')
            bg=Image.new('RGBA',img.size,'white')
            bg.alpha_composite(img)
            p['_gray']=np.asarray(bg.convert('L'))
            assert hashlib.sha256(p['_gray'].tobytes()).hexdigest()==p['digest']
    return j

def compare(r,folder):
    e=r['eid']
    j=load(e)
    start=time.perf_counter()
    result=evaluate(j['src'],j['gen'])
    elapsed=time.perf_counter()-start
    m=result['metrics']
    (folder/(e+'.json')).write_text(json.dumps(public(m),ensure_ascii=False),encoding='utf8')
    row=dict(eid=e,mutation=r['mutation'],group=r['group'],seconds=round(j['seconds']+elapsed,3),
             ocr_calls=len(j['src'])+len(j['gen']),vlm_calls=0,input_tokens=0,output_tokens=0)
    for k in KEYS:
        part=m[k[:2]][k[3]]
        row[k+'_truth']=r[k]
        row[k]='?' if part['score'] is None else ('down' if part['defects'] else 'keep')
        row[k+'_review']=len(part['review'])
        row[k+'_count']=part['defects']
    if (W/'m1'/e/'m1.json').exists():
        row['old_calls']=sum(len(list((W/t/e).rglob('call_meta.json'))) for t in ['m1','m2','m3'])
        for k in KEYS:
            t=k[:2].lower()
            old=json.loads((W/t/e/(t+'.json')).read_text(encoding='utf8'))['overall']['parts']
            row[k+'_old']='down' if old[k[3:]]['defects'] else 'keep'
    return row

def summary(rows):
    for k in KEYS:
        c=Counter((r[k+'_truth'],r[k]) for r in rows)
        print(k,*[c[t,p] for t,p in [('down','down'),('keep','down'),('down','keep'),('keep','keep'),('down','?'),('keep','?')]])
    print(len(rows),'seconds',round(sum(r['seconds'] for r in rows),1),'median',statistics.median(r['seconds'] for r in rows))
def main():
    folder=Path(sys.argv[1])
    folder.mkdir(exist_ok=True)
    rows=[]
    ids=additional() if '--extra' in sys.argv else selection()
    for r in cases():
        if r['eid'] in ids and (OUT/(r['eid']+'.json')).exists():
            rows.append(compare(r,folder))
    if len(rows)!=len(ids):raise RuntimeError('Run python -m experiments.prepare for all pairs first')
    with (folder/'results.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in rows for k in r)))
        w.writeheader()
        w.writerows(rows)
    summary(rows)
if __name__=='__main__':main()
