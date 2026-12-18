"""Conservative M1 witnesses on slots vs records, and cropped repeated instances."""
from collections import Counter,defaultdict
from itertools import combinations
import re
import numpy as np
from astra_eval.core.vision import clean,center,crop,size
from astra_eval.core.matching import similarity
from astra_eval.core.scoring import event, metric, part
from astra_eval.core.labels import FIELD
from astra_eval.m1.transport import signature


def refs(m,s):
    return {n['id']:n for n in m['graph'][s]['nodes'] if n['kind']=='cell'}


def keys(p):
    words=defaultdict(list)
    for w in p['words']:
        t=clean(re.split(r'[(（:：]',w['text'])[0])
        if 2<=len(t)<=14 and not any(v.isdigit() for v in t):
            words[t].append(w['box'])
    return words


def bottom_loss(src,gen):
    """Look for a repeated set of keys losing a suffix at a physical cut.
    An unequal record count on its own is not evidence.
    """
    if len(src)!=len(gen):return []
    s,t=src[-1],gen[-1]
    h,w=t['shape']
    sh,sw=s['shape']
    def edge(p):
        im=p['_gray']
        band=im[-max(4,int(im.shape[0]*.005)):]
        return (np.mean(band[-1]<210)>.005 and np.mean(band<210)>.015)
    if not edge(t) or edge(s):return []
    a,b=keys(s),keys(t)
    # Use the shared line of several repeated markers as a self-calibrating
    # record interval. No form ID, exact label or fixed page zone is used.
    motifs=[]
    for token,boxes in a.items():
        if len(boxes)<3:continue
        pts=sorted(center(c)[1] for c in boxes)
        for u,v,z in zip(pts,pts[1:],pts[2:]):
            if z<.65*sh or v-u<.02*sh or abs((z-v)-(v-u))>.12*(v-u):continue
            motifs.append((token,z,(z-u)/2))
    if not motifs:return []
    def neighborhood(pitch):
        return [m for m in motifs if abs(m[2]-pitch)<pitch*.1]
    cluster=max((neighborhood(tau) for _,_,tau in motifs),key=lambda group:len({m[0] for m in group}))
    repeated={k for k,_,_ in cluster}
    if len(repeated)<4:return []
    tail=[k for k in repeated if len(a[k])>len(b.get(k,[]))]
    # Several distinct, parallel sequences must terminate early. The
    # surviving members guard against unrelated forms and OCR failure.
    retained=[k for k in repeated if len(b.get(k,[]))>=len(a[k])]
    focus=[k for k in tail if FIELD.search(k)]
    if len(tail)<2 or len(retained)<2 or not focus:return []
    key=max(sorted(focus),key=lambda k:max(r[1] for r in a[k]))
    last=max(a[key],key=lambda r:r[1])
    ref=dict(page=s['page'],id='repetition',box=last)
    cut=dict(page=t['page'],id='page-edge',box=[0,int(.95*h),w,h])
    return [event('incomplete instance at page cut',ref,cut,key=key,
                  reduced=sorted(focus),repeated=len(repeated),stable=len(retained))]


def side_groups(m):
    """Independent left-hand owners with common sub-fields.
    Recover a missing owner only if a sibling and shared fields survive.
    """
    a,b=refs(m,'src'),refs(m,'gen')
    def roles(nodes,m,side):
        groups=defaultdict(list)
        for x,r,y in m['graph'][side]['edges']:
            if r=='owned_by' and x in nodes and y in nodes:
                groups[y].append(x)
        return groups
    def clean_owner(n):
        return 2<=len(n['text'])<=14 and not any(c.isdigit() for c in n['text'])
    s,t=roles(a,m,'src'),roles(b,m,'gen')
    matches=dict((i,j) for i,j,v in m['transport']['pairs'] if v>=.8)
    # Identify the surviving owner first. Repeated keys belonging to a
    # *different* owner cannot provide evidence that this owner survived.
    for q in s:
        if q in matches or not clean_owner(a[q]):continue
        candidates=[j for j in t if len(t[j])==len(s[q]) and
                    similarity(a[q]['text'],b[j]['text'])>.84]
        if len(candidates)==1 and candidates[0] not in matches.values():
            matches[q]=candidates[0]
    events=[]
    for p,kids in s.items():
        if p in matches or not clean_owner(a[p]) or len(kids)<2:continue
        if any(a[p]['text'] in v['text'] for v in b.values()):continue
        # Distinct roles, not instances of the same record class.
        for q,others in s.items():
            if q==p or q not in matches or matches[q] not in t:continue
            if p.split('/')[0]!=q.split('/')[0]:continue
            if abs(a[p]['box'][0]-a[q]['box'][0])>4:continue
            if similarity(a[p]['text'],a[q]['text'])>.65:continue
            x=[a[i]['text'] for i in kids if a[i]['text'] and FIELD.search(a[i]['text'])]
            if len(set(x))<2:continue
            # Repeated labels plus a repeated sibling layout identify
            # structurally identical role-specific groups even with OCR gaps.
            if len(kids)!=len(others):continue
            if not all(abs(a[i]['box'][2]-a[j]['box'][2])<6 for i,j in zip(kids,others)):continue
            if not any(b[i]['text'] in x for i in t[matches[q]]):continue
            if any(v in matches and matches[v] not in t[matches[q]] for v in kids):continue
            if any(similarity(a[p]['text'],b[v]['text'])>.75 for v in t):continue
            events.append(event('distinct owner and its slots missing',a[p],b[matches[q]],key=a[p]['text'],slot_keys=x))
            break
    return events


def slot_edits(src,gen,m):
    """Separate labels moving without values from movement of a whole pair."""
    a,b=refs(m,'src'),refs(m,'gen')
    pairs={x:y for x,y,v in m['transport']['pairs'] if v>.81}
    by_loc={(v['page'],tuple(v['box'])):k for k,v in a.items()}
    target={(v['page'],tuple(v['box'])):k for k,v in b.items()}
    def slot(n):
        return (n['page'],tuple(n['box']))
    def is_key(n):
        x=n['text']
        return bool(2<=len(x)<=16 and not any(z.isdigit() for z in x) and FIELD.search(x))
    def pixels(ps,n):
        return crop(ps[n['page']-1]['_gray'],n['box'])
    above=defaultdict(list)
    for x,r,y in m['graph']['src']['edges']:
        if r=='under':above[y].append(x)
        if r=='paired_with':above[x].append(y)
    def stable_neighbor(i,orientation=None):
        choices=[]
        for j in above[i]:
            if j not in pairs or slot(a[j])!=slot(b[pairs[j]]):continue
            x,y=center(a[i]['box'])
            u,v=center(a[j]['box'])
            axis=int(abs(v-y)>abs(u-x))
            if axis==orientation:continue
            if np.array_equal(pixels(src,a[j]),pixels(gen,b[pairs[j]])):
                choices.append(j)
        return choices
    # Key transpositions are detected as two-cycles of the assignment.
    # Check the data on the perpendicular axis. Otherwise a second key on
    # the same row could be mistaken for a value. Empty bindings stay open.
    A,B=[],[]
    regenerated={clean(w['text']) for r in gen for w in r['words']}
    for i,n in a.items():
        if slot(n) not in target:continue
        if i in pairs:
            other=by_loc.get(slot(b[pairs[i]]))
            if not other or other<=i or other not in pairs:continue
            if slot(b[pairs[other]])!=slot(n) or n['page']!=a[other]['page']:continue
            terms=[n['text'],a[other]['text']]
            if terms[0]==terms[1] or any(len(t)>15 or len(t)<2 or any(c.isdigit() for c in t) for t in terms):continue
            x,y=center(n['box'])
            u,v=center(a[other]['box'])
            axis=int(abs(v-y)>abs(u-x))
            if min(abs(u-x),abs(v-y))>.55*max(size(n['box'])):continue
            left,right=stable_neighbor(i,axis),stable_neighbor(other,axis)
            if not left or not right or left[0]==right[0]:continue
            if a[left[0]]['text']==a[right[0]]['text']:continue
            if not (is_key(n) or is_key(a[other]) or
                    all(any(t.isdigit() for t in a[h]['text']) for h in [left[0],right[0]])):continue
            B.append(event('permuted keys with stationary inputs',n,b[pairs[i]],key=n['text'],
                           other=a[other]['text'],inputs=[left[0],right[0]]))
        else:
            p,q=src[n['page']-1],gen[n['page']-1]
            if p['shape']!=q['shape'] or not is_key(n):continue
            if any(n['text'] in name for name in regenerated):continue
            other=b[target[slot(n)]]
            if other['text'] or signature(q['_gray'],n['box']) is not None:continue
            if signature(p['_gray'],n['box']) is None:continue
            witnesses=stable_neighbor(i)
            # A surviving empty slot can still be a KIE field. Confirm its
            # registration through the surrounding cells and the input frame.
            fixed=[v for v in above[i] if slot(a[v]) in target and
                   np.array_equal(pixels(src,a[v]),pixels(gen,b[target[slot(a[v])]]))]
            if not fixed:continue
            if not witnesses:
                aligned=sum(1 for v in pairs if v.split('/')[0]==i.split('/')[0] and
                            slot(a[v])==slot(b[pairs[v]]))
                if aligned<4:continue
            A.append(event('erased key beside surviving input',n,other,key=n['text'],associated=fixed))
    return A,B


def add_instance_evidence(src,gen,m):
    if 'transport' not in m:return m
    A,B=slot_edits(src,gen,m)
    A+=side_groups(m)
    A+=bottom_loss(src,gen)
    m['instance_candidates']={'A':A,'B':B}
    parts=[]
    for label,evidence in zip('AB',(A,B)):
        old=m[label]
        if not evidence or old['events']:
            parts.append(old)
            continue
        parts.append(part(evidence,list(old['review']),old['observed']))
    m.update(metric(*parts))
    return m
