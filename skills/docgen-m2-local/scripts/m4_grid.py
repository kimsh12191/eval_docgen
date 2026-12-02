"""Experimental M4: structure-only GriTS-Top on independently read grids.
Factored 2D-MSS and relative spans follow Microsoft Table Transformer (MIT),
https://github.com/microsoft/table-transformer/blob/main/src/grits.py
upstream blob c9d48280e8d19c422ca3f04f77e3b2dc2d7d6bf9.
Pure Python adaptation; see ../references/M4_LICENSE.txt. No browser or model dependency.
"""
import argparse
import json
from functools import lru_cache
from pathlib import Path

MAX_SLOTS = 4000
MAX_PAIR_WORK = 4000000


def relspans(grid):
    if not isinstance(grid, list) or not grid or not isinstance(grid[0], list) or not grid[0]:
        raise ValueError('grid must be a nonempty rectangular array')
    nr, nc = len(grid), len(grid[0])
    if nr * nc > MAX_SLOTS:
        raise ValueError('grid exceeds slot limit')
    bounds = {}
    for r, row in enumerate(grid):
        if not isinstance(row, list) or len(row) != nc:
            raise ValueError('ragged grid')
        for c, label in enumerate(row):
            if not isinstance(label, str) or not label.strip():
                raise ValueError('each slot requires a nonempty local cell label')
            if label not in bounds:
                bounds[label] = [c, r, c+1, r+1, 1]
            else:
                x, y, X, Y, n = bounds[label]
                bounds[label] = [min(x,c), min(y,r), max(X,c+1), max(Y,r+1), n+1]
    for label, (x,y,X,Y,n) in bounds.items():
        if (X-x)*(Y-y) != n:
            raise ValueError('nonrectangular merged cell: '+label)
    return [[(bounds[v][0]-c,bounds[v][1]-r,bounds[v][2]-c,bounds[v][3]-r)
             for c,v in enumerate(row)] for r,row in enumerate(grid)], len(bounds)


@lru_cache(maxsize=65536)
def span_reward(a,b):
    # Match upstream Rect.include_rect: area of enclosing rectangle, NOT set union.
    x=max(0,min(a[2],b[2])-max(a[0],b[0]))
    y=max(0,min(a[3],b[3])-max(a[1],b[1]))
    area=(max(a[2],b[2])-min(a[0],b[0]))*(max(a[3],b[3])-min(a[1],b[1]))
    return x*y/area


def align(n,m,reward,trace=False):
    prev=[0.0]*(m+1)
    directions=[bytearray(m) for _ in range(n)] if trace else None
    for i in range(n):
        cur=[0.0]*(m+1)
        for j in range(m):
            d=prev[j]+reward(i,j)
            u=prev[j+1]
            l=cur[j]
            # Upstream tie priority: diagonal, up, left.
            val=max(d,u,l)
            cur[j+1]=val
            if trace:
                directions[i][j]=0 if val==d else 1 if val==u else 2
        prev=cur
    pairs=[]
    if trace:
        i,j=n,m
        while i and j:
            move=directions[i-1][j-1]
            if move==0:
                i-=1; j-=1; pairs.append((i,j))
            elif move==1:
                i-=1
            else:
                j-=1
        pairs.reverse()
    return pairs,prev[m]


def outer(a,b):
    return align(len(a),len(b),lambda i,j: align(len(a[i]),len(b[j]),
                 lambda k,l: span_reward(a[i][k],b[j][l]))[1],trace=True)


def compare_grids(ref,cand):
    a,na=relspans(ref); b,nb=relspans(cand)
    ra,ca=len(a),len(a[0]); rb,cb=len(b),len(b[0])
    sa,sb=ra*ca,rb*cb
    if sa*sb > MAX_PAIR_WORK:
        raise ValueError('GriTS pair exceeds work limit; do not silently truncate')
    rows,ru=outer(a,b)
    cols,cu=outer(list(zip(*a)),list(zip(*b)))
    rewards=[(i,k,j,l,span_reward(a[i][k],b[j][l])) for i,j in rows for k,l in cols]
    matched=sum(x[4] for x in rewards)
    return {'score':2*matched/(sa+sb),'precision':matched/sb,'recall':matched/sa,
            'upper_bound':2*min(ru,cu)/(sa+sb),'matched_reward':matched,
            'reference_shape':[ra,ca],'candidate_shape':[rb,cb],
            'reference_cells':na,'candidate_cells':nb,
            'exact_topology':a==b,'aligned_rows':rows,'aligned_columns':cols,
            'unmatched_reference_slots':sa-len(rewards),'unmatched_candidate_slots':sb-len(rewards),
            'nonperfect_aligned_slots':sum(x[4]<1 for x in rewards),
            'alignment_diagnostics_note':'Alignment is heuristic; slot counts are not unique physical cell edits.'}


def read_document(doc):
    if not isinstance(doc,dict) or type(doc.get('complete')) is not bool:
        raise ValueError('complete must be a boolean')
    tables=doc.get('tables'); unknown=doc.get('unknown_ids')
    if not isinstance(tables,list) or not isinstance(unknown,list):
        raise ValueError('tables and unknown_ids must be arrays')
    result={}
    for t in tables:
        if not isinstance(t,dict): raise ValueError('invalid table')
        i=t.get('id')
        if not isinstance(i,str) or not i.strip() or i in result:
            raise ValueError('invalid or duplicate table ID')
        relspans(t.get('grid'))
        result[i]=t['grid']
    if any(not isinstance(i,str) or not i.strip() for i in unknown) or len(set(unknown))!=len(unknown) or set(unknown)&set(result):
        raise ValueError('invalid, duplicate or overlapping unknown IDs')
    return result,set(unknown),doc['complete']


def score_documents(reference,candidate):
    a,au,ac=read_document(reference); b,bu,bc=read_document(candidate)
    ids=sorted(set(a)|set(b)|au|bu)
    details={}
    for i in ids:
        if i in au or i in bu or (i not in a and not ac) or (i not in b and not bc):
            details[i]={'status':'unknown','score':None}
        elif i not in a or i not in b:
            details[i]={'status':'extra' if i not in a else 'missing','score':0.0}
        else:
            details[i]={'status':'compared',**compare_grids(a[i],b[i])}
    known=[t['score'] for t in details.values() if t['score'] is not None]
    n=len(ids); u=n-len(known)
    complete=ac and bc and not u
    # Bounds only valid for a closed table inventory; otherwise denominator is unknown.
    lower=sum(known)/n if n and ac and bc else None
    upper=(sum(known)+u)/n if n and ac and bc else None
    return {'metric':'M4_grid_grits_top_v1','validated':False,
            'status':'compared' if complete and n else 'not_applicable' if complete else 'partial',
            'score':lower if complete else None,'lower':lower,'upper':upper,
            'expected_or_extra_tables':n if ac and bc else None,'known_tables':len(known),
            'unknown_tables':u,'worst_known_table':min(known) if known else None,
            'tables':details,'aggregation':'macro over matched, missing and extra table IDs; provisional',
            'scope':'Topology only. Independent table correspondence required; no geometry, content or validity guarantee.'}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--reference',required=True); p.add_argument('--candidate',required=True); p.add_argument('--output',required=True)
    a=p.parse_args()
    load=lambda x:json.loads(Path(x).read_text(encoding='utf-8'))
    result=score_documents(load(a.reference),load(a.candidate))
    out=Path(a.output);out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    print(json.dumps({'status':result['status'],'score':result['score'],'validated':False}))

if __name__=='__main__': main()
