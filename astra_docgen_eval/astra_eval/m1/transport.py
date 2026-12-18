"""M1 only. Align printed cell contents and transport their incidence relations.

No evaluation IDs, reference markup, or environment-specific models are used.
All coordinates are page pixels. Decisions need positive witnesses.
"""
from collections import Counter, defaultdict
import cv2 as cv
import numpy as np
from scipy.optimize import linear_sum_assignment
from astra_eval.core.scoring import event, part, metric
from astra_eval.core.vision import center, crop, inside, size, clean


def signature(gray, box):
    """Foreground shape, invariant to background polarity, padding and type size."""
    patch = crop(gray, box)
    if min(patch.shape) <= 5:
        return None
    patch = patch[2:-2, 2:-2].astype(np.float32)
    d = np.abs(patch - np.median(patch))
    threshold = max(36, .32 * d.max())
    mask = d > threshold
    if mask.sum() < 13:
        return None
    x,y,w,h = cv.boundingRect(mask.astype('uint8'))
    if h < 4 or w < 3:
        return None
    shape = cv.resize(np.where(mask,d,0.)[y:y+h,x:x+w], (48,16), interpolation=cv.INTER_AREA)
    shape = cv.GaussianBlur(shape,(3,3),.65).ravel()
    shape -= shape.mean()
    return shape / max(float(np.linalg.norm(shape)),1), w/h


def adjacency(boxes, shape):
    """Nearest unobstructed neighbor in each direction; no exact row coordinates."""
    if not boxes:
        return []
    b = np.array(boxes,dtype=float)
    centers = (b[:,:2]+b[:,2:])*.5
    links = []
    for i,c in enumerate(b):
        item = {}
        for axis in (0,1):
            other = 1-axis
            crosses = (b[:,other] <= centers[i,other]) & (centers[i,other] <= b[:,other+2])
            for step in (-1,1):
                gaps = b[:,axis]-c[axis+2] if step>0 else c[axis]-b[:,axis+2]
                possible = np.where(crosses & (gaps>=-1) & (gaps<=max(9,shape[1]*.009)))[0]
                if len(possible):
                    key = ('right' if step>0 else 'left') if axis==0 else ('below' if step>0 else 'above')
                    item[key] = int(possible[np.argmin(gaps[possible])])
        links.append(item)
    return links


class Index:
    def __init__(self, pages, graph):
        self.nodes = {z['id']:z for z in graph['nodes']}
        self.pages = pages
        self.vector, self.aspect = {}, {}
        self.cells, self.links, self.region = {}, {}, {}
        self.groups = defaultdict(list)
        self.incoming = defaultdict(list)
        for page in pages:
            for r in page['blocks']:
                prefix = r['id']+'/c'
                links = adjacency(r['cells'],page['shape'])
                for n,box in enumerate(r['cells']):
                    k = prefix+str(n)
                    self.cells[k] = self.nodes[k]
                    self.region[k] = r['id']
                    self.groups[r['id']].append(k)
                    self.links[k] = {d:prefix+str(v) for d,v in links[n].items()}
                    feature = signature(page['_gray'],box)
                    if feature is not None:
                        self.vector[k], self.aspect[k] = feature
        # Build one-to-many ownership edges, including empty slots.
        for k,links in self.links.items():
            for direction in ('above','left'):
                parent = links.get(direction)
                if parent in self.vector:
                    self.incoming[parent,direction].append(k)

    def t(self,k):
        return self.cells[k]['text'] if k else ''

    def scope(self,k,direction):
        parent = self.links[k].get(direction)
        return parent if len(self.incoming.get((parent,direction),())) >= 2 else None


def transport(a,b):
    """Maximum-weight partial matching, followed by neighborhood agreement."""
    left,right = list(a.vector),list(b.vector)
    if not left or not right:
        return {},{},{}
    X,Y = (np.stack(list(index.vector.values())) for index in (a,b))
    # OpenCV keeps the visual comparison on the same single-threaded backend.
    visual = cv.gemm(X,Y,1,None,0,flags=cv.GEMM_2_T)
    ar = np.array(list(a.aspect.values()))[:,None]/np.array(list(b.aspect.values()))[None,:]
    visual *= np.minimum(ar,1/ar)**.18
    tx,ty = (np.array([index.t(i) for i in ids]) for index,ids in ((a,left),(b,right)))
    equal = (tx[:,None]==ty[None,:]) & (np.char.str_len(tx)[:,None]>=2)
    base = np.maximum(visual, equal*.88)
    ia,ib = {k:i for i,k in enumerate(left)},{k:i for i,k in enumerate(right)}
    # Geometry breaks ties only. A unique exact glyph survives a block move.
    def coords(idx,keys):
        return np.array([(*center(idx.cells[k]['box']),idx.cells[k]['page']*1500) for k in keys])
    ca,cb = coords(a,left),coords(b,right)
    dist = np.abs(ca[:,None,:]-cb[None,:,:]).sum(axis=2)
    score = base + .025*np.exp(-dist/130)
    # Identical raster regions are invariant to a whole block move.
    hashes = defaultdict(list)
    for page in b.pages:
        for r in page['blocks']:
            if r['cells']:hashes[r['digest']].append(r['id'])
    for page in a.pages:
        for r in page['blocks']:
            ids = hashes[r['digest']]
            if len(ids)!=1:continue
            for k in a.groups[r['id']]:
                j=ids[0]+k[k.index('/'):]
                if k in ia and j in ib:score[ia[k],ib[j]]+=.5
    cutoff = .74
    def solve(s):
        rr,cc = linear_sum_assignment(np.maximum(s-cutoff,0),maximize=True)
        return {left[i]:right[j] for i,j in zip(rr,cc) if s[i,j]>cutoff}
    provisional = solve(score)
    credit = np.zeros_like(score)
    for x,y in provisional.items():
        for d,k in a.links[x].items():
            l = b.links[y].get(d)
            if k in ia and l in ib:
                credit[ia[k],ib[l]] += .075
    result = solve(score+np.minimum(credit,.15))
    strength = {k:round(float(base[ia[k],ib[v]]),3) for k,v in result.items()}
    # Negative evidence is computed on the residual assignment. A key cannot
    # reuse a second record's already accounted-for date or duplicate label.
    free=[ib[j] for j in right if j not in result.values()]
    possible={k:round(float(base[i,free].max()),3) if free else 0 for i,k in enumerate(left)}
    return result,strength,possible


def compare(src,gen,m):
    if any(p['error'] or not p['words'] for p in src+gen):
        return m
    if [(p['digest'],p['shape']) for p in src]==[(p['digest'],p['shape']) for p in gen]:
        return m
    a,b = Index(src,m['graph']['src']),Index(gen,m['graph']['gen'])
    links,confidence,possible = transport(a,b)
    rev = {v:k for k,v in links.items()}
    mapping = {}
    for rid,group in a.groups.items():
        votes = Counter(b.region[links[k]] for k in group if k in links)
        if votes and votes.most_common(1)[0][1]>=2:
            mapping[rid] = votes.most_common(1)[0][0]
    audit = []
    signals = [[],[]]
    def offer(axis,reason,k,j,**extra):
        signals[axis].append(event(reason,a.cells[k],b.cells[j] if j else None,
                                 key=a.t(k) or 'unreadable',**extra))

    unmatched=set(a.vector)-set(links)
    additions=set(b.vector)-set(rev)
    coverage = len(links)/max(len(a.vector),len(b.vector),1)
    def equivalent(index,x,y):
        if x not in index.vector or y not in index.vector:return False
        return (index.t(x)==index.t(y) and len(index.t(x))>=2) or float(index.vector[x]@index.vector[y])>.87
    def ancestor(k,d,target):
        while k:
            if k==target or equivalent(b,k,target):return True
            if k in b.vector and k in rev:return False
            k=b.links[k].get(d)
        return False
    # Surviving child anchors tell whether a common parent came along.
    for (parent,d),children in a.incoming.items():
        if len(children)<2 or len(a.t(parent))>20 or any(z.isdigit() for z in a.t(parent)):continue
        if coverage<.65:continue
        # A section-wide banner by itself is too ambiguous.
        span=size(a.cells[parent]['box'])[0]
        # A merged header immediately next to a two-level header also
        # touches several neighbors on the right. That contact cannot prove
        # row ownership. A lateral owner must be upstream of its children.
        if d=='left' and a.links[parent].get('left') in a.vector:continue
        if d=='above' and span>.88*size(a.nodes[a.region[parent]]['box'])[0]:continue
        matched = [x for x in children if x in links]
        if not matched:continue
        received = [b.links[links[x]].get(d) for x in matched]
        if parent in links:
            target = links[parent]
            supported = [x for x,p in zip(matched,received) if p==target]
            changed = [x for x,p in zip(matched,received) if p!=target]
            if supported and changed and b.region[target]==mapping.get(a.region[parent]):
                for x in changed:
                    # A change of reading direction alone is benign.
                    if target in b.links[links[x]].values():continue
                    receiver=b.links[links[x]].get(d)
                    if ancestor(receiver,d,target):continue
                    if receiver and receiver not in b.vector:continue
                    if any(equivalent(b,j,target) for j in additions):continue
                    if b.region[links[x]]!=b.region[target]:continue
                    # Layout changes with no observable alteration of parent
                    # extent provide weak evidence of reassignment.
                    axis=0 if d=='above' else 1
                    if size(b.cells[target]['box'])[axis]>.94*size(a.cells[parent]['box'])[axis]:continue
                    if confidence[x]<.8 or confidence[parent]<.8:continue
                    if len(children)>2 and len(supported)<2:continue
                    offer(1,'shared parent no longer covers a matched key',x,links[x],
                          parent=parent,target_parent=target,retained_siblings=supported)
        elif len(matched)>=2 and possible.get(parent,1)<.65:
            rid = mapping.get(a.region[parent])
            if any(b.region[links[x]]!=rid for x in matched):continue
            if any(p in b.vector and p not in rev for p in received):continue
            if not any(a.t(k) for k in matched):continue
            if not all(confidence[k]>.78 for k in matched):continue
            # Distinguish a removed group title from ordinary repeated values.
            if len(a.t(parent))>=2 and any(a.t(parent) in b.t(k) for k in b.vector):continue
            offer(1,'shared parent absent above surviving children',parent,links[matched[0]],
                  children=matched,direction=d)
    # Recover a moved pair from a single reliable endpoint using the
    # new parent's child set. Avoid adding a field for every record value.
    if coverage>.68:
        for (parent,d),children in b.incoming.items():
            if d!='above' or parent not in additions or len(children)!=2:continue
            x,y=sorted(children,key=lambda t:b.cells[t]['box'][0])
            if b.links[x].get('right')!=y or y not in b.vector:continue
            if any(v.isdigit() for v in b.t(parent)):continue
            if b.links[x].get('left') or b.links[y].get('right'):continue
            first,second=rev.get(x),rev.get(y)
            if not first and second:
                first=a.links[second].get('left')
                if first not in unmatched:continue
            if not first or confidence.get(first,confidence.get(second,0))<.80:continue
            if second and a.links[first].get('right')!=second:continue
            if not second and (len(a.t(first))<3 or b.t(x)!=a.t(first)):continue
            old=a.scope(first,'above')
            if old in links and links[old]==parent:continue
            if old and equivalent(a,old,first):continue
            if not second and len(a.groups[a.region[first]])>3:continue
            if old and old in unmatched:continue
            if not second and b.region[x]==mapping.get(a.region[first]) and not a.t(first):continue
            if b.region[x]==mapping.get(a.region[first]) and a.cells[first]['box']==b.cells[x]['box']:continue
            offer(1,'pair gained a distinct shared heading',first,x,parent=parent,paired=y)
    # Consolidate edges that were erased together. Never infer deletion solely
    # from a low image similarity. Compare against registered empty input slots.
    for rid,group in a.groups.items():
        target = mapping.get(rid)
        if not target:continue
        dest = b.groups[target]
        lookup = {tuple(b.cells[k]['box']):k for k in dest}
        aligned = {k:lookup[tuple(a.cells[k]['box'])] for k in group if tuple(a.cells[k]['box']) in lookup}
        preserved = [k for k,t in aligned.items() if links.get(k)==t]
        vacancy = {k:t for k,t in aligned.items() if k in a.vector and t not in b.vector}
        # Only consider pure disappearance when the rest of the region is
        # registered; displaced records elsewhere must not count as erasures.
        if len(preserved)<2 or len(vacancy)>.4*len(group):continue
        if len(preserved)+len(vacancy)<.9*sum(k in a.vector for k in group):continue
        handled=set()
        for x,t in vacancy.items():
            if x in handled:continue
            for d in ['right','below']:
                y = a.links[x].get(d)
                if y not in vacancy or y in handled:continue
                # Check possible movement before loss. Look for co-migration
                # of endpoints; an equal value alone cannot identify a field.
                u,v = links.get(x),links.get(y)
                opposite = 'above' if d=='right' else 'left'
                if u and v and b.links[u].get(d)==v:
                    owner = b.scope(u,opposite)
                    if owner and owner not in rev and confidence[y]>=.78:
                        offer(1,'pair reattached to a new parent',x,u,parent=owner,value_anchor=v)
                    handled.update([x,y])
                    break
                if u or v or any(ch.isdigit() for ch in a.t(x)):continue
                # Exclude value-only records by requiring a column origin or
                # an alternating key/value contour with surviving neighbors.
                above = a.links[x].get('above')
                if d=='below':
                    if above in a.vector and not a.scope(x,'above'):continue
                else:
                    if len(group)>2 and a.links[x].get('left') in vacancy:continue
                    if above in a.vector and a.links[y].get('above') in a.vector:
                        if a.t(above) and any(ch.isdigit() for ch in a.t(above)):continue
                if d=='right':
                    level=center(a.cells[x]['box'])[1]
                    same_record=[z for z in vacancy if a.cells[z]['box'][1]<level<a.cells[z]['box'][3]]
                    if len(same_record)>2:
                        audit.append(dict(action='ambiguous record removal',members=same_record))
                        continue
                if possible.get(x,1)<.71 and possible.get(y,1)<.73:
                    offer(0,'registered empty pair',x,t,associated=y,direction=d,landmarks=len(preserved))
                    handled.update([x,y])
                    break
    # Transport complete column chains, instead of counting individual values.
    # Demand aligned surviving peers, width contraction, and unmatched support
    # all along the chain. A shorter column with its key intact is not a loss.
    for x in sorted(unmatched):
        if coverage<.6 or any(ch.isdigit() for ch in a.t(x)):continue
        rid=a.region[x]
        if rid not in mapping:continue
        target=mapping[rid]
        old,new=a.groups[rid],b.groups[target]
        if len(new)>=len(old) or len(new)<6:continue
        prev=a.links[x].get('above')
        # Require a column origin. Missing instances beneath a surviving
        # one-to-one header do not imply loss of that header.
        if prev in a.vector and not a.scope(x,'above'):continue
        chain=[x]
        while True:
            child=a.links[chain[-1]].get('below')
            if child not in unmatched or a.links[child].get('above')!=chain[-1]:break
            if a.scope(child,'above'):break
            chain.append(child)
        if len(chain)<3 or any(possible[k]>.8 for k in chain):continue
        if any(a.t(x) and a.t(x) in b.t(t) for t in new if len(a.t(x))>=2):continue
        level=center(a.cells[chain[1]]['box'])[1]
        peers=[k for k in old if a.cells[k]['box'][1]<=level<a.cells[k]['box'][3]]
        survivors=[links[k] for k in peers if k in links and b.region[links[k]]==target]
        if not survivors:continue
        ys=[center(b.cells[k]['box'])[1] for k in survivors]
        cut=float(np.median(ys))
        new_width=sum(b.cells[k]['box'][1]<=cut<b.cells[k]['box'][3] for k in new)
        if new_width>=len(peers) or new_width<2:continue
        if not any(t in links for t in a.links[x].values()) and not a.scope(x,'above'):continue
        offer(0,'missing column path',x,survivors[0],path=chain,peer_widths=[len(peers),new_width])
    # More than one source observation may land inside one new cell. Look
    # for such explanations before declaring an endpoint absent.
    contractions=compound_alignments(a,b,links,rev,mapping)
    for item in contractions:
        if len(item['members'])>=3:
            member=item['members'][0]
            offer(1,'record anchors coalesced',member[0],member[2],witnesses=item['members'])
    m['transport']={'pairs':[[k,v,confidence[k]] for k,v in links.items()],
                    'regions':mapping,'evidence':signals,'decisions':audit,
                    'support':[len(links),len(a.vector),len(b.vector)]}
    # A witness is positive evidence, not a score multiplier. Never charge a
    # second time for the same incident already covered by the previous pass.
    revised=[]
    for axis,slot in enumerate('AB'):
        old=m[slot]
        detected=list(old['events'])
        review=list(old['review'])
        candidates=signals[axis]
        if old['events']:
            if candidates:audit.append(dict(axis=slot,action='existing evidence',count=len(candidates)))
        else:
            for ev in candidates:
                if axis==0 and any(t.get('key')==ev['key'] and t.get('src') and
                        t['src']['page']==ev['src']['page'] for t in m['B']['events']):continue
                if ev['reason']=='registered empty pair' and coverage<.68:
                    review.append(ev)
                    continue
                if any(t['src']==ev['src'] for t in detected):continue
                detected.append(ev)
                audit.append(dict(axis=slot,action='confirmed',reason=ev['reason']))
        if detected:
            review=[t for t in review if t['reason']!='no reliable relation evidence']
        if coverage<.45 and max(len(a.vector),len(b.vector))>=8:
            review.append(event('weak cell correspondence',matched=len(links),source=len(a.vector),generated=len(b.vector)))
        revised.append(part(detected,review,old['observed']))
    m.update(metric(*revised))
    return m


def compound_alignments(a,b,links,rev,mapping):
    """Recover row membership by finding multiple source glyphs in one target.

    Require more than one column of support. Written values are evidence for
    attachment only; replacement values cannot count as lost fields.
    """
    witnesses=defaultdict(list)
    # Spatial registration narrows the search but never establishes identity.
    for region,target in mapping.items():
        anchors = [x for x in a.groups[region] if x in links and b.region[links[x]]==target]
        if len(anchors)<3:continue
        possible = [n for n in a.groups[region] if n in a.vector and n not in links]
        index={tuple(b.cells[k]['box']):k for k in b.groups[target] if k in b.vector and k not in rev}
        if len(index)<2:continue
        for x in possible:
            y=a.links[x].get('below')
            if y not in possible:continue
            g=index.get(tuple(a.cells[x]['box']))
            if not g:continue
            if a.t(x) and a.t(x)==a.t(y):continue
            image=crop(b.pages[b.cells[g]['page']-1]['_gray'],b.cells[g]['box'])
            mask=np.abs(image.astype('int16')-int(np.median(image)))>38
            mask[:2,:]=mask[-2:,:]=False
            mask[:,:2]=mask[:,-2:]=False
            height,width=image.shape
            for dim,n in enumerate((height,width)):
                if n<18:continue
                occupied=mask.any(axis=1-dim)
                borders=np.where(np.diff(np.r_[False,~occupied,False].astype('int8')))[0].reshape(-1,2)
                cuts=[(u+v)//2 for u,v in borders if .25*n<(u+v)/2<.75*n and v-u>=3]
                if not cuts:continue
                cut=int(min(cuts,key=lambda t:abs(t-.5*n)))
                boxes=([0,0,width,cut+2],[0,cut-2,width,height]) if dim==0 else ([0,0,cut+2,height],[cut-2,0,width,height])
                pair=[signature(image,r) for r in boxes]
                if any(z is None for z in pair):continue
                scores=[float(a.vector[k]@z[0]) for k,z in zip((x,y),pair)]
                if min(scores)<.62:continue
                k=(region,a.cells[x]['box'][1],a.cells[y]['box'][1],dim)
                witnesses[k].append([x,y,g,round(min(scores),3)])
                break
    return [dict(members=members) for members in witnesses.values() if len(members)>=2]
