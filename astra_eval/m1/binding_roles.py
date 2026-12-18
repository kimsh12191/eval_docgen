"""Independent label and counterpart transport for unresolved M1-B changes."""
import re
import numpy as np
import cv2 as cv
from astra_eval.core.vision import center,inside,crop,clean
from astra_eval.m1.field_graph import iskey
from astra_eval.core.pixels import ink_count, stamp, stamp_similarity
from astra_eval.m1.relation_graph import move

def payload(text):
    # Numbers without a field name and full addresses are not header evidence.
    t=clean(text)
    if not t:return False
    return (sum(c.isdigit() for c in t)>=max(3,len(t)*.55)
            or bool(re.search(r'(특별시|광역시|[가-힣]{2,}[시도][가-힣]{1,}[구군시][가-힣]+[로동읍면리길]$)',t)))

def column(cells,b,axis):
    """Find child slots sharing the lower or right edge (also merged headers)."""
    x,y,u,v=b
    if axis=='below':
        return sorted([a for a in cells if 0<a[1]-v<=9 and x-4<=a[0] and a[2]<=u+4])
    return sorted([a for a in cells if 0<a[0]-u<=9 and y-4<=a[1] and a[3]<=v+4])

def patch(pg,b):
    x,y,u,v=b
    if min(x,y)<0 or u>pg['shape'][1] or v>pg['shape'][0] or min(u-x,v-y)<8:return None
    return pg['_gray'][y+2:v-2,x+2:u-2]

def identical(a,b):
    if a is None or b is None or a.shape!=b.shape:return False
    return np.array_equal(a,b) or np.mean(cv.absdiff(a,b)>35)<.001

def side_text(pg,rect):
    return ''.join(clean(w['text']) for w in pg['words'] if inside(center(w['box']),rect))

def cell_at(pg,r):
    xy=center(r)
    return next((b for block in pg['blocks'] for b in block['cells'] if inside(xy,b)),None)

def pair_geometry(c,src,gen,m):
    # Derive a pair from a verified two-cycle, never from simple replacements.
    a,b=c['src'],c['gen']
    p,g=src[a['page']-1],gen[b['page']-1]
    dx,dy=b['box'][0]-a['box'][0],b['box'][1]-a['box'][1]
    if 'swapped' in c:
        lookup={v['id']:v for v in m['graph']['src']['nodes']}
        labels=[lookup[i]['box'] for i in c['swapped']]
        runs=labels
    elif c['reason']=='crossed print runs':
        ev=c['support']
        if ev['cross']<.60 and ev['text']<.8:
            if ev['cross']<.45 or ev['cross']-ev['straight']<.32 or not iskey(c.get('key','')):return
        runs=c['src_cells']
        labels=[cell_at(p,r) for r in runs]
    else:return
    return p,g,dx,dy,labels,runs

def compare_children(p,g,dx,dy,sets):
    """Return whether each slot kept its contents, moved with its label, or changed."""
    if not all(sets):return
    arrays=[]
    for boxes in sets:
        old=[patch(p,b) for b in boxes]
        new=[patch(g,move(b,dx,dy)) for b in boxes]
        if any(z is None for z in old+new):return
        arrays.append((old,new))
    if not all(all(identical(a,b) for a,b in zip(*pair)) for pair in arrays):
        if all(len(row)==1 for row in sets):
            def score(i,j):
                a=stamp(p,sets[i][0])
                b=stamp(g,move(sets[j][0],dx,dy))
                return stamp_similarity(a,b)
            if min(score(0,1),score(1,0))>.88 and max(score(0,0),score(1,1))<.7:
                return 'moved_together'
        return
    # Light preprinted hints in an empty input do not identify a bound record.
    def substantial(z):
        return np.count_nonzero(cv.absdiff(z,int(np.median(z)))>75)>=20
    signatures=[[z for z in old if substantial(z)] for old,_ in arrays]
    if not any(signatures):return 'blank'
    if all(len(s)==1 for s in signatures):
        texts=[side_text(p,row[0]) for row in sets]
        if texts[0]==texts[1] and texts[0]:return 'indistinguishable'
        if stamp_similarity(stamp(p,sets[0][0]),stamp(p,sets[1][0]))>.92:return 'indistinguishable'
    return 'fixed' if all(signatures) else 'partly_blank'

def mark_state(pg,b):
    # A checkmark crossing the border of an otherwise square printed control.
    x,y,u,v=b
    h=v-y
    if h<8:return
    img=pg['_gray']
    left=max(0,x-round(h*2.45))
    top=max(0,y-h//2)
    roi=img[top:v+h//2,left:x+round(.25*h)]
    if not roi.size:return
    mask=(roi<165).astype('uint8')
    contours=cv.findContours(mask,cv.RETR_LIST,cv.CHAIN_APPROX_SIMPLE)[0]
    for ct in contours:
        l,t,w,d=cv.boundingRect(ct)
        if not (.48*h<=w<=1.45*h and .7*w<=d<=1.35*w and abs(top+t+d/2-(y+v)/2)<h*.38):continue
        if x-(left+l+w)>1.1*h:continue
        inside_mask=mask[t+2:t+d-2,l+2:l+w-2]
        if inside_mask.size and inside_mask.mean()<.03:
            return 'empty',[left+l,top+t,left+l+w,top+t+d]
    # Query a narrow band above the slot to separate an external stroke from
    # the square outline. Require a rising diagonal crossing the centre.
    if roi.shape[0]<h:return
    seg=cv.HoughLinesP(mask,1,np.pi/180,threshold=max(6,h//3),minLineLength=h*.74,maxLineGap=2)
    for x1,y1,x2,y2 in ([] if seg is None else seg.reshape(-1,4).tolist()):
        if (x2>x1 and y1-y2>h*.72 and 1<(y1-y2)/(x2-x1)<3.5 and top+y2<y+1
            and top+y1>y+h*.55 and left+x2>x-h*.65):
            return 'marked',[left,top,x,v]
    return None

def option_pair(p,g,dx,dy,runs):
    result=[]
    for r in runs:
        mark=mark_state(p,r)
        if not mark:return
        name,b=mark
        if not identical(patch(p,b),patch(g,move(b,dx,dy))):return
        result.append((name,b))
    if {k for k,_ in result}=={'marked','empty'}:return result

def role_evidence(c,src,gen,m):
    geo=pair_geometry(c,src,gen,m)
    if not geo:return
    p,g,dx,dy,labels,runs=geo
    words=[c.get('key',''),c.get('other','')]
    def result(status,edge,reason,anchors=()):
        return dict(decision=status,edge=edge,reason=reason,
                    label_boxes=runs,anchor_boxes=anchors,offset=[dx,dy])
    if any(payload(t) for t in words):
        return result('review','payload','possible owner reassignment; a value permutation alone does not prove schema loss')
    # Nearest surviving secondary captions below each changed string are
    # binding evidence even if one vertical border was not segmented.
    if abs(runs[0][1]-runs[1][1])<6 and c.get('src_cells'):
        targets=[]
        for x,y,u,v in runs:
            mid=(x+u)/2
            span=abs(center(runs[0])[0]-center(runs[1])[0])*.47
            candidates=[w for w in p['words'] if 0<=w['box'][1]-v<1.25*(v-y)
                        and abs(center(w['box'])[0]-mid)<span and re.search('[a-zA-Z]{2}',w['text'])]
            if candidates:targets.append([w['box'] for w in candidates])
        if (len(targets)==2 and compare_children(p,g,dx,dy,targets)=='fixed'
                and all(re.search('[가-힣]',t) for t in words)):
            return result('loss','secondary_label','secondary captions retained while primary labels crossed',targets)
    if labels[0]==labels[1] or None in labels:
        checked=option_pair(p,g,dx,dy,runs)
        if checked:
            return result('loss','option','selected control retained while two option labels exchanged',
                          [[r] for s,r in checked])
        return result('review','within_cell','no distinctive control state')
    if c.get('swapped'):
        leads=[]
        for box in labels:
            ws=[w['box'] for w in p['words'] if inside(center(w['box']),box)]
            if ws:leads.append(min(ws))
        if len(leads)==2 and all(b[0]-l[0]>1.15*(b[3]-b[1]) for b,l in zip(leads,labels)):
            selected=option_pair(p,g,dx,dy,leads)
            if selected:return result('loss','option','mark and empty control stay in place',[[b] for _,b in selected])
    cells=[b for block in p['blocks'] for b in block['cells']]
    l,r=labels
    same_row=abs(l[1]-r[1])<=5 and abs(l[3]-r[3])<=5
    same_col=abs(l[0]-r[0])<=5 and abs(l[2]-r[2])<=5
    if not (same_row or same_col):return
    # Text fragments in numeric cells must not become labels just because
    # the differing digits happen to be short.
    names=[side_text(p,b) for b in labels]
    if any(payload(t) for t in names):return result('review','payload','numeric or address-bearing slots')
    known=any(iskey(t) for t in names+words)
    adjacent=[column(cells,b,'right') for b in labels]
    under=[column(cells,b,'below') for b in labels]
    def check(axis,sets):
        if not all(sets):return
        if any(a in labels for row in sets for a in row):return
        state=compare_children(p,g,dx,dy,sets)
        if not state:return
        if state=='moved_together':
            return result('preserved',axis,'linked targets followed their labels',sets)
        if state in ('blank','indistinguishable'):return
        parent=[patch(p,b) for b in labels]
        child=[patch(p,row[0]) for row in sets]
        if any(a is None for a in parent+child):return
        shade=all(abs(float(np.median(a))-float(np.median(b)))>=13 for a,b in zip(parent,child))
        typed=any(payload(side_text(p,b)) for row in sets for b in row)
        split=all(len(row)>1 for row in sets)
        if axis=='right':
            if not (shade or (known and typed) or (typed and same_row and len(adjacent[0])==len(adjacent[1])==1)):return
        elif not (known or typed or split or shade):return
        if state=='partly_blank' and not (axis=='below' and (shade or known) and typed):return
        return result('loss',axis,'labels crossed; distinct subordinate slots remain fixed',sets)
    # Retain both language rows when a bilingual header shares a cell.
    inner=[]
    for box,run in zip(labels,runs):
        if run==box:break
        x,y,u,v=box
        below=[x,run[3]+1,u,v]
        sub=patch(p,below)
        if sub is None or ink_count(sub,40)<35 or not identical(sub,patch(g,move(below,dx,dy))):break
        if not re.search('[a-z]{2}',side_text(p,below)):break
        inner.append([below])
    if len(inner)==2 and compare_children(p,g,dx,dy,inner)=='fixed':
        return result('loss','secondary_label','secondary captions retained while primary labels crossed',inner)
    if same_row:
        horizontal=check('right',adjacent)
        if horizontal:return horizontal
        vertical=check('below',under)
        if vertical:return vertical
    elif same_col:
        horizontal=check('right',adjacent)
        if horizontal:return horizontal
    return result('review','undetermined','missing or indistinguishable stationary targets')


def complementary(changes):
    """Recover OCR cycles when cell transport links are missing on both sides."""
    alternatives=[c for c in changes if c['reason']=='possible displaced label']
    for i,a in enumerate(alternatives):
        for b in alternatives[:i]:
            if a['key']!=b.get('other') or b['key']!=a.get('other'):continue
            if any(a[s]['page']!=b[s]['page'] for s in ('src','gen')):continue
            if not (iskey(a['key']) or iskey(b['key'])):continue
            if max(abs((a['gen']['box'][j]-a['src']['box'][j])-
                       (b['gen']['box'][j]-b['src']['box'][j])) for j in (0,1))>3:continue
            def union(s):
                rect=[f(v) for f,v in zip((min,min,max,max),zip(a[s]['box'],b[s]['box']))]
                return dict(a[s],box=rect)
            yield dict(a,reason='reciprocal labels',swapped=[a['src']['id'],b['src']['id']],
                       src=union('src'),gen=union('gen'))

def qualifier(c,src,gen):
    if c['reason']!='qualifier erased under retained heading':return
    # A parenthesized restriction narrows the scope of a surviving title.
    p=src[c['src']['page']-1]
    g=gen[c['gen']['page']-1]
    box=c['src']['box']
    terms=[w['text'] for w in p['words'] if inside(center(w['box']),box)]
    text=''.join(terms)
    if not re.fullmatch(r'[(（][^()（）]{2,22}(?:전용|용|대상|한정|한함)[)）]',text):return
    if any(clean(text) in clean(w['text']) for pg in gen for w in pg['words']):return
    b=cell_at(p,box)
    if not b or not any(inside(center(t),b) for t in c['stationary']):return
    new=c['gen']['box']
    if cell_at(g,new) is None:return
    return dict(decision='loss',edge='scope',reason='scope restriction erased from retained title',
                label_boxes=[box],anchor_boxes=[c['stationary']],offset=[new[i]-box[i] for i in (0,1)])
