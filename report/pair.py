"""Self-contained report, no network references or active OCR strings."""
from html import escape
import json,base64
import cv2 as cv

def rules(data):
    """Labels the field and role dictionaries accepted, and the source-form schema, folded."""
    r=data.get('rules')
    if not r:return ''
    def chips(xs):
        return ' '.join(escape(x['key'])+'<small>('+escape(x['rule'])+')</small>' for x in xs) or '없음'
    s=(data.get('model') or {}).get('schema')
    head=('서식 스키마 '+escape(s.get('status',''))+' · 필드 '+str(len(s.get('fields') or []))+' · 역할 '+str(len(s.get('roles') or []))
          +' · 버림 '+str(len(s.get('rejected') or []))) if s else '서식 스키마 사용 안 함'
    return ('<details><summary>적용된 규칙 · 업무 항목 '+str(len(r['fields']))+' · 역할 '+str(len(r['roles']))+'</summary>'
            '<p>'+head+'</p><p><b>업무 항목 사전</b> '+chips(r['fields'])+'</p><p><b>역할 사전</b> '+chips(r['roles'])+'</p></details>')

def render(data,out):
    def pretty(obj):return escape(json.dumps(obj,ensure_ascii=False))
    panels=[]
    cards=[]
    layers={}
    for k,name,parts in [('M1','업무 의미',['필드','관계']),('M2','영역 내부',['라벨','구획']),('M3','전체 배치',['위치','관계'])]:
        if k not in data['metrics']:continue
        m=data['metrics'][k]
        score='—' if m['score'] is None else f"{m['score']:.3f}"
        low=m.get('score_low')
        span=f' · 하한 {low:.3f} (검토 {m.get("open",0)}건이 모두 결함일 때)' if low is not None and low!=m['score'] else ''
        cards.append(f'<button data-axis="{k}"><b>{k}　{name}</b><strong>{score}</strong>{m["status"]} · 관측 결함 {m["defects"]}{span}</button>')
        rows=[]
        def add(e,kind,label):
            for s in ['src','gen']:
                a=e[s]
                if not a:continue
                key=(s,a['page'])
                for x,y,u,v in e.get(s+'_cells') or [a['box']]:
                    layers.setdefault(key,[]).append(f'<rect class="{k} {kind}" x="{x}" y="{y}" width="{u-x}" height="{v-y}"><title>{escape(label)}</title></rect>')
        if 'verification' in m:
            v=m['verification']
            rows.append('<h3>모델 검토 · '+escape(v['status'])+'</h3><p>기존 '+str(v['baseline'])+' → 로컬 '+str(v['local'])+' → 검토 후 '+str(m['score'])+' · 요청 '+str(v['attempts'])+'회 · 질문 '+str(len(v['questions']))+'개</p>')
            if v['status']=='failed':rows.append('<p>검증 실패 · 로컬 점수 유지</p>')
            for idx,q in enumerate(v['questions']):
                label=f"{q['axis']} {q.get('key','')} · {q.get('reason','')}"
                add(q,'warn',label)
                ans=(v.get('answers') or [None]*len(v['questions']))[idx] or {}
                rows.append('<details class="warn"><summary>'+escape(label)+'</summary>'+pretty(dict(q,**ans))+'</details>')
        for i,z in enumerate('AB'):
            p=m[z]
            rows.append(f'<h3>{z} · {parts[i]}　{p["defects"]}건  /  {p["status"]}</h3><p>점수 {p["score"] if p["score"] is not None else "—"} · 비교 관측 {p["observed"]} · 검토 {len(p["review"])}</p>')
            for field,kind in [('events','bad'),('review','warn')]:
                if not p[field]:continue
                if field=='review':rows.append('<details><summary>판독·대응 검토</summary>')
                for j,e in enumerate(p[field],1):
                    label=f"{z}{j}　{e['reason']}　{e.get('key','')}"
                    add(e,kind,label)
                    rows.append(f'<details class="{kind}"><summary>{escape(label)}</summary>{pretty(e)}</details>')
                if field=='review':rows.append('</details>')
        for j,e in enumerate(m['matches'],1):
            add(e,'good',str(j)+' '+e.get('key',''))
        for t,title in [('record_checks','반복 레코드 소속 대조'),('role_checks','라벨·입력란 연결 판정'),('relation_candidates','글자 영역 관계 후보'),('conflicts','관계 충돌'),('extensions','확장 후보'),('recovered','반복 표기에서 회복'),('bindings','헤더 연결'),('matches','대응 근거')]:
            if m.get(t):rows.append('<details><summary>'+title+'</summary>'+' '.join('<p>'+pretty(x)+'</p>' for x in m[t])+'</details>')
        if k=='M1' and 'transport' in m:
            tr=m['transport']
            paired,source,target=tr['support']
            rows.append(f'<details><summary>셀 내용 대응 {paired}쌍 · 원본 {source} / 생성본 {target}</summary>')
            rows.append('<p>잉크가 검출된 셀의 대응입니다. 아래 숫자는 글자 모양과 OCR의 대응 근거이며 확률이 아닙니다.</p>')
            lookups=[{n['id']:n for n in m['graph'][s]['nodes']} for s in ('src','gen')]
            for x,y,support in tr['pairs']:
                u,v=lookups[0][x],lookups[1][y]
                caption=escape(f"{u['text'] or x} → {v['text'] or y} · {support:.2f}")
                coords=escape(json.dumps([[u['page'],u['box']],[v['page'],v['box']]]),quote=True)
                rows.append(f'<a href="#src{u["page"]}" class="cross" data-pair="{coords}">{caption}</a>')
            rows.append('</details>')
        if k=='M1' and 'graph' in m:
            for side,title in [('src','원본'),('gen','생성본')]:
                graph=m['graph'][side]
                nodes={z['id']:z for z in graph['nodes']}
                rels={'owned_by':'소속','qualified_by':'상위 제목','section':'구역','column_key':'열 연결',
                      'paired_with':'가로 인접','option_of':'선택지','prefix_of':'목록 접두어'}
                rows.append(f'<details><summary>{title} 후보 그래프 · {len(nodes)}개 노드 / {len(graph["edges"])}개 연결</summary>')
                for rel,caption in rels.items():
                    edges=[(nodes[a],nodes[b]) for a,r,b in graph['edges'] if r==rel]
                    if not edges:continue
                    rows.append(f'<details><summary>{caption} · {len(edges)}</summary>')
                    for x,y in edges:
                        label=escape((x['text'] or x['id'])+' → '+(y['text'] or y['id']))
                        coords=escape(json.dumps([x['box'],y['box']]),quote=True)
                        rows.append(f'<a href="#{side}{x["page"]}" class="edge" data-link="{coords}">{label}</a>')
                    rows.append('</details>')
                rows.append('</details>')
        panels.append(f'<section class="{k}">'+''.join(rows)+'</section>')
    images=[]
    for s,title in [('src','원본'),('gen','생성본')]:
        col=[]
        for p in data['observations'][s]:
            h,w=p['shape']
            uri=base64.b64encode(cv.imencode('.png',p['_gray'])[1]).decode()
            boxes=''.join(layers.get((s,p['page']),[]))
            idx=p['page']
            col.append(f'<svg id="{s}{idx}" viewBox="0 0 {w} {h}"><image width="{w}" height="{h}" href="data:image/png;base64,{uri}"/>{boxes}</svg>')
        images.append('<div><h3>'+title+'</h3>'+''.join(col)+'</div>')
    doc="""<!doctype html><html lang="ko"><meta charset="utf-8"><title>Astra · 문서 보존 분석</title>
<style>
body{background:#f1f4f8;color:#193049;font:15px/1.6 "Malgun Gothic",sans-serif;margin:2% 4%}nav,main,.pages{display:grid;gap:14px}nav{grid-template-columns:repeat(3,1fr)}
button,aside{border:1px solid #cdd7de;background:white;border-radius:12px;color:inherit;padding:16px;text-align:left}button{cursor:pointer;font-size:14px}button.on{border-color:#08635b;box-shadow:inset 0 4px #08635b}strong{display:block;font:32px Georgia;margin:6px 0}
main{grid-template-columns: minmax(0,3fr) minmax(310px,1fr)}.pages{grid-template-columns:1fr 1fr}
aside{margin-top:16px;overflow-wrap:anywhere;position:sticky;top:10px;max-height:86vh;overflow:auto}summary{cursor:pointer;padding:5px}details{font-size:13px}
svg{width:100%;background:white;margin-bottom:10px}rect{stroke:currentColor;stroke-width:3;fill:currentColor;fill-opacity:.09}.bad{color:#c63e37}.warn{color:#b66a04}.good{color:#007e77;stroke-width:2;fill-opacity:.02}h3{margin-bottom:4px}p{margin-top:5px}small{color:#52667a}
.cross,.edge{display:block;color:#03695e;padding:4px}.edge:hover{background:#daf5ed}.probe{stroke-width:4;fill-opacity:.10}
@media(max-width:920px){main{display:block}nav{gap:4px}button{padding:8px}}
</style><h1>Astra　<small>문서 정보 보존 분석</small></h1>
<p>각 지표를 선택해 근거를 확인하세요. 점수는 확인한 결함만 반영합니다. review는 검토 필요, partial은 일부만 측정, —는 판독 근거 부족입니다.</p>
<nav>"""+''.join(cards)+"""</nav><p><span class="bad">■ 결함</span>　<span class="warn">■ 검토</span>　
<label><input type="checkbox" id="show"> 대응 영역 표시</label>　<label><input type="checkbox" id="hide"> 원본 화상만</label></p>
<main><div class="pages">"""+''.join(images)+'</div><aside>'+''.join(panels)+rules(data)+'</aside></main><small>'+pretty(data.get('usage',{}))+' '+pretty(data['issues'])+"""</small>
<script>
let axis=document.querySelector('[data-axis]').dataset.axis
function redraw(){
 document.querySelectorAll('button').forEach(b=>b.classList.toggle('on',b.dataset.axis===axis))
 document.querySelectorAll('section,rect').forEach(e=>e.style.display=e.classList.contains(axis)&&
 !(e.tagName==='rect'&&(document.querySelector('#hide').checked||(e.classList.contains('good')&&!document.querySelector('#show').checked)))?'':'none')
}
document.querySelectorAll('button').forEach(b=>b.onclick=()=>{axis=b.dataset.axis;redraw();document.querySelector('aside').scrollTop=0})
document.querySelectorAll('.cross').forEach(a=>a.onclick=ev=>{
 ev.preventDefault()
 document.querySelectorAll('.probe').forEach(n=>n.remove())
 JSON.parse(a.dataset.pair).forEach(([page,[x,y,u,v]],i)=>{
  const svg=document.querySelector('#'+(i?'gen':'src')+page)
  const n=document.createElementNS(svg.namespaceURI,'rect')
  n.setAttribute('class','M1 probe')
  n.style.color=i?'#8327d1':'#0064ce'
  for(const [k,d] of Object.entries({x,y,width:u-x,height:v-y}))n.setAttribute(k,d)
  svg.append(n)
 })
 document.querySelector('#hide').checked=false
 redraw()
 document.querySelector('.probe').scrollIntoView({block:'center'})
})
document.querySelectorAll('.edge').forEach(a=>a.onclick=ev=>{
 ev.preventDefault()
 document.querySelectorAll('.probe').forEach(n=>n.remove())
 const svg=document.querySelector(a.hash)
 const rects=JSON.parse(a.dataset.link)
 rects.forEach(([x,y,u,v],i)=>{
  const n=document.createElementNS(svg.namespaceURI,'rect')
  n.setAttribute('class','M1 probe')
  n.style.color=i?'#8327d1':'#0064ce'
  for(const [k,d] of Object.entries({x,y,width:u-x,height:v-y}))n.setAttribute(k,d)
  svg.append(n)
 })
 document.querySelector('#hide').checked=false
 redraw()
 svg.querySelector('.probe').scrollIntoView({block:'center'})
})
document.querySelectorAll('input').forEach(e=>e.onchange=redraw)
redraw()
</script></html>"""
    (out/'report.html').write_text(doc,encoding='utf8')
