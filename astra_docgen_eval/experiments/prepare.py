"""Experiment only. Snapshot each independent OCR run for scoring ablations."""
import hashlib, json
from pathlib import Path
from astra_eval.core.vision import OCR, observe
import time, csv
D=Path('../html_docgen_eval/dataset_research')
OUT=Path('results/research')
def pages(side,e):
    return sorted((D/side/e).glob('*.png'))
def cases():
    return [r for r in csv.DictReader((D/'expectations.csv').open(encoding='utf-8-sig')) if r['run_folder']=='dataset_research']
def selection():
    return [r['eid'] for r in cases() if int(r['eid'][1:])<=45 or 'A-2a' in r['source_dataset'] or int(r['eid'][1:]) in (46,52,53,57,58,65,87,119,271,385)]
def additional():
    # No expectation columns used. Separate run after development, by pair.
    base=set(selection())
    pool=[r for r in cases() if r['eid'] not in base]
    out=[]
    for group in ('m1_controlled_v41','m2_controlled','general_data','dataset_research A-2b','C'):
        ids=[r['eid'] for r in pool if (r['group']=='C' if group=='C' else r['source_dataset']==group and r['group']!='C')]
        out+=sorted(ids,key=lambda i:hashlib.sha256(i.encode()).digest())[:6]
    return out

def challenge(second=False):
    # Fixed enriched research split. Labels are used only for stratified sampling.
    seen=set(selection()+additional())
    groups=[[],[],[]]
    for r in cases():
        if r['eid'] in seen:continue
        a,b=r['M1_A'],r['M1_B_schema']
        if b=='down':i=1
        elif a=='down':i=0
        elif a==b=='keep':i=2
        else:continue
        groups[i].append(r['eid'])
    return [e for g in groups for e in sorted(g,key=lambda e:hashlib.sha256(('m1graph/'+e).encode()).hexdigest())[15 if second else 0:30 if second else 15]]

def reserve():
    # Freeze before design: all unseen form codes, all remaining
    # positive annotations, and 45 matched controls by deterministic hash.
    used=set(selection()+additional()+challenge()+challenge(True))
    known={r['form'] for r in cases() if r['eid'] in used}
    sets={}
    controls=[]
    for r in cases():
        i=r['eid']
        if i in used:continue
        axes=(r['M1_A'],r['M1_B_schema'])
        if r['form'] not in known:sets[i]='new_form'
        elif 'down' in axes:sets[i]='positive'
        elif axes==('keep','keep'):controls.append(i)
    for i in sorted(controls,key=lambda i:hashlib.sha256(('transfer'+i).encode()).digest())[:45]:
        sets[i]='control'
    return sets

def controls_holdout():
    used=set(selection()+additional()+challenge()+challenge(True)+list(reserve()))
    keep=[r['eid'] for r in cases() if r['eid'] not in used and r['M1_A']==r['M1_B_schema']=='keep']
    return sorted(keep,key=lambda e:hashlib.sha256(('stability/'+e).encode()).digest())[:40]

if __name__=='__main__':
    import sys
    OUT.mkdir(exist_ok=True)
    o=OCR()
    for e in (controls_holdout() if '--stability' in sys.argv else reserve() if '--reserve' in sys.argv else challenge('--second' in sys.argv) if '--challenge' in sys.argv else additional() if '--extra' in sys.argv else selection()):
        path=OUT/(e+'.json')
        if path.exists():continue
        start=time.perf_counter()
        runs={}
        for s in ('src','gen'):
            runs[s]=[observe(p,i,o) for i,p in enumerate(pages(s,e),1)]
            for page in runs[s]:
                del page['_gray']
                if page['error']: raise RuntimeError(page['error'])
        runs['seconds']=time.perf_counter()-start
        path.write_text(json.dumps(runs,ensure_ascii=False),encoding='utf8')
        print(e,round(runs['seconds'],2),flush=True)
    o.close()
