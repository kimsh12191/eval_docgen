"""Recompute exploratory geometry scores from manually read visual axes. No renderer."""
import json
import sys
from pathlib import Path
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parents[1]/'skills/docgen-eval/scripts'))
from m4_geometry import score_geometry
from m4_grid import score_documents
D=json.loads((P/'grid_reads.json').read_text(encoding='utf-8'))
axes={}
for line in (P/'geometry_reads.txt').read_text(encoding='utf-8').splitlines():
    if not line.strip() or line.startswith('#'):continue
    k,x,y=line.split('|');key=tuple(k.split())
    if key in axes:raise ValueError('duplicate axes')
    axes[key]=(list(map(int,x.split())),list(map(int,y.split())))
used=set()
def doc(f,m):
    a=D['documents'][f][m];out={'complete':a['complete'],'unknown_ids':a['unknown'],'tables':[]}
    for k,p in a['tables'].items():
        g=[[f'@{i}:{j}' if v=='.' else v for j,v in enumerate(r.split())] for i,r in enumerate(D['patterns'][p])]
        t={'id':k,'grid':g};key=f,m,k
        if key in axes:
            x,y=axes[key];used.add(key)
            if len(x)!=len(g[0])+1 or len(y)!=len(g)+1:raise ValueError(f'{key}: shape mismatch')
            t.update(x_edges=x,y_edges=y)
        out['tables'].append(t)
    return out
out=[]
for f,ds in D['documents'].items():
    a=doc(f,'example')
    for m in ('gen_opus','gen_sonnet','gen_haiku'):
        b=doc(f,m);top=score_documents(a,b);geo=score_geometry(a,b)
        out.append({'form':f,'model':m,'topology':top,'geometry':geo})
if set(axes)!=used:raise ValueError(f'unused reads: {set(axes)-used}')
(P/'geometry_results.json').write_text(json.dumps(out,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
print('axis reads:',len(axes))
for r in out:
    t,g=r['topology'],r['geometry']; vals=[(k,v['score']) for k,v in g['tables'].items() if v['score'] is not None]
    print(r['form'],r['model'],t['score'],g['score'],g['known_tables'],g['unknown_tables'],sorted(vals,key=lambda v:v[1])[:2])
