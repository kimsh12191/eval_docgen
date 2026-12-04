"""Render controlled variants of the actual building register's first two rows."""
import json, sys, os
from pathlib import Path
from html import escape
from bs4 import BeautifulSoup
from PIL import Image
from playwright.sync_api import sync_playwright

R=Path(__file__).resolve().parent
BASE=R.parent/'real_html_v3'
REPO=BASE.parents[3]
sys.path[:0]=[str(REPO/'skills/docgen-m2-local/scripts'),str(REPO/'skills/docgen-m3-global/scripts')]
from m2_edge_alignment import read_boundary, compare_boundary, structure_verdict
from m3_block_review import review

def load(p): return json.loads(p.read_text(encoding='utf-8-sig'))
def measure(path):
    h=Image.open(path).height
    return read_boundary(path,[(3,h//2-2),(h//2+3,h-3)],(59,79))

def grid(lines):
    boundaries=sorted(set().union(*lines))
    cells=[[str((r,sum(e<=v for e in row)-1)) for v in boundaries[:-1]] for r,row in enumerate(lines)]
    return {'grid':cells,'x_edges':boundaries,'y_edges':[0,1,2]}

source=(BASE/'native_dom/building_register/baseline.html').read_text(encoding='utf8')
states=[('source',4,False),('copy',4,False),('align',0,False),('reverse',-4,False),('split',4,True),('repeat',4,False)]
with sync_playwright() as pw:
    executable=next((Path.home()/'AppData/Local/ms-playwright').glob('chromium_headless_shell-*/chrome-headless-shell-win64/chrome-headless-shell.exe'))
    browser=pw.chromium.launch(executable_path=str(executable))
    for name,delta,split in states:
        soup=BeautifulSoup(source,'html.parser')
        table=soup.select_one('[data-tid=t1]')
        cols=table.select('col')
        cols[0]['style']=f'width:{68+delta}px'
        cols[1]['style']=f'width:{220-delta}px'
        if split:
            cols[-1]['style']='width:340px'
            cols[-1].insert_after(soup.new_tag('col',style='width:147px'))
            table.select_one('tr').append(soup.new_tag('td'))
        html=R/(name+'.html')
        html.write_text(str(soup),encoding='utf8')
        page=browser.new_page(viewport={'width':1280,'height':920},device_scale_factor=1)
        page.goto(html.as_uri());page.evaluate('document.fonts.ready')
        a,b=[page.locator(f'[data-tid=t{i}]').bounding_box() for i in (0,1)]
        page.screenshot(path=str(R/(name+'.png')),clip={'x':a['x'],'y':a['y'],'width':a['width'],'height':b['y']+b['height']-a['y']})
        page.close()
    browser.close()
reads={name:measure(R/(name+'.png')) for name,_,_ in states}
ref=reads['source']
noise=abs(reads['repeat']['offset_fraction']-ref['offset_fraction'])
rows=[]
for name,_,_ in states[1:-1]:
    candidate=reads[name]
    topology=structure_verdict(grid(ref['lines']),grid(candidate['lines']))
    rows.append({'case':name,'structure_exact':topology['structure_exact_match'],'structure_score':topology['structure_score'],
                 'events':topology['event_counts'],'offset_px':candidate['offset_px'],**compare_boundary(ref,candidate,noise)})
assert [r['structure_exact'] for r in rows]==[True,True,True,False], rows
assert [r['alignment'] for r in rows]==['within_repeat_bound','changed','changed','within_repeat_bound'],rows
assert rows[-1]['events']['split_groups']==1
rev=BASE/'metric_revision_v4'
cases=load(rev/'results/main_cases.json')['rows']
reviews={}
for case in cases:
    reads3=[]
    for bid in case['m3_blind_ids']:
        p=rev/'reads_replacement'/(bid+'.json')
        reads3.append(load(p if p.exists() else rev/'reads'/(bid+'.json')))
    reviews[case['id']]=review(*reads3)
(R/'results.json').write_text(json.dumps({'reference':'4px offset introduced into real form HTML','reads':reads,'repeat_bound_fraction':noise,'rows':rows,'m3':reviews},ensure_ascii=False,indent=2),encoding='utf8')
titles=['어긋남 재현','경계를 일직선으로 정렬','어긋남 방향 반전','오른쪽 주소 셀 하나 분할']
body=['<meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>표 경계 재현 실험</title><style>body{max-width:1100px;margin:auto;padding:22px;font:16px/1.6 Malgun Gothic,sans-serif;color:#203643}img{width:100%;display:block;margin:10px 0}section{border-top:1px solid #ccc;margin:24px 0}a{color:#156092}p{max-width:90ch}</style><h1>원본의 어긋난 경계를 재현하는가?</h1><p>건축물대장 상단 두 행에서 ‘대지위치’ 오른쪽 선을 윗행 ‘고유번호’의 오른쪽 선보다 4px 오른쪽에 둔 통제 원본이다. 각 행에서 세로선이 이어진 픽셀 열을 읽었다. 아래 이미지를 누르면 실제 크기로 열린다.</p><b>비교 원본</b><a href="source.png"><img src="source.png"></a>']
for title,row in zip(titles,rows):
    name=row['case']; structure='일치' if row['structure_exact'] else '불일치 · 분할 1곳'
    body.append(f'<section><h2>{title}</h2><p><b>구조 {structure}</b> ({row["structure_score"]:.3f})　·　아랫선 위치 {row["offset_px"]:+g}px　·　원본 대비 정렬 오차 <b>{row["error_reference_px"]:.1f}px</b></p><a href="{name}.png"><img src="{name}.png"></a></section>')
body.append('<p>같은 HTML을 같은 Chromium 환경에서 다시 렌더한 반복 오차는 0px였다. 이 실험은 지정한 두 행·한 경계의 수직선 검사다. 스캔 잡음, 다른 해상도, 표 자동 탐색의 허용 오차는 별도 검증이 필요하다.</p><h2>M3 · 위치를 확인한 블록과 비교 범위</h2>')
for case in cases:
    doc=reviews[case['id']]; value=doc['strict_document_score']; coverage=' / '.join(f'{p["matched_count"]}개 대응 (원본 {p["reference_count"]}, 후보 {p["candidate_count"]})' for p in doc['pages'])
    body.append(f'<details><summary>{escape(case["id"])} · 전체 {round(value,3) if value is not None else "미측정"} · {coverage}</summary>')
    for page in doc['pages']:
        for b in page['matched_blocks']:
            body.append(f'<p>{escape(b["identity"])}　위치 IoU {b["score"]:.3f}</p>')
    body.append('</details>')
(R/'report.html').write_text(''.join(body),encoding='utf8')
print(rows)
