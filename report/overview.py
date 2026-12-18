"""Map Astra evidence into the original combined viewer's data model."""
from datetime import date
from pathlib import Path
from urllib.parse import quote
import json

TITLES={'m1':'M1 추출 스키마','m2':'M2 국소','m3':'M3 전역'}
PARTS={'m1':{'A':'A 필드','B_schema':'B 스키마'},
       'm2':{'A':'A 라벨','B':'B 셀 구조'},'m3':{'A':'A 위치','B':'B 배치'}}
REASONS={
    'owner permutation':'동일 인물들의 식별번호 소속 교환',
    'role exchange within record':'반복 레코드 안에서 같은 값에 적용되는 항목명 변경',
    'opposed roles exchanged':'전후 역할별 값의 소속 교환',
    'detached record header':'분리된 반복 행에서 적용 머리글 소실',
    'binding changed':'필드와 연결 대상의 대응 변경', 'field':'필드 대응','same column in identical region':'동일 영역에서 열 대응 유지',
    'field absent':'필드 누락','unresolved field':'필드 대응 불확실','incomplete owner':'소속 일부 미확인',
    'no reliable relation evidence':'관계를 판독할 근거 부족','unconfirmed OCR owner':'소속 문자 판독 불확실',
    'visual match only':'글자 모양만 대응','section heading erased':'하위 항목의 상위 제목 소실',
    'crossed print runs':'입력란은 유지되고 라벨이 서로 바뀜','slot exchange':'라벨 위치 교환',
    'question erased beside surviving controls':'선택지는 남고 질문이 지워짐',
    'leaf column removed':'하위 열 소실','grid edit':'셀 분할·병합 또는 구성 변화',
    'label shift':'라벨 위치 변경','visual label shift':'라벨 위치 변경(영상 확인)',
    'label not confirmed':'라벨 대응 불확실','label cleared':'라벨 누락','possible new label':'새 라벨 후보',
    'region unmatched':'영역 대응 불확실','block unmatched':'블록 대응 불확실',
    'disjoint':'대응 블록의 위치가 겹치지 않음','relation conflict':'블록 간 배치 관계 변경',
    'region':'영역 대응','block':'블록 대응','new label':'새 라벨','absent block':'블록 누락',
    'print absent at aligned slot':'정렬된 입력란에서 라벨 소실','unresolved correspondence':'대응 검토 필요',
    'possible displaced label':'라벨 이동 후보','unresolved run reassignment':'글자 영역의 소속 변경 후보',
    'possible missing parent heading':'상위 제목 소실 후보','qualifier erased under retained heading':'한정 문구 소실 후보'}
SIDES=('src','gen')

def boxes(pages,e,side,detail=False):
    if e.get('owner_edges'):
        positions=[]
        for edge in e['owner_edges']:
            for role in ('value','name','attribute'):
                node=edge.get(side+'_'+role)
                if node:
                    for pos in boxes(pages,{side:node},side):
                        if pos not in positions:positions.append(pos)
        return positions
    ref=e.get(side)
    if not ref:return []
    n=ref['page']
    pg=pages[side][n-1]
    rects=(e.get(side+'_cells') if detail else None) or [ref['box']]
    return [[n]+[round(v*1000/pg['wh'[i%2]],1) for i,v in enumerate(b)] for b in rects]

def lines(e):
    text=REASONS.get(e['reason'],e['reason'])
    key=e.get('key') or ''
    if e.get('other'):key+=' ↔ '+e['other']
    if key:text=key+' · '+text
    if e.get('count',1)>1:text+=' · '+str(e['count'])+'건'
    result=[text]
    for k,name in [('owner','원본 소속'),('target_owner','생성본 소속'),('before','변경 전'),
                   ('after','변경 후'),('evidence','근거'),('shift','변위'),('confidence','대응값')]:
        if e.get(k):result.append(name+' '+str(e[k]))
    return result

def evidence(k,m,pages):
    units=[]
    items=[]
    def unit(e,name):
        u=dict(n=len(units)+1,name=name,parts={},spots=[],
               **{s:boxes(pages,e,s) for s in SIDES})
        units.append(u)
        return u
    def describe(u,key,state,details):
        part=u['parts'].setdefault(key,dict(state=state,lines=[]))
        rank={'ok':0,'unknown':1,'src_only':2,'gen_only':2,'defect':3}
        if rank[state]>rank[part['state']]:
            part.update(state=state,lines=details+part['lines'])
        else:part['lines'].extend(details)
    groups={}
    for e in m.get('matches',[]):
        name=e.get('key') or ('영역' if k=='m2' else '블록')+' '+str(len(units)+1)
        u=unit(e,name)
        for side in SIDES:
            if e.get(side):groups[side,e[side]['id']]=u
        if m['A']['observed']:describe(u,'A','ok',lines(e))
        if k!='m1' and m['B']['observed']:describe(u,'B','ok',['셀 구조 대조' if k=='m2' else '다른 블록과의 배치 대조'])
        if k=='m1' and e.get('owner') and e['owner']==e.get('target_owner'):
            describe(u,'B_schema','ok',['소속 유지 · '+e['owner']])
    if k=='m1':
        for e in m.get('bindings',[]):
            u=unit(e,e.get('key') or '관계 대응')
            describe(u,'B_schema','ok',lines(e))
    for axis,key in zip('AB',PARTS[k]):
        z=m[axis]
        observations=[(e,False) for e in z['events']]+[(e,True) for e in z['review']]
        verification=m.get('verification',{})
        if verification.get('status') in ('planned','failed','pending','partial'):
            # Unanswered M1 candidates are shown as open; unanswered review items are already in review.
            observations.extend((e,True) for e,ans in zip(verification['questions'],verification.get('answers') or [])
                                if e['axis']==axis and 'priority' in e and not ans)
        for e,uncertain in observations:
            if uncertain:state='unknown'
            elif not e.get('src'):state='gen_only'
            elif not e.get('gen'):state='src_only'
            else:state='defect'
            u=None
            if k!='m1':
                for s in SIDES:
                    if not e.get(s):continue
                    u=groups.get((s,e[s]['id']))
                    if u:break
            if u is None:u=unit(e,e.get('key') or REASONS.get(e['reason'],e['reason']))
            detail=lines(e)
            describe(u,key,state,detail)
            marks={s:boxes(pages,e,s,True) for s in SIDES}
            num=len(items)+1
            items.append(dict(num=num,kind='unjudged' if uncertain else 'defect',sub=PARTS[k][key],
                              text=detail[0],only={'src_only':'src','gen_only':'gen'}.get(state),**marks))
            if not uncertain and any(marks[s]!=u[s] for s in SIDES):
                u['spots'].append(dict(part=key,num=num,**marks))
    return items,units

def cell(k,m,pages,pid):
    if m is None:return dict(status='not_run',link=None)
    if 'A' not in m:
        if m.get('status')=='failed':return dict(status='eval_error',error=m.get('error'),link=None)
        return dict(status='pending',link=None)
    items,units=evidence(k,m,pages)
    parts=[dict(key=key,name=name,score=m[a]['score'],
                defects=m[a]['defects'] if m[a]['score'] is not None else None)
           for a,(key,name) in zip('AB',PARTS[k].items())]
    status=('review' if m['score'] is None else 'fail' if m['defects'] else
            'pass' if m['status']=='measured' else 'review')
    return dict(status=status,astra_status=m['status'],score=m['score'],defects=m['defects'],
                parts=parts,items=items,units=units,link=k+'/report.html#'+quote(pid,safe=''))

def truth_data(t,metrics):
    if not t:return None
    def rect(b):
        n,x,y,w,h=b
        return [n,round(x/1.12,1),round(y/1.584,1),round((x+w)/1.12,1),round((y+h)/1.584,1)]
    labels=t.get('_labels',[])
    def label(i):
        s=str(i)
        return labels[int(s)] if s.isdigit() and int(s)<len(labels) else s
    changes=[dict(text=c.get('desc',''),subs=list(map(label,c.get('keys',[]))),
                  **{s:list(map(rect,c.get(s,[]))) for s in SIDES}) for c in t.get('changes',[])]
    subs=[(k,p) for k in PARTS for p in PARTS[k]]
    values=t.get('expected',[])
    if len(values)==7:subs.insert(2,('m1','B_instance'))
    checks=[]
    expected={}
    for (k,key),raw in zip(subs,values):
        exp={'check':'conditional','keep':'stable','down':'down','na':'not_applicable'}.get(raw,raw)
        sub=k.upper()+'_'+key
        expected[sub]=exp
        for part in metrics[k].get('parts',[]):
            if part['key']!=key:continue
            d=part['defects']
            if d is None:verdict='no_result'
            elif exp=='down':verdict='hit' if d else 'missed'
            elif exp=='stable':verdict='excess' if d else 'hit'
            else:verdict='info'
            checks.append(dict(sub=sub,metric=k,part=key,expected=exp,defects=d,verdict=verdict))
    return dict(changes=changes,checks=checks,expected=expected,
                **{k:t.get(k,'') for k in ['form','sector','type','group']})

def publish(out,packets,has_truth,relative):
    cases=[]
    for r in packets:
        metrics={k:cell(k,r['raw'].get(k),r['pages'],r['id']) for k in TITLES}
        images={s:[relative(p['path'],out) for p in r['pages'][s]] for s in SIDES}
        cases.append(dict(id=r['id'],m=metrics,truth=truth_data(r['truth'],metrics),**images))
    data=dict(out=out.resolve().name,date=date.today().isoformat(),has_truth=has_truth,cases=cases,
              metrics=[dict(key=k,title=t) for k,t in TITLES.items()])
    template=Path(__file__).with_name('combined_template.html').read_text(encoding='utf8')
    template=template.replace('판단 불가(결함으로 셈)','판단 불가(자동 감점 없음)')
    blob=json.dumps(data,ensure_ascii=False).replace('<',r'\u003c')
    tmp=out/'combined.html.tmp'
    tmp.write_text(template.replace('__DATA__',blob),encoding='utf8')
    tmp.replace(out/'combined.html')
