"""Research-only visual review of proposed edges and remaining ambiguities."""
from experiments.hybrid.role_bench import root,tile,D
from experiments.hybrid.bench_hybrid import source
from html import escape
from PIL import Image,ImageDraw
import json
from pathlib import Path

# Review notes are matched to cases only after evaluation. No inference module
# reads the case list, the notes, or the truth boxes.
REVIEW={
'001 019 072':'입력 칸이 비어 있어 제목 순서를 바꾼 뒤에도 같은 정보를 입력할 수 있는지 확인할 독립 근거가 부족하다.',
'003 035':'라벨이 교환됐지만 양쪽 날짜가 같다. 값만으로는 어느 라벨의 입력인지 구분할 수 없다.',
'009':'열 제목 교환과 숫자 변경이 겹친다. 한 열은 빈칸이라 고정 증거가 약하다.',
'011 025':'확인된 선택 표시가 없는 선택지의 순서 변경이다. 동일 선택지 집합이 유지된다.',
'013':'번호가 붙은 제목 중 일부가 두 줄로 분리된다. 한정 문구의 적용 대상을 확정하지 못했다.',
'039':'선택 표시가 있는 선택지다. 체크박스와 라벨을 서로 다른 셀로 판독해 연결을 놓쳤다.',
'066 069':'변경 전후 주소가 교환됐다. 고정된 역할 안에서 값만 바뀐 경우와 소속 자체의 변경을 구분하기 어렵다.',
'067':'세로 머리글과 인감이 한 셀로 인식되어 변경 전후의 두 역할을 모두 복원하지 못했다.',
'070':'주소 값과 전후 라벨이 함께 바뀐다. 원래의 라벨과 값이 함께 이동했다면 소속은 유지될 수 있다.',
'071 074 075':'면적 수치 교환과 다음 쪽 제목 누락이 겹친다. 숫자만으로 판단하지 않으며 이어지는 표의 상위 범위는 미복원이다.',
'077 080':'날짜와 원인 라벨이 바뀌었다. 여러 줄과 셀 경계가 겹쳐 기존 입력과의 연결을 특정하지 못했다.',
'086 089':'서로 다른 소유자의 식별 번호가 교환됐다. 사람과 반복 레코드를 대응시킬 독립 근거가 부족하다.',
'087 090':'서로 다른 행의 머리글과 소유자 대응이 필요하다. 한 방향의 이동 근거만으로는 새 연결을 확정할 수 없다.'}
LABEL={'below':'머리글과 하위 셀','right':'라벨과 오른쪽 입력','secondary_label':'한글과 보조 표기',
       'option':'선택 표시와 선택지','scope':'제목의 적용 대상'}
def proof_image(e,ev):
    b=ev['binding']
    card=Image.new('RGB',(1120,270),'#f1f5f8')
    for k,s in enumerate(('src','gen')):
        ref=ev[s]
        with Image.open(source(s,e)[ref['page']-1]) as photo:
            im=photo.convert('RGB')
        draw=ImageDraw.Draw(im)
        dx,dy=b['offset'] if k else (0,0)
        areas=[]
        for color,boxes in [('#007f70',[box for row in b['anchor_boxes'] for box in row]),
                            ('#c53731',b['label_boxes'])]:
            for x,y,u,v in boxes:
                z=[x+dx,y+dy,u+dx,v+dy]
                draw.rectangle(z,outline=color,width=2)
                areas.append(z)
        x,y,u,v=[f(d) for f,d in zip((min,min,max,max),zip(*areas))]
        clip=im.crop((max(0,x-50),max(0,y-47),min(im.width,u+50),min(im.height,v+47)))
        clip.thumbnail((553,266))
        card.paste(clip,(k*560+(560-clip.width)//2,(270-clip.height)//2))
    card.save(root/(e+'.png'))

def run():
    truth={r['id']:r for r in json.loads((D/'ground_truth/v3_v7.json').read_text())['cases']}
    rows=[d for d in map(json.loads,(root/'audit.jsonl').read_text().splitlines()) if d['target']]
    notes={f'P0{i}':v for group,v in REVIEW.items() for i in group.split()}
    h=['''<!doctype html><html lang=ko><meta charset=utf-8><title>M1-B · 관계 판정 대조</title>
<style>body{font:15px/1.65 Malgun Gothic,sans-serif;background:#f2f5f7;color:#203344;max-width:1120px;margin:30px auto}section,nav{padding:12px 24px 20px;background:white;margin:16px 0;border-radius:12px}img{display:block;width:100%}a{color:#14665c}b{color:#b73530}strong{color:#007f70}small{color:#52697b}h2{font-size:19px}</style>
<h1>M1-B · 미탐 41쌍의 관계 판정</h1>
<nav>왼쪽 원본 · 오른쪽 생성본　<a href="../../work/roles41/combined.html">통합 보고서</a>
<p>자동 탐지에서는 <b>빨강이 변경된 표기</b>, <strong>초록이 고정된 연결 대상</strong>이다. 미탐 사례에는 실험 주석의 원본 위치를 파랑, 생성 위치를 빨강으로 표시했다. 미탐 설명은 이미지 검토 기록이다.</p>''']
    for value,name in [(True,'새로 탐지'),(False,'남은 미탐·유보')]:
        subset=sorted([r for r in rows if bool(r['proofs'])==value],key=lambda r:r['eid'])
        h.append(f'{name} {len(subset)}쌍　'+' '.join(f'<a href="#{r["eid"]}">{r["eid"]}</a>' for r in subset)+'<br>')
    h.append('</nav>')
    for r in sorted(rows,key=lambda v:(not v['proofs'],v['eid'])):
        e=r['eid']
        text='자동 탐지' if r['proofs'] else '미측정' if r['new']=='?' else '미탐'
        h.append(f'<section id="{e}"><h2>{e} · {escape(truth[e]["form"])} · {text}　<a href="../../work/roles41/combined.html#{e}">전체 문서 ↗</a></h2>')
        if r['proofs']:
            ev=r['proofs'][0]
            proof_image(e,ev)
            h.append(f'<p>{LABEL[ev["binding"]["edge"]]} · 원본 {ev["src"]["page"]}쪽 / 생성 {ev["gen"]["page"]}쪽</p><img loading=lazy src="{e}.png">')
        else:h.append('<p>'+escape(notes[e])+'</p>')
        for i,c in enumerate(truth[e]['changes']):
            if '1' not in c['keys']:continue
            h.append('<small>주석 · '+escape(c['desc'])+'</small><br>')
            if not r['proofs']:
                card=Image.new('RGB',(960,174),'white')
                for j,s in enumerate(('src','gen')):card.paste(tile(e,s,c[s]),(482*j,0))
                card.save(root/f'{e}-{i}.png')
                h.append(f'<img loading=lazy src="{e}-{i}.png">')
        h.append('</section>')
    (root/'index.html').write_text(''.join(h)+'</html>',encoding='utf8')
if __name__=='__main__':run()
