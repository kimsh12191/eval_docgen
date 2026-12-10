"""Synthetic sensitivity only; not measured VLM repeatability."""
import json,random,statistics,sys
from pathlib import Path
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parents[1]/'skills/docgen-eval/scripts'))
from m4_geometry import compare_geometry
D=json.loads((P/'grid_reads.json').read_text(encoding='utf-8'))
rng=random.Random(42)
out=[]
for line in (P/'geometry_reads.txt').read_text(encoding='utf-8').splitlines():
    if not line.strip() or line.startswith('#'):continue
    k,x,y=line.split('|');f,m,t=k.split()
    if m!='example':continue
    p=D['documents'][f][m]['tables'][t]
    grid=[[f'@{i}:{j}' if v=='.' else v for j,v in enumerate(r.split())] for i,r in enumerate(D['patterns'][p])]
    a={'grid':grid,'x_edges':list(map(int,x.split())),'y_edges':list(map(int,y.split()))}
    for amp in (1,3,5):
        for rep in range(5):
            def jitter(edges):
                e=[v+rng.randint(-amp,amp) for v in edges]
                return e if all(x<y for x,y in zip(e,e[1:])) else None
            xx=jitter(a['x_edges']);yy=jitter(a['y_edges']);
            b={'grid':grid,'x_edges':xx,'y_edges':yy}
            out.append({'form':f,'table':t,'amplitude_px':amp,'repeat':rep,'score':None if xx is None or yy is None else compare_geometry(a,b)['score']})
summary=[]
for amp in (1,3,5):
    v=[r['score'] for r in out if r['amplitude_px']==amp and r['score'] is not None]
    n=sum(r['amplitude_px']==amp for r in out)
    summary.append({'amplitude_px':amp,'n':len(v),'invalid':n-len(v),'median':statistics.median(v),'min':min(v),'p10':sorted(v)[int(.1*(len(v)-1))]})
print(summary)
(P/'jitter_results.json').write_text(json.dumps({'seed':42,'summary':summary,'observations':out},indent=2)+'\n')
