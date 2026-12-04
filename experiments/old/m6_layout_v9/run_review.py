import json,sys
from pathlib import Path
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parents[1]/'skills/docgen-eval/scripts'))
from m6_layout import compare_documents
D={};labels={'H':'heading','T':'table','X':'text','G':'graphic'}
for line in (P/'region_reads.txt').read_text().splitlines():
 if not line.strip() or line.startswith('#'):continue
 lhs,rhs=line.split('|');f,m,w,h=lhs.split();w,h=int(w),int(h);regions=[]
 for item in rhs.split(';'):
  k,*v=item.split();x,y,X,Y=map(int,v);regions.append({'type':labels[k],'bbox':[100*x/w,100*y/h,100*X/w,100*Y/h]})
 D.setdefault(f,{})[m]={'complete':True,'pages':[{'regions':regions,'width':w,'height':h}]}
R=[]
for f,ds in D.items():
 for m,b in ds.items():
  if m!='example':R.append({'form':f,'model':m,**compare_documents(ds['example'],b)})
(P/'reads.json').write_text(json.dumps(D,indent=2))
(P/'results.json').write_text(json.dumps(R,indent=2))
for r in sorted(R,key=lambda r:-r['score']):print(r['form'],r['model'],f"{r['score']:.4f}", {k:round(v['score'],3) if v['score'] is not None else None for k,v in r['pages'][0]['types'].items()})
