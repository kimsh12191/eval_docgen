"""Local research report. Ground truth and review notes stay out of inference."""
from collections import defaultdict
from html import escape
import json
from PIL import Image,ImageDraw
from experiments.owners.owner_bench import root
from experiments.hybrid.role_report import REVIEW
from experiments.transfer.v3_eval import source
from experiments.prepare import pages

notes={'P'+i.zfill(4):v for ids,v in REVIEW.items() for i in ids.split()}
notes.update({
 'P0086':'두 사람을 이름으로 먼저 대응했다. 서로의 납세자번호가 반대편 사람에게 연결된다.',
 'P0089':'두 번째 사람의 번호가 다음 쪽으로 넘어간다. 다른 두 레코드의 열 위치와 남은 빈자리 하나를 이용해 연결했다.',
 'P0087':'두 번째 사람의 날짜 옆에 거주관할권 라벨이 온다. 다른 레코드에서 반복되는 생년월일의 역할이 바뀌었다.',
 'P0090':'앞쪽 이름과 뒷쪽 번호의 연결은 나머지 두 사람의 반복 위치와 양쪽 주변 문구로 추정했다. 번호 교환과 두 번째 사람의 날짜 역할 변경을 모두 탐지했다. 뒷쪽의 번호 라벨은 겹쳐서 직접 판독되지 않았다.',
 'P0070':'전후 라벨과 주소가 함께 이동해 원래 연결이 유지된다. 정답은 하락이므로 미탐에 포함했다.',
 'P0066':'두 주소가 반대 시간 역할로 옮겨갔다.',
 'P0067':'주소 문구를 각각 추적하면 원래 반대편에 있던 역할로 연결된다.',
 'P0069':'주소가 서로 반대 역할에 붙었다. 줄바꿈이나 위치 자체에는 감점하지 않는다.'})
titles={'owner permutation':'사람 간 식별번호 교환','role exchange within record':'동일인 안의 필드 역할 변경',
        'opposed roles exchanged':'변경 전후의 주소 교환','detached record header':'분리된 레코드의 열 제목 누락'}
combined='../../work/ownership23/combined.html'
def link(e):
    return f'<a href="{combined}#{e}">{e}</a>' if e.startswith('P') else e

def clip(e,event,edge,side,num):
    groups=defaultdict(list)
    def add(r,color):
        if r:groups[r['page']].append((r['box'],color))
    for kind,color in [('name','#007968'),('attribute','#8054c9'),('value','#c94111')]:
        add(edge.get(side+'_'+kind),color)
    if not edge:
        if side=='src':add(event['old_header'],'#8054c9')
        for b in event[side+'_cells']:add(dict(page=event[side]['page'],box=b),'#c94111')
    items=[]
    for page,boxes in sorted(groups.items()):
        file=(source if e.startswith('P') else pages)(side,e)[page-1]
        with Image.open(file) as raw:
            im=Image.new('RGB',raw.size,'white')
            rgba=raw.convert('RGBA')
            im.paste(rgba,mask=rgba.getchannel('A'))
        draw=ImageDraw.Draw(im)
        for (x,y,u,v),color in boxes:draw.rectangle((x-3,y-3,u+3,v+3),outline=color,width=2)
        x,y,u,v=[fn(vs) for fn,vs in zip((min,min,max,max),zip(*(b for b,c in boxes)))]
        clip=im.crop((max(0,x-85),max(0,y-(45 if edge else 125)),min(im.width,u+85),min(im.height,v+35)))
        name=f'proof/{e}-{num}-{side}-{page}.png'
        clip.save(root/name)
        items.append(f'<small>{page}쪽</small><a href="{name}"><img loading="lazy" src="{name}" alt="{e} {side} {page}쪽"></a>')
    return '<div>'+''.join(items)+'</div>'

def run():
    (root/'proof').mkdir(exist_ok=True)
    rows=sorted(map(json.loads,(root/'audit.jsonl').read_text().splitlines()),key=lambda r:r['eid'])
    assert len(rows)==400
    out=['''<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>반복 레코드의 소속 검증 · Astra</title><style>
body{background:#f3f6f8;color:#12293d;font:16px/1.65 'Malgun Gothic',sans-serif;max-width:1160px;margin:auto;padding:24px}
a{color:#1556a2}nav{display:flex;gap:18px;flex-wrap:wrap}section{background:white;padding:1.2rem;margin:1rem 0;border:1px solid #dfe7eb;border-radius:10px}
h2{margin:2rem 0 .3rem}h3{margin:0}main{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin:1rem 0}
main div{min-width:0;background:#f7f9fa;padding:8px}img{display:block;max-width:100%;margin:auto}small{display:block;color:#52616b}
td,th{padding:8px;text-align:left;border-bottom:1px solid #dde5ea}table{border-collapse:collapse;width:100%}
@media(max-width:650px){main{display:block}body{padding:10px}}</style>
<h1>반복 레코드의 소속 검증</h1>
<nav><a href="#people">사람과 값</a><a href="#time">전후 관계</a><a href="#other">기존 300쌍</a>
<a href="#remain">남은 미탐</a><a href="#controls">통제 실험</a><a href="23.png">23쌍 변경 위치</a>
<a href="../../work/ownership23/combined.html">통합 보고서</a> <a href="split.png">두 쪽에 걸친 레코드</a></nav>
<section><strong>M1-B 하락 탐지</strong>　v3 35 → 42 / 58　·　기존 300쌍 35 → 40 / 60
<p>미탐 23쌍 중 7쌍을 추가 탐지했다. B 변경 주석 29건 중 8건에서 근거 상자가 주석 중심을 포함했다. 기존 300쌍 중 보존으로 주석된 240쌍은 관측 204쌍에서 오탐 0건, 미측정 36쌍이다. 개발에 사용한 자료다.</p>
왼쪽은 원본, 오른쪽은 생성본이다. 같은 값을 따라가며 <b style="color:#007968">사람 또는 시간 역할</b>과
<b style="color:#8054c9">필드</b>가 어떻게 바뀌는지 본다. <b style="color:#c94111">주황색은 값 또는 이어진 행</b>이다. 그림을 누르면 확대된다.</section>''']
    for anchor,heading,group in [('people','인물별 소속과 역할',['owner permutation','role exchange within record']),
                                 ('time','전후 역할과 값',['opposed roles exchanged']),
                                 ('other','기존 300쌍에서 추가 탐지한 표',['detached record header'])]:
        out.append(f'<h2 id="{anchor}">{heading}</h2>')
        if anchor=='other':out.append('다섯 쌍 모두 열 제목이 연결되지 않은 사례다. 일반적인 표의 쪽 나눔도 같은 모습일 수 있어 검토가 필요하다.')
        for row in rows:
            e=row['eid']
            for j,ev in enumerate(row['proofs']):
                if ev['reason'] not in group:continue
                out.append(f'<section><h3>{link(e)}　{titles[ev["reason"]]}</h3>'+escape(notes.get(e,'전후 네 행의 대응을 확인했다. 분리된 뒷부분에 열 제목이 없다.')))
                for i,edge in enumerate(ev.get('owner_edges',[{}])):
                    out.append('<main>'+''.join(clip(e,ev,edge,s,f'{j}-{i}') for s in ('src','gen'))+'</main>')
                out.append('</section>')
    out.append('<h2 id="remain">남은 미탐과 미측정</h2><section><table>')
    for d in rows:
        if d['target'] and d['new']!='down':
            status='미측정' if d['new']=='?' else '미탐'
            out.append(f'<tr><td>{link(d["eid"])}</td><td>{status}</td><td>{escape(notes[d["eid"]])}</td></tr>')
    out.append('</table></section><h2 id="controls">새로 그린 문서 이미지 통제 실험</h2><section><table><tr><th>조건</th><th>이미지</th><th>기대</th><th>이전 → 현재 B 결함 수</th></tr>')
    for d in json.loads((root/'controls/results.json').read_text(encoding='utf8')):
        key=d['case']
        refs=' · '.join(f'<a href="controls/{key}-{s}.png">{s}</a>' for s in ['src','gen'])
        out.append(f'<tr><td>{key}</td><td>{refs}</td><td>{d["expected"]}</td><td>{d["prior"]} → {d["current"]}</td></tr>')
    out.append('</table>동명이인은 대응이 불확실해 감점을 보류했다. 레코드 삭제 실험에서는 남은 사람의 번호가 바뀌었는지만 확인한다.</section></html>')
    (root/'index.html').write_text('\n'.join(out),encoding='utf8')

if __name__=='__main__':run()
