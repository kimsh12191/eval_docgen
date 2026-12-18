"""Original metric report shell with Astra's local evidence and independent scores."""
from collections import Counter
from datetime import date
from html import escape
from urllib.parse import quote
from .htmlkit import CSS,JS,fmt,overall_line,page_overview
from .overview import PARTS,SIDES,cell

TITLE={'m1':'M1 추출 스키마','m2':'M2 Local','m3':'M3 Global'}
INTRO={'m1':'필드와 소속, 헤더, 입력란의 연결을 확인합니다. 값의 변화 자체는 감점하지 않습니다.',
       'm2':'영역별로 라벨과 셀 구조를 비교합니다. 회색 이미지 차이 표시는 점수에 반영하지 않습니다.',
       'm3':'대응 블록의 위치와 블록 사이의 배치 관계를 비교합니다.'}
SECTIONS={'m1':('필드 장부','스키마 관계'),'m2':('라벨 대조','셀 구조 대조'),'m3':('블록 위치','블록 간 관계')}
STATE={'ok':'유지','defect':'결함','unknown':'판단 유보','src_only':'원본에만','gen_only':'생성본에만'}

def scores(c):
    for z in [c]+c.get('parts',[{},{}]):
        v=z.get('score')
        label=f"{fmt(v)} ({z['defects']})" if v is not None else '–'
        yield f"<td class='n' data-v='{v if v is not None else -1}'>{label}</td>"

def evidence_tables(k,c,raw):
    h=[]
    if c['items']:
        h.append("<h3>세부</h3><table><thead><tr><th>번호</th><th>항목</th><th>판정 근거</th></tr></thead><tbody>")
        for item in c['items']:
            unjudged=item['kind']=='unjudged'
            cls='unknown' if unjudged else 'bad'
            h.append(f"<tr class='{cls}'><td><span class='dno{' u' if unjudged else ''}'>{item['num']}</span></td>"
                     f"<td>{escape(item['sub'])}</td><td>{escape(item['text'])}</td></tr>")
        h.append('</tbody></table>')
    for key,title in zip(PARTS[k],SECTIONS[k]):
        units=[u for u in c['units'] if key in u['parts']]
        if not units:continue
        h.append(f"<h3>{title}</h3><table><thead><tr><th>항목</th><th>원본 쪽</th><th>생성 쪽</th><th>판정</th><th>근거</th></tr></thead><tbody>")
        for unit in sorted(units,key=lambda u:u['parts'][key]['state']=='ok'):
            p=unit['parts'][key]
            side=''.join('<td>'+(', '.join(str(n) for n in sorted({b[0] for b in unit[s]})) or '–')+'</td>' for s in SIDES)
            cls={'ok':'','unknown':'unknown'}.get(p['state'],'bad')
            h.append(f"<tr class='{cls}'><td>{escape(unit['name'])}</td>{side}<td>{STATE[p['state']]}</td>"
                     f"<td>{'<br>'.join(map(escape,p['lines']))}</td></tr>")
        h.append('</tbody></table>')
    if k=='m3' and raw.get('conflicts'):
        h.append("<details class='conflicts'><summary>배치 관계 충돌</summary>")
        for r in raw['conflicts']:
            h.append('<p>'+escape(str(r['src'])+' '+str(r['before'])+' → '+str(r['gen'])+' '+str(r['after']))+'</p>')
        h.append('</details>')
    return ''.join(h)

def publish(out,k,packets,relative):
    names=PARTS[k]
    cases=[(r,cell(k,r['raw'][k],r['pages'],r['id'])) for r in packets]
    counts=Counter(c['status'] for r,c in cases)
    h=["<!doctype html><html lang='ko'><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>",
       f"<title>{k.upper()} 결과 보고서</title><style>{CSS}</style><main><h1>{TITLE[k]} 결과 보고서</h1>",
       f"<p class='mut'>{date.today().isoformat()} · 쌍 {len(cases)}개 · Astra</p>",
       '<p>'+' · '.join(f"<span class='st {s}'>{s} {n}</span>" for s,n in sorted(counts.items()))+'</p>',
       f"<p class='intro'>{INTRO[k]}</p>",
       "<details class='policy'><summary>판정과 계산 기준</summary>지표 안에서 결함이 확인되면 fail, 측정한 범위가 보존되면 pass입니다. review는 검토가 필요합니다. 판단 유보는 자동 감점하지 않습니다. 결함 n건에 대한 점수는 7 / (7 + 3n)입니다.</details>",
       "<div class='filters'>"+''.join(f"<button data-s='{s}'>{s}</button>" for s in ['all','fail','pass','review','eval_error','pending'])+'</div>',
       "<h2>전체 점수 (열 제목을 누르면 정렬)</h2><table><thead><tr><th data-k>쌍</th><th data-k>판정</th><th data-k>종합 (결함)</th>"+
       ''.join(f"<th data-k>{name} (결함)</th>" for name in names.values())+"<th data-k>판단 유보</th></tr></thead><tbody>"]
    for r,c in cases:
        s=c['status']
        count=sum(z['kind']=='unjudged' for z in c.get('items',[]))
        h.append(f"<tr data-status='{s}'><td><a href='#{quote(r['id'],safe='')}'>{escape(r['id'])}</a></td><td><span class='st {s}'>{s}</span></td>"
                 +''.join(scores(c))+f"<td class='n'>{count}</td></tr>")
    h.append('</tbody></table><h2>문서별 결과</h2>')
    for r,c in cases:
        s=c['status']
        pid=escape(r['id'])
        raw=r['raw'][k]
        h.append(f"<section class='card' id='{pid}' data-status='{s}'><h2>{pid} <span class='st {s}'>{s}</span></h2>")
        if 'parts' in c:
            path=quote(r['id'],safe='')+'/'
            h.append(f"<p><a href='{path}{k}.json'>{k}.json</a> · <a href='{path}report.html'>Astra 상세 근거 ↗</a></p>")
            if c['score'] is not None:
                h.append(overall_line(dict(score=c['score'],defects=c['defects'],parts={p['key']:p for p in c['parts']}),names))
            if raw['status']!='measured':h.append("<p class='unknown'>판독 또는 대응 검토가 필요합니다.</p>")
            items=[dict(it,**{side:[(b[0],b[1:]) for b in it[side]] for side in SIDES}) for it in c['items']]
            h.append('<h3>페이지 요약</h3>'+page_overview(*[[p['path'] for p in r['pages'][side]] for side in SIDES],
                                                      items,lambda path:escape(relative(path,out))))
            h.append(evidence_tables(k,c,raw))
        else:h.append(escape(c.get('error') or '결과 대기 중'))
        h.append('</section>')
    h.append(f'</main><script>{JS}</script></html>')
    tmp=out/'report.html.tmp'
    tmp.write_text('\n'.join(h),encoding='utf8')
    tmp.replace(out/'report.html')
