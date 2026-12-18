"""M2: local cell topology and field placement."""
from collections import Counter, defaultdict
from astra_eval.core.vision import center, crop, enclosing, inside, local, size
from astra_eval.core.matching import affinity, assign, distance, similarity
from astra_eval.core.scoring import event, metric, part
from astra_eval.core.labels import is_field, canonical, patch_exists, possible
from astra_eval.core.regions import empty, regions

def lattice(r):
    # Map every cell to four ordered boundary indices. Ignore physical widths.
    axes=[]
    for axis in [0,1]:
        coords=sorted(set(c[i] for c in r['cells'] for i in (axis,axis+2)))
        margin=max(6,r['shape'][1]*.005)
        rank={}
        for v in coords:
            if not rank or v-start>margin:
                start=v
                level=0 if not rank else level+1
            rank[v]=level
        axes.append(rank)
    return [tuple(axes[i%2][v] for i,v in enumerate(c)) for c in r['cells']]

def compare_grid(a,b):
    x,y=lattice(a),lattice(b)
    if Counter(x)==Counter(y):return []
    # Use registered physical edges for local edits, avoiding rank cascades.
    def edits(x,y):
        ys=set(y)
        return [i for i,c in enumerate(x) if c not in ys]
    ax,by=edits(x,y),edits(y,x)
    def residual(a,b):
        w,h=size(a['box'])
        def relative(r):
            x,y,_,_=r['box']
            u,v=size(r['box'])
            return [((l-x)/u,(t-y)/v,(m-x)/u,(n-y)/v) for l,t,m,n in r['cells']]
        x,y=relative(a),relative(b)
        return [i for i,c in enumerate(x) if not any(distance(c,d)<max(.004,3/min(w,h)) for d in y)]
    aa,bb=residual(a,b),residual(b,a)
    if len(aa)+len(bb)<len(ax)+len(by):ax,by=aa,bb
    n=max(abs(len(x)-len(y)),min(len(ax),len(by)),1)
    return [event('grid edit',a,b,count=n,cells=[len(x),len(y)],
                  src_cells=[a['cells'][i] for i in ax],gen_cells=[b['cells'][i] for i in by])]

def labels(r):
    groups=defaultdict(list)
    for i,a in enumerate(r['labels']):groups[a['cell'] if r['cells'] else i].append(a)
    out=[]
    for i,g in groups.items():
        key=canonical(''.join(a['text'] for a in g))
        if not possible(key):continue
        first=r['cells'] and r['cells'][i][1]-r['box'][1]<5
        header=any(0<=d[1]-r['cells'][i][3]<12 and d[0]>=r['cells'][i][0]-4 and d[2]<=r['cells'][i][2]+4
                   and size(d)[0]<.9*size(r['cells'][i])[0] for d in r['cells'])
        if (is_field(key) and (not r['cells'] or not any(
                abs(d[0]-r['cells'][i][0])<4 and abs(d[2]-r['cells'][i][2])<4 and d[3]<r['cells'][i][1] for d in r['cells']))) or first or header or (r.get('kv') and len(key)<=6):
            b=enclosing([a['box'] for a in g])
            out.append(dict(id=r['id'],page=r['page'],box=b,key=key,pos=local(b,r['box']),_r=r))
    return out

def local_metric(src,gen):
    def candidates(p):return [r for r in regions(p) if r['cells'] or r.get('kv')]
    same,miss,extra=assign(candidates(src),candidates(gen),lambda a,b:affinity(a,b,False),.37)
    A,B,ra,rb,links=[],[],[],[],[]
    la=gb=0
    for x,y,c in same:
        links.append(event('region',x,y,confidence=c))
        if bool(x['cells'])!=bool(y['cells']):
            rb.append(event('grid vs unruled',x,y))
        elif x['cells']:
            gb+=1
            B+=compare_grid(x,y)
        a,b=labels(x),labels(y)
        if x['digest']==y['digest']:
            la+=len(a)
            continue
        paired,lost,added=assign(a,b,lambda u,v:similarity(u['key'],v['key'])-.13*distance(u['pos'],v['pos']),.69)
        la+=len(paired)
        for u,v,_ in paired:
            d=distance(u['pos'],v['pos'])
            if d>.15+1e-8:A.append(event('label shift',u,v,key=u['key'],shift=round(d,5)))
        for u in lost[:12]:
            roi=crop(y['_gray'],y['box'])
            found=patch_exists(u,[{'_gray':roi,'shape':roi.shape,'page':y['page']}],.82)
            if found:found['box']=[v+y['box'][i%2] for i,v in enumerate(found['box'])]
            if found:
                d=distance(u['pos'],local(found['box'],y['box']))
                if d>.15+1e-8 and abs(d)<1.05:
                    A.append(event('visual label shift',u,found,key=u['key'],shift=round(d,5)))
            elif x['box']==y['box'] and crop(y['_gray'],u['box']).std()<8:
                A.append(event('label cleared',u,y,key=u['key']))
            else:ra.append(event('label not confirmed',u,y,key=u['key']))
        if len(lost)>12:ra.append(event('verification budget',x,y,remaining=len(lost)-12))
        for v in added:
            new_parent=False
            if x['box']==y['box'] and len(y['cells'])>len(x['cells']) and len(v['key'])>=3:
                cell=next((c for c in y['cells'] if inside(center(v['box']),c)),None)
                if cell:
                    new_parent=(sum(0<d[1]-cell[3]<12 and d[0]>=cell[0]-4 and d[2]<=cell[2]+4 for d in y['cells'])>=2
                                and not any(distance(c,cell)<6 for c in x['cells']))
            if new_parent or (y['box']==x['box'] and crop(x['_gray'],v['box']).std()<8 and
                (is_field(v['key']) or (len(v['key'])>=3 and len(y['cells'])>len(x['cells'])))):
                A.append(event('new label',x,v,key=v['key']))
            else:ra.append(event('possible new label',x,v,key=v['key']))
    for r in miss+extra:
        before=any(r is z for z in miss)
        x,y=(r,None) if before else (None,r)
        if empty(r,gen if before else src) and not (extra if before else miss):
            A.append(event('absent region',x,y,count=max(1,len(labels(r)))))
            if r['cells']:B.append(event('absent grid',x,y,count=len(r['cells'])))
        else:
            # If confirmed, count as the deterministic absent region / absent grid would.
            ra.append(event('region unmatched',x,y,loss_count=max(1,len(labels(r)))))
            rb.append(event('region unmatched',x,y,loss_count=len(r['cells'])))
    result=metric(part(A,ra,la),part(B,rb,gb))
    result['matches']=links
    return result
