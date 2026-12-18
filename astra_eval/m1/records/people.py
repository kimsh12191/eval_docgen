"""Resolve a person from independent anchors, including split records."""
import re
from collections import Counter, defaultdict
from astra_eval.core.vision import center, clean, inside, size
from .nodes import join, order, ref, same_line

NAME=re.compile(r'^(?:(?:신청인|대표자|소유자|고객|예금주|직원|수취인|대리인|가입자|피보험자))?(?:성명|이름|한글명|영문명|fullname|name|givenname)(?:given|name|한글|영문|국문)*$')
ID_ROLE=re.compile(r'^(?:[가-힣]{1,12}(?:번호|식별자)|id|tin|ssn|taxid|identifier|passportno|accountno)$')
def people(ws):
    """Name anchor must be separated from the attribute being tested."""
    starts=[a for a in ws if NAME.fullmatch(a['key'])]
    if len(starts)<2:return []
    result=[]
    for a in starts:
        h=size(a['box'])[1]
        row=same_line(a,ws)
        # A bilingual caption may have been split at a space.
        options=[w for w in row if w['key'] not in ('name','given','영문','국문')]
        if not options:continue
        w=options[0]
        if w['box'][0]-a['box'][2]>h*16:continue
        if len(w['key'])==1:
            # OCR sometimes returns one word per syllable. Stay within the
            # same tight run, never concatenate the next field label.
            parts=[w]
            for token in options[1:]:
                if len(token['key'])!=1 or token['box'][0]-parts[-1]['box'][2]>h*.6:break
                parts.append(token)
            if len(parts)>1:w=join(parts)
        if not re.fullmatch('[가-힣]{2,6}|[a-z]{2,24}',w['key']):continue
        if ID_ROLE.fullmatch(w['key']) or NAME.fullmatch(w['key']):continue
        if all(r['name']['id']!=w['id'] for r in result):result.append(dict(name=w,caption=a))
    return result

def sequence(ws,persons,role):
    """Associate records and their repeated ID labels without consulting ID values."""
    labels=[w for w in ws if w['key']==role]
    if len(persons)<2 or len(labels)<2:return []
    rows=[]
    for i,person in enumerate(persons):
        a=person['name']
        h=size(a['box'])[1]
        end=order(persons[i+1]['name']) if i+1<len(persons) else (a['page']+1,0,0)
        near=[w for w in labels if w['page']==a['page'] and
              -h*.6<center(w['box'])[1]-center(a['box'])[1]<7*h and
              (order(w)<end or abs(center(w['box'])[1]-center(a['box'])[1])<h*.5)]
        if not near:continue
        near.sort(key=lambda z:abs(center(z['box'])[0]-center(a['box'])[0]))
        key=near[0]
        if len(near)>1 and abs(center(near[1]['box'])[0]-center(key['box'])[0])<h:continue
        rows.append(dict(person,role=key))
    if len(rows)<2:return []
    # Identify the dominant slot relative to the attribute label. A value
    # may occur to its right in inline forms or underneath in vertical ones.
    numbers=[w for w in ws if 6<=len(w['key'])<=24 and sum(ch.isdigit() for ch in w['key'])>=5
             and re.fullmatch(r'[A-Za-z0-9 ()+./–-]+',w['text'])]
    for r in rows:
        k=r['role']
        x,y=center(k['box'])
        h=size(k['box'])[1]
        hits=[]
        for n in numbers:
            if n['page']!=k['page']:continue
            u,v=center(n['box'])
            if .55*h<v-y<3.7*h and abs(x-u)<max(2.6*h,size(k['box'])[0]):
                hits.append((abs(x-u)+v-y,'below',n))
            elif abs(v-y)<h*.55 and 0<=n['box'][0]-k['box'][2]<12*h:
                hits.append((n['box'][0]-k['box'][2]+abs(v-y),'right',n))
        if hits:
            _,r['direction'],r['value']=min(hits,key=lambda x:x[0])
    direct=[r for r in rows if 'value' in r]
    if len(direct)<2 or len({r['direction'] for r in direct})>1:return []
    if len({r['value']['id'] for r in direct})!=len(direct):return []
    # A split fragment can be reattached only when there is one orphan
    # and one open record. Require the same column and a following record.
    open_rows=[r for r in rows if 'value' not in r]
    if len(open_rows)==1 and direct[0]['direction']=='below':
        r=open_rows[0]
        k=r['role']
        h=size(k['box'])[1]
        used={a['value']['id'] for a in direct}
        next_record=next((a for a in rows if order(a['name'])>order(r['name'])),None)
        if next_record and next_record['name']['page']==k['page']+1:
            offset=sum(center(a['value']['box'])[0]-center(a['role']['box'])[0] for a in direct)/len(direct)
            choices=[n for n in numbers if n['id'] not in used and n['page']==k['page']+1
                     and 0<center(next_record['name']['box'])[1]-center(n['box'])[1]<10*h
                     and abs(center(n['box'])[0]-center(k['box'])[0]-offset)<h*1.6]
            if len(choices)==1:r.update(value=choices[0],direction='continuation')
    return rows

def person_groups(ws):
    owners=people(ws)
    if len(owners)<2:return {}
    roles=Counter(w['key'] for w in ws if ID_ROLE.fullmatch(w['key']))
    return {role:sequence(ws,owners,role) for role,n in roles.items() if n>=2}

def column_groups(pages):
    """One person per row. Derive column roles from the header, never row order."""
    result=defaultdict(list)
    for page in pages:
        cells=[c for block in page['blocks'] for c in block['cells']]
        if len(cells)<6:continue
        def read(c):
            subset=[dict(w,key=clean(w['text']),page=page['page'],id=f"{page['page']}/w{i}")
                    for i,w in enumerate(page['words']) if inside(center(w['box']),c)]
            return join(sorted(subset,key=lambda n:n['box'][0])) if subset else None
        anchors=[w for w in page['words'] if NAME.fullmatch(clean(w['text']))]
        used=set()
        for anchor in anchors:
            header=next((c for c in cells if inside(center(anchor['box']),c)),None)
            if not header or tuple(header) in used:continue
            used.add(tuple(header))
            siblings=[c for c in cells if c!=header and abs(c[1]-header[1])<=4 and abs(c[3]-header[3])<=4]
            labels=[read(c) for c in siblings]
            for col,key in zip(siblings,labels):
                if not key or not ID_ROLE.fullmatch(key['key']):continue
                aligned=lambda a,b:abs(a[0]-b[0])+abs(a[2]-b[2])<=9
                x,y=header,col
                while True:
                    a=next((z for z in cells if 0<z[1]-x[3]<=9 and aligned(z,x)),None)
                    if not a:break
                    b=next((z for z in cells if abs(a[1]-z[1])<=4 and abs(a[3]-z[3])<=4 and aligned(z,y)),None)
                    if not b:break
                    x,y=a,b
                    value=read(b)
                    if value and value['key']==key['key']:break
                    owner=read(a)
                    if not owner or not value or not re.fullmatch('[가-힣a-z]{2,32}',owner['key']):continue
                    if not re.fullmatch('[a-z0-9]{6,24}',value['key']) or sum(ch.isdigit() for ch in value['key'])<5:continue
                    result[key['key']].append(dict(name=owner,role=key,value=value,direction='column'))
    return {key:rows for key,rows in result.items() if len(rows)>=2}


def align_names(src,gen,left,right):
    """Repair fragmented name OCR by mutual, well-separated glyph matches.
    Only use the name cell. The identifier being tested must not aid alignment.
    Duplicate names are left ambiguous even if their row positions differ.
    """
    from astra_eval.core.pixels import stamp, stamp_similarity as ncc
    def names(rows):
        return Counter(r['name']['key'] for r in rows)
    a,b=names(left),names(right)
    if set(a)==set(b) or max(len(left),len(right))>128:return right,[]
    def visual(pages,row):
        word=row['name']
        pg=pages[word['page']-1]
        cell=next((rect for g in pg['blocks'] for rect in g['cells'] if inside(center(word['box']),rect)),None)
        if not cell or '_gray' not in pg:return None
        if any(node and node['page']==word['page'] and inside(center(node['box']),cell)
               for node in (row['role'],row.get('value'))):return None
        x,y,u,v=cell
        if min(u-x,v-y)<10:return None
        return stamp(pg,[x+2,y+2,u-2,v-2])
    old=[visual(src,r) for r in left]
    new=[visual(gen,r) for r in right]
    scores=[[ncc(v,w) for w in new] for v in old]
    aligned=list(right)
    repaired=[]
    for i,vals in enumerate(scores):
        if not vals or max(vals)<.86:continue
        j=vals.index(max(vals))
        rival=max([0]+[v for k,v in enumerate(vals) if k!=j]+[row[j] for k,row in enumerate(scores) if i!=k])
        x,y=left[i]['name'],right[j]['name']
        if vals[j]-rival<.12 or a[x['key']]!=1 or b[y['key']]!=1 or a[y['key']] or b[x['key']]:continue
        aligned[j]=dict(right[j],name=dict(y,key=x['key']))
        repaired.append(dict(src=ref(x),gen=ref(y),similarity=vals[j],margin=round(vals[j]-rival,3)))
    return aligned,repaired


def complete_split(ws,wt,src,gen):
    """Infer one orphan slot from other records, never from matching digits.

    Require a complete set of unique names in order, one across-page split,
    a translation agreed on by the other owners and surviving context on
    both fragments. The unreadable role itself remains null in the evidence.
    """
    if len(gen)<2 or len(src)!=len(gen)+1:return gen
    if any('value' not in r or r['direction']!='below' for r in src+gen):return gen
    names=[r['name']['key'] for r in src]
    keys=[r['name']['key'] for r in gen]
    if len(set(names))!=len(names) or names[1:]!=keys:return gen
    people_gen=people(wt)
    selected=[p['name'] for p in people_gen if p['name']['key'] in names]
    if [w['key'] for w in selected]!=names:return gen
    owner=selected[0]
    old=src[0]['name']
    original=src[0]['value']
    page=gen[0]['name']['page']
    if owner['page']+1!=page or len({w['page'] for r in src for w in [r['name'],r['value']]})!=1:return gen
    if any(r[k]['page']!=page for r in gen for k in ['name','value']):return gen
    if any(order(owner)<order(r['name'])<order(selected[1]) for r in people_gen):return gen
    h=size(old['box'])[1]
    def delta(a,b):
        return tuple(y-x for x,y in zip(center(a['box']),center(b['box'])))
    shifts=[delta(a['name'],b['name']) for a,b in zip(src[1:],gen)]
    dx,dy=map(lambda v:sum(v)/len(v),zip(*shifts))
    def agrees(a,b,shift,tol):
        return all(abs(v-u)<tol for u,v in zip(shift,delta(a,b)))
    if not all(agrees(a[k],b[k],(dx,dy),h) for a,b in zip(src[1:],gen) for k in ['name','role']):return gen
    choices=[w for w in wt if w['page']==page and order(w)<order(selected[1])
             and agrees(original,w,(dx,dy),1.4*h) and 6<=len(w['key'])<=24
             and sum(c.isdigit() for c in w['key'])>=5]
    if len(choices)!=1:return gen
    def support(anchor,target,shift,lo,hi):
        matches={}
        for a in ws:
            if a['page']!=anchor['page'] or a['id']==anchor['id'] or len(a['key'])<2:continue
            x,y=delta(anchor,a)
            if not (lo*h<y<hi*h and abs(x)<35*h):continue
            for b in wt:
                if b['page']==target['page'] and b['key']==a['key'] and agrees(a,b,shift,.65*h):
                    matches[a['key']]=ref(b)
                    break
        return list(matches.values())
    upper=support(old,owner,delta(old,owner),-3,.6)
    lower=support(original,choices[0],(dx,dy),-1.3,3)
    if min(len(upper),len(lower))<3:return gen
    return [dict(name=owner,value=choices[0],role=None,direction='split_registration',
                 registration=dict(upper=upper,lower=lower,other_owners=[ref(w) for w in selected[1:]]))]+gen
