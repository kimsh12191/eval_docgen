"""Conservative field proposal, image verification and role graph comparison."""
import re
import cv2 as cv
from collections import defaultdict
from astra_eval.core.vision import clean,center,size,local,crop,enclosing,inside
from astra_eval.core.matching import assign, distance, similarity
from astra_eval.core.scoring import event, part, metric

# Generic vocabulary, independent of the test inventory. Extend for a domain.
ALIASES={'이름':'성명','성함':'성명','전화':'전화번호','연락처':'전화번호','이메일주소':'이메일',
         '핸드폰':'휴대전화','휴대폰':'휴대전화','주소지':'주소','생년월일자':'생년월일',
         '직장명':'회사명','메일주소':'이메일','email':'이메일','name':'성명','address':'주소'}
FIELD=re.compile(r'(번호|주소|위치|소재지|명칭|성명|상호|법인명|대표자|연락처|전화|휴대폰|팩스|이메일|성별|관계|자격|'
                 r'기간|연도|일시|일자|년월일|기한|날짜|시작일|종료일|발생일|정리일|일수|신청일|발급일|'
                 r'구분|종류|분류|종별|유형|항목|내용|내역|부서|직위|직급|담당자|책임자|서명|확인자|'
                 r'금액|총액|합계|단가|가격|수량|단위|잔액|원금|이자|이율|세액|세율|세목|한도|비율|면적|'
                 r'구조|용도|지번|층별|가액|수수료|비고|업태|종목|예금주|소유자|사업장|코드|여부|사유|품명|은행명|금|액)$')
ROLE=re.compile(r'^(.*(신청인|대리인|본인|계약자|수익자|보호자|공급자|수령인|채무자|채권자|의뢰인|위임인|담보제공자|설정자|고객|납세자|매도인|매수인))(정보|사항|인적사항)?$')

def canonical(s):
    s=clean(re.split(r'[:：]',s)[0])
    # Bilingual forms often print the English gloss below the Korean key.
    if re.match(r'^[가-힣]{2,}[a-z]{2,}$',s):
        s=re.sub('[a-z]+$','',s)
    return ALIASES.get(s,s)

def possible(s):
    return 1<len(s)<=16 and not any(c.isdigit() for c in s) and bool(re.search('[가-힣a-z]',s))

def fields(pages):
    out=[]
    for p in pages:
        heading=''
        for r in p['blocks']:
            cells=r['cells']
            groups=defaultdict(list)
            for a in r['labels']:groups[a['cell']].append(a)
            names={i:canonical(''.join(a['text'] for a in g)) for i,g in groups.items()}
            if not cells:
                title=clean(r['text'])
                if ROLE.match(title):heading=title
                for a in r['labels']:
                    key=canonical(a['text'])
                    if possible(key) and (FIELD.search(key) or ':' in a['text']) and len(key)<11:
                        out.append(field(r,a['box'],key,heading,None))
                continue
            region_width=size(r['box'])[0]
            # Candidate multi-column header and left-hand owner cells.
            parents={}
            for i,c in enumerate(cells):
                key=names.get(i,'')
                if not possible(key):continue
                children=[j for j,d in enumerate(cells) if 0<=d[1]-c[3]<.013*p['shape'][1]
                          and c[0]-4<=d[0] and d[2]<=c[2]+4 ]
                if len(children)>=2 and any(possible(names.get(j,"")) for j in children) and (size(c)[0]<.85*region_width or ROLE.match(key)):
                    for j in children:parents[j]=key
            role=heading
            owners={}
            for i,c in enumerate(cells):
                key=names.get(i,'')
                if not possible(key): continue
                if c[0]-r['box'][0]<6 and size(c)[0]<region_width*.32:
                    right=[j for j,d in enumerate(cells) if 0<d[0]-c[2]<12 and c[1]-3<=d[1] and d[3]<=c[3]+3]
                    if len(right)>=2 and any(FIELD.search(names.get(j,'')) for j in right):
                        for j,d in enumerate(cells):
                            if d[0]>=c[2] and c[1]<=center(d)[1]<=c[3]:owners[j]=key
                        continue
                if ROLE.match(key) and (c[0]-r['box'][0]<region_width*.15 or size(c)[0]>.6*region_width):
                    role=key
                    continue
                if size(c)[0]>.84*region_width: continue
                row=[j for j,d in enumerate(cells) if abs(d[1]-c[1])<4]
                header=(len(row)>=3 and sum(possible(names.get(j,'')) for j in row)>=.60*len(row)
                        and not any(re.search(r'\d{2}',names.get(j,'')) for j in row))
                is_key=(len(row)>=4 and len(row)%2==0 and row.index(i)%2==0 and
                        sum(bool(FIELD.search(names.get(j,''))) for j in row[::2])>=2)
                if not (FIELD.search(key) or (header and len(key)<=8) or i in parents or is_key):continue
                # A repeated data column is one slot. Its data rows are not keys.
                if not FIELD.search(key) and any(abs(d[0]-c[0])<4 and abs(d[2]-c[2])<4
                        and d[3]<c[1] and FIELD.search(names.get(j,'')) for j,d in enumerate(cells)):
                    continue
                box=enclosing([a['box'] for a in groups[i]])
                owner=owners.get(i,parents.get(i,role))
                out.append(field(r,box,key,owner,i))
    return out

def field(r,b,key,owner,idx):
    return dict(id=r['id'],page=r['page'],box=b,key=key,owner=owner,cell=idx,
                pos=local(b,r['box']),_r=r)

def weight(a,b):
    sim=similarity(a['key'],b['key'])
    if sim<.84:return 0
    return (.65*sim+.19*(a['owner']==b['owner'])+.03*(a['id']==b['id'])+.06*(a['_r']['digest']==b['_r']['digest'])
            +.07*(1-distance(a['pos'],b['pos'])))

def patch_exists(a,pages,threshold=.92):
    """Recover labels OCR missed. Restricted to near-identical raster evidence."""
    im=crop(a['_r']['_gray'],a['box'])
    h,w=im.shape
    if min(h,w)<4 or im.std()<15:return None
    for p in pages:
        if any(x>y for x,y in zip(im.shape,p['shape'])): continue
        heat=cv.matchTemplate(p['_gray'],im,cv.TM_CCOEFF_NORMED)
        _,v,_,(x,y)=cv.minMaxLoc(heat)
        if v>threshold:
            if a['_r']['cells'] and 'blocks' in p and not any(
                r['cells'] and inside((x+w/2,y+h/2),r['box']) for r in p['blocks']):
                continue
            return dict(id='visual',page=p['page'],box=[x,y,x+w,y+h],confidence=round(v,4))
    return None

def evidence(a,pages,other):
    # Differentiates a cleared/replaced key from an OCR fluctuation.
    p=next((p for p in pages if p['page']==a['page']),None)
    if p is None or p['shape']!=a['_r']['shape']:return 'uncertain'
    before=crop(a['_r']['_gray'],a['box'])
    after=crop(p['_gray'],a['box'])
    if not before.size or before.std()<14:return 'uncertain'
    if cv.absdiff(before,after).mean()<4:return 'same'
    if after.std()<before.std()*.3:return 'cleared'
    if any(z['page']==a['page'] and inside(center(z['box']),a['box']) and
           z['key']!=a['key'] for z in other):return 'replaced'
    return 'uncertain'

def lexical(src,gen):
    a,b=fields(src),fields(gen)
    matches,lost,added=assign(a,b,weight,.54)
    missing,changed,review,unclear,links=[],[],[],[],[]
    for x,y,conf in matches:
        links.append(event('field',x,y,key=x['key'],target=y['key'],owner=x['owner'],
                           target_owner=y['owner'],confidence=conf))
        if x['owner']!=y['owner']:
            if x['owner'] and not y['owner'] and x['cell'] is not None and x['_r']['box']==y['_r']['box'] and any(
                    u['key']==x['owner'] and u['id']==x['id'] and evidence(u,gen,added)=='cleared' for u in lost):
                changed.append(event('lost header',x,y,key=x['key'],before=x['owner'],after=''))
                continue
            if x['owner'] and y['owner'] and similarity(x['owner'],y['owner'])<.8:
                changed.append(event('owner/header',x,y,key=x['key'],before=x['owner'],after=y['owner']))
            else:unclear.append(event('incomplete owner',x,y,key=x['key'],before=x['owner'],after=y['owner']))
    # A header exchange without the corresponding records changes bindings.
    bindings=0
    binding_trace=[]
    for i,(x,y,_) in enumerate(matches):
        if x['cell'] is None or y['cell'] is None:continue
        if x['_r']['digest']==y['_r']['digest'] and x['cell']==y['cell']:
            cells=x['_r']['cells']
            c=cells[x['cell']]
            if (c[1]-x['_r']['box'][1]<.45*size(x['_r']['box'])[1] and
                any(abs(d[0]-c[0])<5 and abs(d[2]-c[2])<5 and d[1]>c[3] for d in cells)):
                bindings+=1
                binding_trace.append(event('same column in identical region',x,y,key=x['key']))
            continue
        if x['id']!=y['id'] or x['_r']['cells']!=y['_r']['cells']:continue
        cells=x['_r']['cells']
        def underneath(c):
            return [d for d in cells if abs(d[0]-c[0])<5 and abs(d[2]-c[2])<5 and d[1]>c[3]]
        c=cells[x['cell']]
        if c[1]-x['_r']['box'][1]>6:continue
        below=underneath(c)
        if not below:continue
        bindings+=1
        binding_trace.append(event('header over data',x,y,key=x['key']))
        if x['cell']==y['cell']:continue
        for u,v,_ in matches[i+1:]:
            if u['id']!=x['id'] or v['id']!=y['id'] or u['cell']!=y['cell'] or v['cell']!=x['cell']:continue
            other=underneath(cells[u['cell']])
            if other and all(crop(x['_r']['_gray'],d).std()>12 and cv.absdiff(
                crop(x['_r']['_gray'],d),crop(y['_r']['_gray'],d)).mean()<2 for d in [below[0],other[0]]):
                changed.append(event('swapped column bindings',x,y,key=x['key'],other=u['key'],data=[below[0],other[0]]))
    budget=18
    for x in lost:
        reason=evidence(x,gen,added)
        if reason=='same':continue
        found=None
        if budget>0:
            found=patch_exists(x,gen)
            budget-=1
        if found:
            review.append(event('visual match only',x,found,key=x['key']))
            continue
        similar=any(similarity(x['key'],y['key'])>=.62 for y in added)
        structural=(x['cell'] is not None and x['box'][1]-x['_r']['box'][1]<.15*size(x['_r']['box'])[1])
        # Wide reflows invalidate local pixel evidence. With no registration
        # a low match rate alone cannot establish which fields were lost.
        registered=any(r['box']==x['_r']['box'] for p in gen if p['page']==x['page'] for r in p['blocks'])
        gone=(x['page']<=len(gen) and gen[x['page']-1]['shape']==x['_r']['shape'] and
              crop(gen[x['page']-1]['_gray'],x['_r']['box']).std()<6)
        # Completely disjoint, legible inventories provide negative evidence
        # only for named business keys. Ambiguous synonyms stay unresolved.
        independent=(not matches and not similar and budget>0 and FIELD.search(x['key'])
                     and sum(bool(FIELD.search(y['key'])) for y in b)>=3
                     and sum(bool(FIELD.search(y['key'])) for y in a)>=3)
        if independent:
            missing.append(event('no counterpart in disjoint field sets',x,key=x['key'],evidence='lexical'))
            review.append(event('verify disjoint vocabulary',x,key=x['key']))
        elif (gen and b and (FIELD.search(x['key']) or structural) and not similar and
            (registered or gone) and reason in ('cleared','replaced')):
            missing.append(event('field absent',x,key=x['key'],evidence=reason))
        else:review.append(event('unresolved field',x,key=x['key'],evidence=reason))
    if not a or not b:review.append(event('insufficient field observations'))
    roles=bindings+sum(bool(x['owner'] and y['owner']) for x,y,_ in matches)
    if not roles:unclear.append(event('no reliable relation evidence'))
    result=metric(part(missing,review,len(matches)),part(changed,unclear,roles))
    result.update(bindings=binding_trace,matches=links,extensions=[event('candidate extension',None,y,key=y['key']) for y in added],
                  candidates=[len(a),len(b)])
    return result



def semantic(src,gen):
    from astra_eval.m1.field_graph import refine
    return refine(src,gen,lexical(src,gen))
