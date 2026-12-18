"""Subcell graph: register printing, separate changed ink runs from stable neighbours."""
from collections import Counter
import numpy as np
import cv2 as cv
from astra_eval.core.vision import center,inside,crop,clean
from astra_eval.core.scoring import event
from astra_eval.core.matching import sequence_ratio
from astra_eval.core.pixels import ink_count, stamp, stamp_similarity

def move(box,dx,dy):
    x,y,u,v=box
    return [x+dx,y+dy,u+dx,v+dy]

def context(pg,box):
    x,y,u,v=box
    words=[]
    for w in pg['words']:
        l,t,r,b=w['box']
        if not y-4<=(t+b)/2<=v+4 or r<x or l>u:continue
        text=w['text']
        if r-l>1.45*(u-x):
            n=len(text)/max(1,r-l)
            text=text[max(0,round((x-l)*n)):round((u-l)*n)]
        elif not x-6<=(l+r)/2<=u+6:continue
        words.append(clean(text.strip('口□')))
    return ''.join(words)[:48]

def offsets(p,gen,votes):
    # Restrict to translations supported by other cells. Geometry alone
    # cannot establish a changed edge, so registration is only a hypothesis.
    counts=Counter(tuple(row[3:]) for row in votes)
    if p['page']<=len(gen):counts[(p['page'],0,0)]+=3
    selected=[]
    for (j,dx,dy),cnt in counts.most_common():
        if cnt<3 or len(selected)>=5:break
        if any(j==k and abs(x-dx)<=2 and abs(y-dy)<=2 for k,x,y in selected):continue
        selected.append((j,dx,dy))
    return selected

def residuals(p,g,dx,dy):
    h,w=p['shape']
    H,W=g['shape']
    x0,y0=max(0,-dx),max(0,-dy)
    frame=[x0,y0,min(w,W-dx),min(h,H-dy)]
    if frame[2]-x0<50 or frame[3]-y0<30:return
    a,b=crop(p['_gray'],frame),crop(g['_gray'],move(frame,dx,dy))
    delta=cv.absdiff(a,b)
    # Avoid turning full reflow or photographs into independent edits.
    if np.count_nonzero(delta>40)>.12*delta.size:return
    scale=max(1,min(w,h)/1200)
    gap=round(14*scale)
    diff=(delta>45).astype('uint8')
    mask=cv.dilate(diff,np.ones((4,gap),np.uint8))
    contours=cv.findContours(mask,cv.RETR_EXTERNAL,cv.CHAIN_APPROX_SIMPLE)[0]
    for cnt in contours:
        x,y,u,v=cv.boundingRect(cnt)
        if v<10 or v>95*scale or u<gap+12 or u>w*.84:continue
        region=[max(0,x-12),max(0,y-12),min(a.shape[1],x+u+12),min(a.shape[0],y+v+12)]
        x1,y1,x2,y2=cv.boundingRect(diff[y:y+v,x:x+u])
        box=[x+x1,y+y1,x+x1+x2,y+y1+y2]
        if y2<8 or x2<15:continue
        before,after=crop(a,box),crop(b,box)
        changed=int(crop(diff,box).sum())
        if changed<40 or changed<.025*before.size:continue
        around=int(crop(diff,region).sum())-changed
        if around>max(20,.18*changed):continue
        old,new=ink_count(before,40),ink_count(after,40)
        if old<30:continue
        rect=move(box,x0,y0)
        dest=move(rect,dx,dy)
        yield dict(src=dict(id='run',page=p['page'],box=rect),
                   gen=dict(id='run',page=g['page'],box=dest),
                   key=context(p,rect),now=context(g,dest),ink=[old,new],changed=changed)

def stitched(parts,p,g,dx,dy):
    # Widely spaced Hangul and multiline cell tokens can be split by OCR.
    rows=[]
    for a in sorted(parts,key=lambda t:t['src']['box'][0]):
        x,y,u,v=a['src']['box']
        for r in rows:
            l,t,h,b=r[-1]['src']['box']
            if (abs(t-y)+abs(b-v)<=7 and 0<=x-h<=3.25*(v-y)
                and max(h-l,u-x)<2.65*(v-y) and max(x-h,1)<80):
                r.append(a)
                break
        else:rows.append([a])
    for r in rows:
        if len(r)==1:
            yield r[0]
            continue
        boxes=[a['src']['box'] for a in r]
        box=[f(z) for f,z in zip((min,min,max,max),zip(*boxes))]
        dest=move(box,dx,dy)
        yield dict(src=dict(id='line',page=p['page'],box=box),gen=dict(id='line',page=g['page'],box=dest),
                   key=context(p,box),now=context(g,dest),changed=sum(a['changed'] for a in r),
                   ink=[sum(a['ink'][i] for a in r) for i in (0,1)])

def pairs(parts,p,g):
    active=[a for a in parts if min(a['ink'])>=35]
    if len(active)>45:return
    stamps=[(stamp(p,a['src']['box']),stamp(g,a['gen']['box'])) for a in active]
    for i,a in enumerate(active):
        for j,b in enumerate(active[:i]):
            x,y,u,v=a['src']['box']
            l,t,r,h=b['src']['box']
            if min(abs(x-l),abs(y-t))>1.5*max(v-y,h-t):continue
            if max(abs(x-l),abs(y-t))>max(p['shape'])*.38:continue
            if max(v-y,h-t)>min(v-y,h-t)*1.6:continue
            lex=min(sequence_ratio(a['key'],b['now']),sequence_ratio(b['key'],a['now']))
            diag=max(sequence_ratio(k['key'],k['now']) for k in (a,b))
            aa,ab=stamps[i]
            ba,bb=stamps[j]
            cross=min(stamp_similarity(aa,bb),stamp_similarity(ab,ba))
            straight=max(stamp_similarity(aa,ab),stamp_similarity(ba,bb))
            if not (lex>=.7 and lex>diag+.12 or cross>=.42 and cross>straight+.10
                    or max(sequence_ratio(a['key'],b['now']),sequence_ratio(b['key'],a['now']))==1 and cross>.25 and cross>straight):continue
            yield a,b,dict(text=round(lex,3),cross=cross,straight=straight)


def stable(p,g,rect,dx,dy):
    a=crop(p['_gray'],rect)
    b=move(rect,dx,dy)
    if min(b)<0:return False
    dest=crop(g['_gray'],b)
    return a.shape==dest.shape and ink_count(a,40)>25 and np.array_equal(a,dest)

def neighbours(p,g,box,dx,dy):
    x,y,u,v=box
    h=v-y
    return [w['box'] for w in p['words'] if u<=w['box'][0]<=u+max(h*10,100)
            and y<=center(w['box'])[1]<=v and stable(p,g,w['box'],dx,dy)]

def attached(p,g,a,b,dx,dy,ev):
    # Two crossed labels must have a distinct stationary partner apiece.
    # Swapping two numbers or changing values under unmoved keys is ambiguous.
    if ev['cross']<.72 or ev['cross']-ev['straight']<.15:return
    xs=[r['src']['box'] for r in (a,b)]
    if abs(xs[0][0]-xs[1][0])>12:return
    if any(c.isdigit() for r in (a,b) for c in r['key']+r['now']):return
    pair=[]
    for box in xs:
        linked=neighbours(p,g,box,dx,dy)
        if not linked:return
        other=min(linked)
        x,y,u,v=box
        # Require a separator and a boundary on the label's left. A value
        # column is not a role simply because its neighbouring text survived.
        strip=p['_gray'][y:v,max(0,x-55):x]
        split=p['_gray'][y:v,u:other[0]]
        if any(not band.size or not (np.max(band,axis=0)<205).any() for band in (strip,split)):return
        pair.append(other)
    if abs(pair[0][0]-pair[1][0])>10:return
    if np.array_equal(*(crop(p['_gray'],o) for o in pair)):return
    return pair

def loss(p,g,a,dx,dy):
    box=a['src']['box']
    x,y,u,v=box
    h=v-y
    H,W=p['shape']
    if a['ink'][1]>a['ink'][0]*.05:return
    key=a['key']
    # Header band with centred reversed text covering multiple child columns.
    row=p['_gray'][(y+v)//2,:]
    bg=int(np.median(crop(g['_gray'],a['gen']['box'])))
    left=row[:x]
    right=row[u:]
    wide=(bg<185 and abs((x+u)/2-W/2)<W*.11 and
          all(len(z) and np.mean(np.abs(z.astype(int)-bg)<10)>.6 for z in (left,right)))
    kids=[w['box'] for w in p['words'] if v<w['box'][1]<v+5*h and stable(p,g,w['box'],dx,dy)]
    if wide and len(kids)>=2 and len(key)>=2:
        return 'section heading erased',kids[:6],True
    # Link the question to surviving choice text on the same baseline.
    options=neighbours(p,g,box,dx,dy)
    original=''.join(w['text'] for w in p['words'] if inside(center(w['box']),box))
    if len(key)>=6 and options and '?' in original:
        return 'question erased beside surviving controls',options,True
    # A centred spanning title has a wide whitespace margin above its fields.
    band=p['_gray'][y:v,max(0,x-3*h):min(W,u+3*h)]
    centred=abs((x+u)/2-W/2)<.11*W or (len(kids)>=3 and
             min(z[0] for z in kids)<x and max(z[2] for z in kids)>u)
    if (centred and len(kids)>=2 and ink_count(band,40)<a['ink'][0]*1.25 and u-x>3*h
        and not any(c.isdigit() for c in key)):
        return 'possible missing parent heading',kids[:6],False
    upper=[w['box'] for w in p['words'] if abs(center(w['box'])[0]-center(box)[0])<h
           and y-2*h<=w['box'][3]<=y and stable(p,g,w['box'],dx,dy)]
    if upper and bg<246 and len(key)>=3 and not any(c.isdigit() for c in key):
        return 'qualifier erased under retained heading',upper,False

def evidence(src,gen,votes):
    candidates=[]
    words=[Counter(clean(w['text']) for page in pages for w in page['words']) for pages in (src,gen)]
    def displaced(a):
        k,t=a['key'],a['now']
        # Only propose numeric payloads when the original still exists elsewhere
        # and the replacement was already present at another source slot.
        return (k!=t and k.isdigit() and t.isdigit() and min(len(k),len(t))>=4 and
                all(w[k]==w[t]==1 for w in words))
    for p in src:
        for j,dx,dy in offsets(p,gen,votes[p['page']]):
            g=gen[j-1]
            runs=list(stitched(residuals(p,g,dx,dy),p,g,dx,dy))
            if len(runs)>45:continue
            used=set()
            for a,b,ev in pairs(runs,p,g):
                fixed=attached(p,g,a,b,dx,dy,ev)
                parts=sorted([a,b],key=lambda r:r['src']['box'][1::-1])
                def union(s):
                    rects=[r[s]['box'] for r in parts]
                    return dict(parts[0][s],box=[f(z) for f,z in zip((min,min,max,max),zip(*rects))])
                numeric=any(c.isdigit() for r in parts for c in r['key'])
                keys=[r['key'] or parts[1-i]['now'] or 'unreadable' for i,r in enumerate(parts)]
                c=event('crossed print runs',union('src'),union('gen'),axis='B',priority=6 if numeric else 8,
                        src_cells=[r['src']['box'] for r in parts],gen_cells=[r['gen']['box'] for r in parts],
                        key=keys[0],other=keys[1],support=ev,stationary=fixed,proven=bool(fixed))
                candidates.append(c)
                used.update([id(a),id(b)])
            for a in runs:
                if id(a) in used:continue
                proof=loss(p,g,a,dx,dy)
                if proof:
                    reason,boxes,ok=proof
                    candidates.append(dict(a,reason=reason,stationary=boxes,proven=ok,axis='B',priority=7))
                elif (displaced(a) or (a['src']['id']=='line' and not a['key'].isdigit()
                      and a['now'] and sequence_ratio(a['key'],a['now'])<.55)) and min(a['ink'])>90:
                    candidates.append(dict(a,reason='unresolved run reassignment',other=a['now'],
                                           axis='B',priority=6,proven=False))
    return sorted(candidates,key=lambda c:-c['priority'])
