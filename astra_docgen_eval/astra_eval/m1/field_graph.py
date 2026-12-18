"""Typed, page-local graph reconstructed from observations, without mutating them."""
from collections import defaultdict, Counter
import re
import numpy as np
import cv2 as cv
from astra_eval.core.vision import crop, size, center, clean, inside
from astra_eval.core.matching import similarity, assign
from astra_eval.core.scoring import event, part, metric
from astra_eval.core.labels import canonical, FIELD, ROLE
from astra_eval.core.pixels import ink_mask

KEY=re.compile(r'(명|업무|자격|종목|일|지|율|일자|금액|기간|사유|구분|여부|정보|연도|성별|관계|직위|소속|국적|주소|번호|이름)$')

def runs(bits):
    return np.where(np.diff(np.r_[0,bits,0]))[0].reshape(-1,2)

def has_two(bits):
    # Two separated groups of print, each occupying a substantial width.
    groups=runs(bits.any(axis=0))
    if len(groups)<2:return False
    w=bits.shape[1]
    return any(b-a>.16*w and a-groups[0,0]>.1*w and groups[-1,1]-b>.1*w
               for a,b in zip(groups[:-1,1],groups[1:,0]))

def iskey(t):
    return bool(1<len(t)<17 and not re.search('[0-9]',t) and (FIELD.search(t) or KEY.search(t)))

class Graph:
    def __init__(self,pages):
        self.pages=pages
        self.nodes={}
        self.edges=[]
        self.regions=[]
        self.targets=defaultdict(dict)
        for p in pages:
            for r in p['blocks']:
                if r['cells']:self.region(r)
            self.options(p)

    def add(self,id,kind,p,b,text='',**attrs):
        node=dict(id=id,kind=kind,page=p,box=b,text=text,**attrs)
        self.nodes[id]=node
        return node

    def link(self,a,rel,b):
        self.edges.append([a['id'],rel,b['id']])
        self.targets[a['id']][rel]=b

    def dump(self):
        return dict(nodes=list(self.nodes.values()),edges=self.edges)

    def region(self,r):
        k=r['id']
        page=r['page']
        root=self.add(k,'region',page,r['box'])
        groups=defaultdict(list)
        for a in r['labels']:groups[a['cell']].append(a['text'])
        cells=[]
        rows=defaultdict(list)
        for i,b in enumerate(r['cells']):
            x,y,u,v=b
            text=canonical(''.join(groups[i]))
            node=self.add(f'{k}/c{i}','cell',page,b,text)
            self.link(node,'in_region',root)
            cells.append(node)
            rows[y].append(node)
        data=dict(root=root,r=r,cells=cells,rows=rows)
        self.regions.append(data)
        gap=max(9,r['shape'][1]*.008)
        width=size(root['box'])[0]
        for c in cells:
            x,y,u,v=c['box']
            below=[d for d in cells if 0<d['box'][1]-v<=gap and x-4<=d['box'][0] and d['box'][2]<=u+4]
            right=[d for d in cells if 0<d['box'][0]-u<=gap and y-3<=d['box'][1] and d['box'][3]<=v+3]
            if len(below)>1 and u-x<width*.85:
                for d in below:self.link(d,'qualified_by',c)
            if x-root['box'][0]<6 and u-x<width*.28 and len(right)>1:
                for d in right:self.link(d,'owned_by',c)
            if len(right)==1 and abs(right[0]['box'][1]-y)<5 and abs(right[0]['box'][3]-v)<5:
                self.link(c,'paired_with',right[0])
            if len(below)==1 and abs(below[0]['box'][0]-x)<5 and abs(below[0]['box'][2]-u)<5:
                self.link(below[0],'under',c)
        for y,row in rows.items():
            row.sort(key=lambda c:c['box'][0])
            if len(row)<2:continue
            line=self.add(f'{k}/r{y}','row',page,[row[0]['box'][0],y,row[-1]['box'][2],max(c['box'][3] for c in row)])
            for c in row:self.link(c,'in_row',line)
            # Carry the original key across records, even for string values.
            for c in row:
                prev=self.target(c,'under')
                if prev and self.target(prev,'column_key'):
                    self.link(c,'column_key',self.target(prev,'column_key'))
                elif prev and prev['text'] and not any(t.isdigit() for t in prev['text']):
                    self.link(c,'column_key',prev)
            if len(row)==2 and size(row[0]['box'])[0]<.49*width:
                above=next((d for d in cells if 0<y-d['box'][3]<gap and size(d['box'])[0]>.88*width),None)
                if above:
                    self.link(row[0],'section',above)

    def options(self,p):
        # OCR often drops short option words. Only examine explicit choice cues.
        gray=p['_gray']
        for w in p['words']:
            if not clean(w['text']).endswith('여부'):continue
            x,y,u,v=w['box']
            h=v-y
            if h<6:continue
            if any(r['cells'] and inside(center(w['box']),r['box']) for r in p['blocks']):continue
            a,b=max(0,v),min(gray.shape[0],int(v+1.85*h))
            bar=gray[a:b,:]
            if not bar.size:continue
            mask=(bar<140).astype('uint8')
            blobs=cv.dilate(mask,np.ones((1,max(3,h//2)),np.uint8))
            boxes=sorted(cv.boundingRect(c) for c in cv.findContours(blobs,cv.RETR_EXTERNAL,cv.CHAIN_APPROX_SIMPLE)[0])
            boxes=[(l,t,m,n) for l,t,m,n in boxes if .95*h<m<4*h and n>.52*h]
            if not 1<=len(boxes)<=6:continue
            if not boxes:continue
            q=self.add(f"{p['page']}/q{y}",'choice',p['page'],w['box'],w['text'])
            for l,t,m,n in boxes:
                z=self.add(q['id']+f'/{l}','option',q['page'],[l,a+t,l+m,a+t+n])
                self.link(z,'option_of',q)

    def target(self,node,rel):
        return self.targets.get(node['id'],{}).get(rel)

    def pixels(self,node):
        a=crop(self.pages[node['page']-1]['_gray'],node['box'])
        return a[2:-2,2:-2] if min(a.shape)>6 else a

    def printed(self,node):
        return bool(ink_mask(self.pixels(node)).sum()>12)

    def near(self,key):
        return [n for n in self.nodes.values() if n['kind']=='cell' and n['text'] and
                (n['text']==key or len(key)>=5 and similarity(key,n['text'])>=.82)]

def same_box(a,b):
    return max(abs(x-y) for x,y in zip(a['box'],b['box']))<4

def mapping(a,b):
    # Only used by M1. Prioritize exact region copies even after relocation.
    def score(x,y):
        u,v=x['r'],y['r']
        if u['digest']==v['digest']:return 2
        l,r=u['_tokens'],v['_tokens']
        lex=2*len(l&r)/max(1,len(l)+len(r))
        geom=len(set(map(tuple,u['cells']))&set(map(tuple,v['cells'])))/max(1,min(len(u['cells']),len(v['cells'])))
        return .55*lex+.35*geom+.1*(u['id']==v['id'])
    return assign(a.regions,b.regions,score,.34)

def owner_signature(g,c):
    owner=g.target(c,'owned_by')
    if owner:return owner
    return g.target(c,'section')

def compare_rows(a,b,g,h):
    """Two original rows share cells in the target, with a surviving shifted row."""
    rows=list(a['rows'].values())
    for i,row in enumerate(rows[:-2]):
        new=b['rows'].get(row[0]['box'][1],[])
        if len(row)<4 or len(new)!=len(row) or not all(same_box(c,d) for c,d in zip(row,new)):continue
        merged=[]
        for x,y in zip(row,new):
            if not g.printed(x):continue
            if not has_two(ink_mask(g.pixels(x))) and has_two(ink_mask(h.pixels(y))):merged.append(x['id'])
        if len(merged)<max(3,len(row)*.5):continue
        later={c['text'] for c in rows[i+2] if len(c['text'])>=2}
        nextrow=b['rows'].get(rows[i+1][0]['box'][1],[])
        overlap=later&{c['text'] for c in nextrow}
        if len(overlap)>=2:
            return event('record bindings collapsed',g.target(row[0],'in_row'),h.target(new[0],'in_row'),
                         columns=merged,shifted_anchors=len(overlap))

def trace_options(g,h):
    events=[]
    for q in g.nodes.values():
        if q['kind']!='choice' or q['id'] not in h.nodes:continue
        ops=[n for n in g.nodes.values() if g.target(n,'option_of') is q]
        keep=[n for n in ops if h.printed(n) and np.array_equal(g.pixels(n),h.pixels(n))]
        gone=[n for n in ops if not h.printed(n)]
        if len(ops)>=2 and keep and gone and len(keep)+len(gone)==len(ops):
            events.extend(event('choice option erased',z,h.nodes[q['id']],key=q['text'],reading='unreadable') for z in gone)
    return events

def compare_tables(g,h):
    A,B,reviews=[],[],[]
    pairs,lost,extra=mapping(g,h)
    for a,b,confidence in pairs:
        if a['r']['digest']==b['r']['digest']:continue
        collapse=compare_rows(a,b,g,h)
        if collapse:B.append(collapse)
        for cell in a['cells']:
            t=cell['text']
            same=next((d for d in b['cells'] if same_box(cell,d)),None)
            pair=g.target(cell,'paired_with')
            if same and pair and g.printed(cell) and not h.printed(same):
                value=h.target(same,'paired_with')
                if value and same_box(pair,value) and g.printed(pair) and not h.printed(value):
                    # Relocation requires a recovered key or a unique value and new role.
                    moved=[d for d in h.near(t) if h.target(d,'paired_with') and owner_signature(h,d)]
                    if not t and len(pair['text'])>=2:
                        moved=[d for d in h.nodes.values() if d['kind']=='cell' and owner_signature(h,d)
                               and h.target(d,'paired_with') and h.target(d,'paired_with')['text']==pair['text']
                               and h.printed(d) and h.printed(owner_signature(h,d))]
                    if len(moved)==1:
                        d=moved[0]
                        role=owner_signature(h,d)
                        if t or not g.near(pair['text'])[1:]:
                            B.append(event('key moved under new section',cell,d,key=t or 'unreadable',
                                           after=role['text'] or 'unreadable',section=role['id']))
                    elif iskey(t) and not h.near(t):
                        A.append(event('key and input cleared',cell,same,key=t))
            if not t:continue
            candidates=[d for d in b['cells'] if d['text']==t]
            if len(candidates)==1 and len([d for d in a['cells'] if d['text']==t])==1:
                d=candidates[0]
                # A left-side spanning owner no longer covers this key.
                old=g.target(cell,'owned_by')
                new=h.target(d,'owned_by')
                if old and not new and iskey(t) and old['text'] and any(z['text']==old['text'] for z in b['cells']):
                    if any(z['text']==old['text'] and z['box'][1]<=center(d['box'])[1]<=z['box'][3]
                           for z in b['cells']):continue
                    peers=[z for z in b['cells'] if 0<d['box'][0]-z['box'][2]<12 and abs(d['box'][1]-z['box'][1])<4]
                    if peers and h.printed(peers[0]):
                        B.append(event('owner span changed',cell,d,key=t,before=old['text'],after=peers[0]['text'] or 'unreadable'))
            # A column is cleared while its label is reused in prose above the table.
            if same and iskey(t) and not h.printed(same) and not h.near(t):
                column=[n for n in a['cells'] if g.target(n,'column_key') is cell]
                if len(column)>=2:
                    page=h.pages[same['page']-1]
                    words=[w for w in page['words'] if t in clean(w['text']) and
                           0<b['root']['box'][1]-w['box'][1]<page['shape'][0]*.05]
                    if words:
                        anchor=h.add(same['id']+'/scalar','scalar',same['page'],words[0]['box'],t)
                        B.append(event('repeated column became scalar',cell,anchor,key=t))
        # Compare child sets for matched spanning headers. Overlap in two
        # existing columns protects against treating pure row-count edits as changes.
        for p in a['cells']:
            kids=[d for d in a['cells'] if g.target(d,'qualified_by') is p]
            if len(kids)<2 or not p['text']:continue
            for q in b['cells']:
                if similarity(p['text'],q['text'])<.7 or min(abs(p['box'][k]-q['box'][k]) for k in (0,2))>5:continue
                children=[d for d in b['cells'] if h.target(d,'qualified_by') is q]
                if len(children)<=len(kids) or not all(any(abs(c['box'][0]-d['box'][0])<5 for c in children) for d in kids):continue
                for c in children:
                    before=next((d for d in a['cells'] if abs(c['box'][0]-d['box'][0])<5 and
                                 abs(c['box'][2]-d['box'][2])<5 and abs(d['box'][1]-p['box'][1])<5),None)
                    if before and g.printed(before) and h.printed(c):
                        B.append(event('qualifier gained existing column',before,c,key=before['text'],header=p['text']))
        compare_columns(a,b,g,h,A,reviews)
        losses,shifts=header_paths(a,b,g,h)
        for loss in aligned_losses(a,b,g,h)+losses:
            if not any(e['src']['id']==loss['src']['id'] for e in A+B):A.append(loss)
        B+=shifts
    for a in lost:
        if len(a['cells'])!=2 or len(a['rows'])!=1:continue
        key=a['cells'][0]
        if iskey(key['text']) and not h.near(key['text']) and not any(key['text'] in clean(w['text']) for p in h.pages for w in p['words']):
            if len(pairs)>=2 and not extra:
                A.append(event('isolated field row removed',key,key=key['text']))
    return A,B,reviews

def compare_columns(a,b,g,h,A,reviews):
    for y,row in a['rows'].items():
        other=b['rows'].get(y,[])
        if len(row)<4 or not other:continue
        if len(row)==len(other)+1 and len(a['rows'])==len(b['rows']) and all(
            c['text']==d['text'] for c,d in zip(row,other)) and sum(bool(c['text']) for c in row)>=3:
            last=row[-1]
            data=[c for c in a['cells'] if g.target(c,'under') is last]
            if not g.target(last,'under') and data and g.printed(last) and any(g.printed(d) for d in data) and all(
                len(a['rows'][k])==len(b['rows'].get(k,[]))+1 for k in a['rows']):
                A.append(event('populated terminal column lost',last,b['root'],key=last['text'] or 'unreadable'))
        for i,c in enumerate(row[1:-1],1):
            if not iskey(c['text']) or h.near(c['text']):continue
            left,right=row[i-1]['text'],row[i+1]['text']
            if len(left)<2 or len(right)<2:continue
            for m,n in zip(other,other[1:]):
                if left==m['text'] and similarity(right,n['text'])>=.75 and g.printed(c):
                    data=[d for d in a['cells'] if g.target(d,'under') is c]
                    if data and g.printed(data[0]):
                        A.append(event('column lost between surviving keys',c,b['root'],key=c['text'],neighbors=[left,right]))
                        break

def list_changes(g,h):
    """Look for a former row group rendered as a flat stream of repeated keys."""
    changes=[]
    for a in g.regions:
        page=a['root']['page']
        if page>len(h.pages):continue
        p=h.pages[page-1]
        if p['shape']!=a['r']['shape'] or len(a['cells'])<12:continue
        reg=a['root']['box']
        # Examine a band whose original boundaries disappear. Preserve intact surroundings.
        existing=[c for b in h.regions if b['root']['page']==page for c in b['cells']]
        removed=[c for c in a['cells'] if not any(inside(center(c['box']),d['box']) and
                   size(d['box'])[1]<2*size(c['box'])[1] for d in existing)]
        if len(removed)<8:continue
        top=min(c['box'][1] for c in removed)
        bottom=max(c['box'][3] for c in removed)
        words=[w for w in p['words'] if top-5<w['box'][1]<bottom and reg[0]<=w['box'][0]<reg[2]]
        if len(words)<10:continue
        if sum(any(inside(center(w['box']),d['box']) and size(d['box'])[1]<.30*(bottom-top)
                   for d in existing) for w in words)>.50*len(words):continue
        starts=defaultdict(list)
        for w in sorted(words,key=lambda w:w['box'][0]):
            x=w['box'][0]
            col=next((k for k in starts if abs(x-k)<6),x)
            starts[col].append(w)
        anchors=[k for k,v in starts.items() if len(v)>=3 and sum(not any(j.isdigit() for j in w['text']) for w in v)>=3]
        if len(anchors)<2:continue
        step=size(reg)[0]
        first=[]
        for k in anchors:
            if not first or k-first[-1]>.17*step:first.append(k)
        if len(first)<2:continue
        prefixes=Counter(clean(w['text']) for k in first for w in starts[k] if clean(w['text']) and not any(j.isdigit() for j in w['text']))
        repeated=[s for s,n in prefixes.items() if n>=2]
        if not repeated:continue
        # The list carries a record prefix, a shared qualifier, or a bare key.
        titles=[c for c in removed if sum(g.target(d,'qualified_by') is c for d in a['cells'])>=2]
        row_keys=[row[0]['text'] for row in a['rows'].values() if len(row)>=3 and row[0] in removed and row[0]['text']]
        common=set(row_keys)&set(repeated)
        # Adjacent qualifier tokens form compound key paths.
        secondary=[k for k in anchors if any(0<k-f<.13*step for f in first)]
        if not (common or len(repeated)>=2 or secondary):continue
        if not titles and (len(repeated)<3 or sum(':' in w['text'] for w in words)<2):continue
        kind=None
        if common and secondary and len(repeated)>=1:
            visible=''.join(clean(w['text']) for w in words)
            if not any(c['text'] and c['text'] not in visible and len(c['text'])<=10 for c in titles):continue
            kind='record prefix without qualifier'
        elif len(repeated)>=2 or secondary:
            if not secondary and not any(':' in w['text'] for w in words):continue
            kind='repeated keys without record anchor'
        if kind:
            node=h.add(a['root']['id']+'/stream','key_stream',page,[reg[0],top,reg[2],bottom])
            for k in first:
                for w in starts[k]:
                    if clean(w['text']) in repeated:
                        item=h.add(node['id']+'/'+str(len(h.nodes)),'prefix',page,w['box'],clean(w['text']))
                        h.link(item,'prefix_of',node)
            changes.append(event(kind,a['root'],node,prefixes=repeated[:10],header_ids=[t['id'] for t in titles]))
    return changes


def refine(src,gen,base):
    g,h=Graph(src),Graph(gen)
    A,B,_=compare_tables(g,h)
    A+=trace_options(g,h)+prose_losses(g,h)
    B+=list_changes(g,h)
    ra=list(base['A']['review'])
    rb=list(base['B']['review'])
    # Require positive structural evidence for graph losses. Do not turn
    # ambiguous legacy scope guesses into confirmed changes.
    recovered=[]
    for e in base['A']['events']:
        # A header may be spelled out on every card. Require multiple key
        # occurrences, not a single matching occurrence in explanatory prose.
        if e.get('key') and len(e['key'])>=2:
            hits=[(p,w) for p in gen for w in p['words'] if clean(w['text'])==e['key']
                  and any(r['cells'] and inside(center(w['box']),r['box']) for r in p['blocks'])]
            source_count=sum(clean(w['text'])==e['key'] for p in src for w in p['words'])
            if len(hits)>=max(2,source_count+1):
                p,w=hits[0]
                node=h.add('recovered/'+str(len(recovered)),'repeated_label',p['page'],w['box'],e['key'])
                recovered.append(event('key repeated across records',e['src'],node,key=e['key'],occurrences=len(hits)))
                continue
        if any(e.get('key')==f.get('key') and e['src']['page']==f['src']['page'] and
               inside(center(e['src']['box']),f['src']['box']) for f in A+B):continue
        if any(t['reason'].startswith(('record prefix','repeated keys')) and
               inside(center(e['src']['box']),t['gen']['box']) for t in B):
            ra.append(dict(e,reason='possible list representation'))
        else:A.append(e)
    for e in base['B']['events']:
        if e['reason']=='owner/header':
            if not ((ROLE.match(e['before']) and ROLE.match(e['after'])) or
                        (ROLE.match(e['before']) and e['after'].endswith(('자','인')) and
                         len(e['after'])>=3 and not e['before'].endswith('정보'))):
                rb.append(dict(e,reason='unconfirmed OCR owner'))
                continue
        B.append(e)
    for f in B:
        if f['reason']=='repeated column became scalar':
            A=[e for e in A if e.get('key')!=f['key'] or e['src']['page']!=f['src']['page']]
    for f in A+B:
        ra=[e for e in ra if not (e.get('key') and e.get('key')==f.get('key') and e['src'] and
            e['src']['page']==f['src']['page'] and inside(center(e['src']['box']),f['src']['box']))]
    if B:rb=[e for e in rb if e['reason']!='no reliable relation evidence']
    result=metric(part(A,ra,base['A']['observed']),part(B,rb,base['B']['observed']))
    result.update({k:v for k,v in base.items() if k not in result})
    result['recovered']=recovered
    result['graph']={'src':g.dump(),'gen':h.dump()}
    return result


def aligned_losses(a,b,g,h):
    """Check erased adjacent pairs only on a registered, otherwise stable form."""
    p=g.pages[a['root']['page']-1]
    q=h.pages[b['root']['page']-1]
    if p['shape']!=q['shape'] or a['root']['box']!=b['root']['box']:return []
    if len(a['cells'])!=len(b['cells']):return []
    cleared=[]
    dest={tuple(d['box']):d for d in b['cells']}
    for x in a['cells']:
        y=dest.get(tuple(x['box']))
        if y and g.printed(x) and not h.printed(y):cleared.append(x)
    if len(cleared)!=2:return []
    x,z=cleared
    vertical=g.target(z,'under') is x
    horizontal=g.target(x,'paired_with') is z
    if not (vertical or horizontal):return []
    # Exclude a cleared value-only row. Keys above data and alternating
    # key/value bands have different neighborhood signatures.
    if horizontal:
        row=a['rows'][x['box'][1]]
        if len(row)<2 or row.index(x)%2 or (g.target(x,'column_key') and g.target(z,'column_key')):return []
    if vertical and g.target(x,'under') and g.target(x,'under')['text']:return []
    if any(w.isdigit() for w in x['text']) or (x['text'] and h.near(x['text'])):return []
    # No new text elsewhere in the registered region (e.g. moved labels).
    diff=cv.absdiff(crop(p['_gray'],a['root']['box']),crop(q['_gray'],a['root']['box']))
    total=int((diff>35).sum())
    support=sum(int((cv.absdiff(g.pixels(n),h.pixels(n))>35).sum()) for n in cleared)
    if support<.92*total or total<35:return []
    return [event('cleared column' if vertical else 'cleared key-value pair',x,dest[tuple(x['box'])],
                  key=x['text'] or 'unreadable',neighbor=z['id'],changed_pixels=total)]

def header_paths(a,b,g,h):
    """Sweep horizontal cuts through cells. At a leaf cut, merged headers
    are replaced by their child paths. Compare sequences independently of widths."""
    if a['r']['shape']!=b['r']['shape']:return [],[]
    if len(a['cells'])<8 or len(b['cells'])<6:return [],[]
    def sweep(region,y):
        return sorted([n for n in region['cells'] if n['box'][1]<=y<n['box'][3]],key=lambda n:n['box'][0])
    def token(n):
        return re.sub('[^가-힣]','',n['text'])
    def anchor(x,y):
        return bool(x and y and (x==y or min(len(x),len(y))>=2 and (x in y or y in x)))
    missing=[]
    bindings=[]
    for row in a['rows'].values():
        if len(row)<2:continue
        y=min(n['box'][3] for n in row)-5
        left,right=sweep(a,y),sweep(b,y)
        if min(len(left),len(right))<3:continue
        if sum(iskey(n['text']) for n in left)<2 and not any(g.target(n,'qualified_by') for n in left):continue
        if sum(any(c.isdigit() for c in n['text']) for n in left)>len(left)*.25:continue
        u,v=list(map(token,left)),list(map(token,right))
        if u==v:continue
        links=[(i,j) for i,x in enumerate(u) for j,z in enumerate(v) if anchor(x,z) and u.count(x)==v.count(z)==1]
        # Several headers shifted together above stationary populated columns.
        offsets=Counter(j-i for i,j in links if i!=j and len(u[i])>=2)
        if offsets and offsets.most_common(1)[0][1]>=3 and abs(len(u)-len(v))<=2:
            same_values=[]
            for n in left:
                below=next((c for c in a['cells'] if g.target(c,'under') is n),None)
                if not below or not below['text']:continue
                if any(c['text']==below['text'] and abs(center(c['box'])[0]-center(below['box'])[0])<15
                       and abs(c['box'][1]-below['box'][1])<5 for c in b['cells']):same_values.append(below['id'])
            # Index changes alone also arise from a missed divider or
            # deleted neighbor. Demand actual lateral movement of labels.
            displaced=sum(abs(center(left[i]['box'])[0]-center(right[j]['box'])[0]) >
                          .6*min(size(left[i]['box'])[0],size(right[j]['box'])[0])
                          for i,j in links if i!=j and len(u[i])>=2)
            if len(same_values)>=3 and displaced>=3 and not bindings:
                bindings.append(event('header sequence shifted over fixed records',left[0],right[0],
                                      anchors=same_values,offset=offsets.most_common(1)[0][0]))
        delta=len(u)-len(v)
        if delta<=0 or delta>3 or len(links)<2:continue
        # Try each contiguous gap. Require support on both sides or a strong
        # surviving subsequence. Reject a merely wider merged heading.
        fits=[]
        for i in range(len(v)+1):
            old=u[:i]+u[i+delta:]
            quality=sum(1 if anchor(x,z) else .35 if not x and not z else 0 for x,z in zip(old,v))
            fits.append((quality,i))
        fits.sort(reverse=True)
        quality,index=fits[0]
        if quality<.57*len(v) or quality<=fits[1][0]:continue
        detached=left[index:index+delta]
        if any(token(n) and any(token(n) in t or anchor(token(n),t) for t in v) for n in detached):continue
        for n in detached:
            if not g.printed(n):continue
            below=next((c for c in a['cells'] if g.target(c,'under') is n),None)
            if not below:continue
            if len(sweep(b,int(center(below['box'])[1])))>=len(sweep(a,int(center(below['box'])[1]))):continue
            if any(t['src']['id']==n['id'] for t in missing):continue
            if n['text'] and len(n['text'])>=2 and any(token(n)==token(c) for c in b['cells']):continue
            missing.append(event('leaf column removed',n,b['root'],key=n['text'] or 'unreadable',
                                 before=u,after=v,link=below['id']))
    return missing,bindings

def prose_losses(g,h):
    result=[]
    for p,q in zip(g.pages,h.pages):
        if p['shape']!=q['shape'] or p['digest']==q['digest']:continue
        for r in p['blocks']:
            if r['cells']:continue
            for w in r['labels']:
                if not w['text'].endswith((':','：')):continue
                key=canonical(w['text'])
                if len(key)<2 or len(key)>12:continue
                if any(key in clean(t['text']) for t in q['words']):continue
                x=w['box']
                if crop(q['_gray'],x).std()>6:continue
                changed=(cv.absdiff(p['_gray'],q['_gray'])>35).astype('uint8')
                if crop(changed,x).sum()>.8*changed.sum():
                    z=g.add(r['id']+'/prompt','prompt',p['page'],x,key)
                    result.append(event('standalone key cleared',z,key=key))
    return result
