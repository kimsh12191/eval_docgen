"""M3: global block placement and pairwise spatial relationships."""
from collections import Counter
from itertools import combinations
from astra_eval.core.vision import center
from astra_eval.core.matching import affinity, assign, norm
from astra_eval.core.scoring import event, metric, part
from astra_eval.core.regions import empty, overlap, regions

def relation(a,b):
    out=[]
    for i in range(2):
        n=min(a[i+2],b[i+2])-max(a[i],b[i])
        q=n/min(a[i+2]-a[i],b[i+2]-b[i])
        order='before' if center(a)[i]<center(b)[i] else 'after'
        out.append({'overlap'} if q>=.6 else {order} if q<=.4 else {order,'overlap'})
    return out

def cover(edges):
    nodes=sorted(set(i for e in edges for i in e))
    if len(nodes)<=16:
        for k in range(len(nodes)+1):
            for group in combinations(nodes,k):
                if all(i in group or j in group for i,j in edges):return list(group)
    out=[]
    while edges:
        node=Counter(i for pair in edges for i in pair).most_common(1)[0][0]
        out.append(node)
        edges=[e for e in edges if node not in e]
    return out

def global_metric(src,gen):
    pairs,miss,extra=assign(regions(src),regions(gen),lambda a,b:affinity(a,b,True),.39)
    A,ra,links,edges,conflicts=[],[],[],[],[]
    for x,y,c in pairs:
        links.append(event('block',x,y,confidence=c))
        if not overlap(norm(x),norm(y)):A.append(event('disjoint',x,y))
    for before,items,other,pages in [(True,miss,extra,gen),(False,extra,miss,src)]:
        for r in items:
            x,y=(r,None) if before else (None,r)
            duplicate=any(r['digest']==pair[int(before)]['digest'] for pair in pairs)
            no_overlap=not any(overlap(norm(r),norm(t)) for t in regions(pages))
            if duplicate or ((not other or no_overlap) and empty(r,pages)):
                A.append(event('duplicate' if duplicate else 'absent block',x,y))
            else:ra.append(event('block unmatched',x,y))
    for i,j in combinations(range(len(pairs)),2):
        a,b,_=pairs[i]
        c,d,_=pairs[j]
        s,t=relation(norm(a),norm(c)),relation(norm(b),norm(d))
        if any(not (u&v) for u,v in zip(s,t)):
            edges.append((i,j))
            conflicts.append(dict(src=[a['id'],c['id']],gen=[b['id'],d['id']],
                                  before=list(map(sorted,s)),after=list(map(sorted,t))))
    B=[event('relation conflict',*pairs[i][:2]) for i in cover(edges)]
    result=metric(part(A,ra,len(pairs)),part(B,[],len(pairs)*(len(pairs)-1)//2))
    result.update(matches=links,conflicts=conflicts)
    return result
