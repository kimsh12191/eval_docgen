"""M5 exploratory pair distances on archived v9 reads. No rendering, no approval.
Run from repo root: python experiments/m5_pair_v9/run_review.py
Remittance supplemental observations intentionally excluded; partial scores remain diagnostic.
"""
import itertools,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'skills/docgen-eval/scripts'))
from m4_grid import score_documents
from m4_geometry import score_geometry
from m6_layout import compare_documents
from statistics import mean
P=ROOT/'experiments'
load=lambda p: json.loads(p.read_text(encoding='utf-8'))
G=load(P/'m4_grid_v9/grid_reads.json')
L=load(P/'m6_layout_v9/reads.json')
D=load(P/'m4_grid_v9/damage_evidence.json')
B=load(P/'m6_layout_v9/results.json')
axes={}
for line in (P/'m4_grid_v9/geometry_reads.txt').read_text(encoding='utf-8').splitlines():
    if not line.strip() or line.startswith('#'): continue
    k,x,y=line.split('|')
    axes[tuple(k.split())]=(list(map(int,x.split())),list(map(int,y.split())))
def doc(f,m):
    a=G['documents'][f][m]
    out={'complete':a['complete'],'unknown_ids':a['unknown'],'tables':[]}
    for k,p in a['tables'].items():
        grid=[[f'@{i}:{j}' if v=='.' else v for j,v in enumerate(r.split())] for i,r in enumerate(G['patterns'][p])]
        t={'id':k,'grid':grid}
        if (f,m,k) in axes: t['x_edges'],t['y_edges']=axes[f,m,k]
        out['tables'].append(t)
    return out
def distance(r):
    known=[v['score'] for v in r['tables'].values() if v['score'] is not None]
    return {'distance':None if r['score'] is None else 1-r['score'],
            'observed_distance':1-mean(known) if known else None,
            'known':len(known),'unknown':r['unknown_tables'],'status':r['status']}
def pair(f,a,b):
    A,B=doc(f,a),doc(f,b)
    t,g=distance(score_documents(A,B)),distance(score_geometry(A,B))
    gl=compare_documents(L[f][a],L[f][b])
    return {'form':f,'a':a,'b':b,'topology':t,'geometry':g,
            'global':1-gl['score'] if gl['score'] is not None else None,
            'confirmed_damage':[m for m in (a,b) if D.get(f+'/'+m)],
            'eligibility':'unverified','selection_score':None}
def main():
    models=('gen_opus','gen_sonnet','gen_haiku')
    rows=[pair(f,a,b) for f in G['documents'] for a,b in itertools.combinations(models,2)]
    for f in G['documents']:
        for a in models:
            r=pair(f,a,a)
            for v in (r['topology']['distance'],r['geometry']['distance'],r['global']):
                assert v is None or abs(v)<1e-12
    for x in B:
        assert abs(pair(x['form'],'example',x['model'])['global']-(1-x['score']))<1e-12
    print(json.dumps({'validated':False,'rows':rows},ensure_ascii=False,indent=2,allow_nan=False))
if __name__=='__main__': main()
