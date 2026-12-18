"""Label vocabulary and raster verification shared by M1 and M2."""
import re
from contextlib import contextmanager
from contextvars import ContextVar
import cv2 as cv
from astra_eval.core.vision import clean, crop, inside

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

# Per-document additions to FIELD and ROLE (canonical keys), e.g. from a source-form schema.
# Empty unless a caller sets them with vocabulary(); then both sides are judged with the same set.
EXTRA=ContextVar('astra_vocabulary',default=(frozenset(),frozenset()))

@contextmanager
def vocabulary(fields=(),roles=()):
    token=EXTRA.set((frozenset(fields),frozenset(roles)))
    try:yield
    finally:EXTRA.reset(token)

# Which dictionary rule recognised each label, collected while a caller records (for reports).
HITS=ContextVar('astra_rule_hits',default=None)

@contextmanager
def recording():
    """Collect {'fields': {key: rule}, 'roles': {title: rule}} for the labels the dictionaries accept."""
    hits=dict(fields={},roles={})
    token=HITS.set(hits)
    try:yield hits
    finally:HITS.reset(token)

def _hit(kind,key,rule):
    hits=HITS.get()
    if hits is not None and key not in hits[kind]:hits[kind][key]=rule

def is_field(key):
    m=FIELD.search(key)
    if m:
        _hit('fields',key,f"접미사 '{m.group(1)}'")
        return True
    if key in EXTRA.get()[0]:
        _hit('fields',key,'서식 스키마')
        return True
    return False

def is_role(title):
    m=ROLE.match(title)
    if m:
        _hit('roles',title,f"역할 '{m.group(2)}'")
        return True
    roles=EXTRA.get()[1]
    if roles and (title in roles or re.sub('(정보|사항|인적사항)$','',title) in roles):
        _hit('roles',title,'서식 스키마')
        return True
    return False

def canonical(s):
    s=clean(re.split(r'[:：]',s)[0])
    # Bilingual forms often print the English gloss below the Korean key.
    if re.match(r'^[가-힣]{2,}[a-z]{2,}$',s):
        s=re.sub('[a-z]+$','',s)
    return ALIASES.get(s,s)

def possible(s):
    return 1<len(s)<=16 and not any(c.isdigit() for c in s) and bool(re.search('[가-힣a-z]',s))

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
