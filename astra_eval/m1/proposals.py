"""Infer page-to-page local registration and generate bounded questions for M1."""
from collections import defaultdict
import re
import cv2 as cv
import numpy as np
from astra_eval.core.vision import center,inside,size,crop
from astra_eval.core.scoring import event, part, metric
from astra_eval.core.labels import FIELD
from astra_eval.core.pixels import ink_count
from astra_eval.core.vision import clean

def core(p,box):
    x=crop(p['_gray'],box)
    return x[2:-2,2:-2] if min(x.shape)>6 else x

def extent(p,box,factor=1):
    h,w=p['shape']
    x,y,u,v=box
    dx=round(max((u-x)*.6,w*.09)*factor)
    dy=round(max((v-y)*.75,w*.055)*factor)
    return [max(x-dx,0),max(y-dy,0),min(u+dx,w),min(v+dy,h)]

def anchors(m):
    lookup=[{v['id']:v for v in m['graph'][side]['nodes'] if v['kind']=='cell'} for side in ('src','gen')]
    a,b=lookup
    offsets=defaultdict(list)
    for x,y,w in m.get('transport',{}).get('pairs',[]):
        if w<.80:continue
        i,j=a[x],b[y]
        if max(abs(z-t) for z,t in zip(size(i['box']),size(j['box'])))>5:continue
        cx,cy=center(i['box'])
        dx,dy=center(j['box'])
        offsets[i['page']].append((x,cx,cy,j['page'],round(dx-cx),round(dy-cy)))
    return a,b,offsets

def locate(cell,offsets,gen):
    # Each anchor votes for a translation and destination page. Local support
    # allows a moved table to have a different transform from the page title.
    x,y=center(cell['box'])
    def dist(row):
        _,u,v,*_=row
        return abs(x-u)+2*abs(y-v)
    near=sorted((row for row in offsets[cell['page']] if row[0]!=cell['id']),key=dist)[:8]
    if len(near)<3:return None
    def allies(row):
        return [r for r in near if r[3]==row[3] and abs(r[4]-row[4])<=3 and abs(r[5]-row[5])<=3]
    support=max(map(allies,near),key=lambda group:sum(1/(100+dist(z)) for z in group))
    if len(support)<max(3,len(near)*.5):return None
    j=support[0][3]
    dx,dy=[int(np.median([r[k] for r in support])) for k in (4,5)]
    rect=[v+(dy if k%2 else dx) for k,v in enumerate(cell['box'])]
    h,w=gen[j-1]['shape']
    if rect[0]<0 or rect[1]<0 or rect[2]>w or rect[3]>h:return None
    return dict(id='projection/'+cell['id'],page=j,box=rect),len(support)

def design(src,gen,m):
    """Return review candidates; only images and previous observations enter."""
    if any(p['error'] or not p['words'] or not p['blocks'] for p in src+gen):return []
    if [(p['digest'],p['shape']) for p in src]==[(p['digest'],p['shape']) for p in gen]:return []
    if 'graph' not in m or 'transport' not in m:return []
    a,b,offsets=anchors(m)
    match={x:y for x,y,w in m.get('transport',{}).get('pairs',[]) if w>.77}
    by_xy={(v['page'],tuple(v['box'])):k for k,v in a.items()}
    out=[]
    def emit(ax,reason,p,q,priority,**more):
        e=event(reason,p,q,**more)
        e.update(axis=ax,priority=priority)
        out.append(e)
    for k,p in a.items():
        t=p['text']
        if len(t)>22 or any(c.isdigit() for c in t):continue
        z=locate(p,offsets,gen)
        if not z:continue
        q,n=z
        old=core(src[p['page']-1],p['box'])
        new=core(gen[q['page']-1],q['box'])
        if old.shape!=new.shape or not old.size or np.array_equal(old,new):continue
        if t and ink_count(old,45)>25 and ink_count(new,45)>25 and not np.array_equal(old,new):
            # Even if transport could not read the second label, a different
            # token in a geometrically stable slot merits a binding check.
            near=[d for d in b.values() if d['page']==q['page'] and
                  max(abs(u-v) for u,v in zip(d['box'],q['box']))<=3]
            if near and near[0]['text'] and near[0]['text']!=t and not any(c.isdigit() for c in near[0]['text']):
                alt=near[0]['text']
                if k in match or any(d['text']==alt for d in a.values()):
                    emit('B','possible displaced label',p,q,5,key=t,other=alt,votes=n)
        if k in match:
            dest=b[match[k]]
            if dest['page']!=q['page']:continue
            other=by_xy.get((p['page'],tuple(v+u-w for v,u,w in zip(dest['box'],p['box'],q['box']))))
            if not other or other<=k or other not in match:continue
            v=b[match[other]]
            if v['page']!=q['page'] or v['box']!=q['box'] or t==a[other]['text']:continue
            if len(a[other]['text'])>22 or any(c.isdigit() for c in a[other]['text']):continue
            def union(first,last):
                return dict(first,box=[(min if i<2 else max)(x,y) for i,(x,y) in enumerate(zip(first['box'],last['box']))])
            emit('B','slot exchange',union(p,a[other]),union(q,dest),8,
                 key=t,other=a[other]['text'],votes=n,swapped=[k,other])
            continue
        before,after=ink_count(old,45),ink_count(new,45)
        if before<20:continue
        if after<.12*before:
            # Separate keys from payloads. A disappearance without a readable
            # key, or repeated token elsewhere, is uncertain and goes to review.
            header=bool(t and FIELD.search(t))
            repeat=bool(t and any(t==d['text'] for d in b.values()))
            priority=8 if header and not repeat else 4 if t else 2
            emit('A','print absent at aligned slot',p,q,priority,key=t or 'unreadable',
                 votes=n,repeat=repeat,field_hint=header,ink=[before,after])
    # Include ambiguous M1 witnesses even for wholesale redesigns.
    for ax in 'AB':
        for r in m[ax]['review']:
            x,y=r.get('src'),r.get('gen')
            if not x:continue
            if not y:
                x0=a.get(x['id'],x)
                z=locate(x0,offsets,gen)
                if not z:continue
                y=z[0]
            emit(ax,'unresolved correspondence',x,y,4 if ax=='B' else 3,key=r.get('key','')[:28],
                 before=r.get('before',''),after=r.get('after',''))
    out.sort(key=lambda v:-v['priority'])
    return out

def overlaps(x,y):
    a,b=x['src'],y['src']
    return bool(a and b and a['page']==b['page'] and (
        inside(center(a['box']),b['box']) or inside(center(b['box']),a['box'])))

def framed(p,box):
    # Reject the old location of a moved row even when blank.
    x,y,u,v=box
    im=p['_gray']
    sides=(im[max(0,y-3):y+4,x:u],im[max(0,v-3):v+4,x:u],
           im[y:v,max(0,x-3):x+4].T,im[y:v,max(0,u-3):u+4].T)
    return all(a.size and (a<220).mean(axis=1).max()>.88 for a in sides)

def certain(c,m,gen):
    if not (c.get('field_hint') and len(c['key'])>=3 and not c['repeat']
            and c['votes']>=6 and c['ink'][1]==0):return False
    if any(c['key']==r.get('key') for r in m['matches']):return False
    if any(c['key'] in n.get('text','') for n in m['graph']['gen']['nodes']):return False
    # Count only standalone labels. A mention inside a longer explanatory
    # sentence is not itself another slot.
    for pg in gen:
        words=[clean(w['text']) for w in pg['words']]
        if any(c['key']==''.join(words[i:j]) for i in range(len(words))
               for j in range(i+1,min(i+len(c['key']),len(words))+1)):return False
    return framed(gen[c['gen']['page']-1],c['gen']['box'])

def adjudicate(m,confirmed,unknown=()):
    # One witness per original footprint. Deletion supersedes a dependent edge.
    parts={}
    for ax in 'AB':
        part0=m[ax]
        events=list(part0['events'])
        review=list(part0['review'])
        for c in confirmed:
            if c['axis']!=ax:continue
            if any(overlaps(c,e) for e in events):continue
            if ax=='B' and any(overlaps(c,e) for e in parts['A']['events']):continue
            if ax=='A' and any(overlaps(c,e) for e in m['B']['events']):continue
            events.append(c)
            review=[r for r in review if not (r.get('key')==c['key'] and overlaps(c,r))]
        review.extend(c for c in unknown if c['axis']==ax)
        parts[ax]=part(events,review,part0['observed'])
    return {**m,**metric(parts['A'],parts['B'])}

def shortlist(candidates,m,limit=3):
    selected=[]
    for c in candidates:
        if m[c['axis']]['defects']:continue
        if any(overlaps(c,z) for z in selected+m['A']['events']+m['B']['events']):continue
        if not selected and c['priority']<4:break
        selected.append(c)
        if len(selected)>=limit:break
    return selected

def fixed_bindings(src,gen,m,c):
    """Prove a two-cycle of label nodes with stationary, distinct right edges."""
    if not all(re.fullmatch('[가-힣A-Za-z]{2,}',k) for k in (c['key'],c['other'])):return
    a,b,_=anchors(m)
    links={x:y for x,y,w in m['transport']['pairs'] if w>=.85}
    first,second=c['swapped']
    if any(k not in links or b[links[k]]['text']!=a[k]['text'] for k in (first,second)):return
    rows=[]
    pictures=[]
    for k,other in [(first,second),(second,first)]:
        left,right=a[k],b[links[other]]
        s,g=src[left['page']-1],gen[right['page']-1]
        pair=[]
        for page,ref in [(s,left),(g,right)]:
            x,y,u,v=ref['box']
            if x!=c['src' if page is s else 'gen']['box'][0]:return
            boxes=[box for block in page['blocks'] for box in block['cells']
                   if 0<=box[0]-u<=8 and abs(box[1]-y)<=3 and abs(box[3]-v)<=3
                   and size(box)[0]>u-x]
            if len(boxes)!=1:return
            patch=core(page,boxes[0])
            # A repeated label column has different fill from its input cells.
            if patch.size==0 or np.median(patch)-np.median(core(page,ref['box']))<15:return
            pair.append((boxes[0],patch))
        if not np.array_equal(pair[0][1],pair[1][1]):return
        rows.append([pair[0][0],pair[1][0]])
        pictures.append(pair[0][1])
    if max(ink_count(x,45) for x in pictures)<40 or np.array_equal(*pictures):return
    if abs(rows[0][0][0]-rows[1][0][0])>3:return
    return rows
