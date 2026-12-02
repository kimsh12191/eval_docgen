"""Build a review HTML from M6 reads/results. Links to pinned source images (online)."""
import json, html
from pathlib import Path
P=Path(__file__).resolve().parent
D=json.loads((P/'reads.json').read_text()); R=json.loads((P/'results.json').read_text())
source='b5d6314da5629cc3541b989d7cb1b24a2e965a28'
raw=f'https://raw.githubusercontent.com/kimsh12191/eval_docgen/{source}/expA/data_v9'
blob=f'https://github.com/kimsh12191/eval_docgen/blob/{source}/expA/data_v9'
names={"gov_tax_cert":"납세증명서","gov_building":"건축물대장","gov_withholding":"원천징수영수증","hana_pension":"퇴직연금","hana_safebox":"대여금고","hana_remittance":"외화송금"}
colors={"heading":"#cb8c32","table":"#4178c0","text":"#37946c","graphic":"#9b6ebc"}
notes={"gov_building":"표 전체 폭과 높이, 상하 배치가 대체로 보존됨.","gov_tax_cert":"전체 표 배치가 유사함. 담당자 영역 및 직인·텍스트 크기의 차이가 있음.","gov_withholding":"상단 헤더가 커지면서 표 전체가 아래로 밀리거나 하단 영역 위치가 달라짐. 내부 열 구성 차이는 M4에서 확인.","hana_pension":"Haiku는 기본정보 표가 크게 늘어나고 하단 소비자 확인 표가 빠짐. Opus는 여러 영역이 아래로 이동함.","hana_safebox":"Opus의 잘린 표도 대략적인 배치가 비슷해 M6는 높음. 내부 결함은 M4에서 별도 감점.","hana_remittance":"주요 표와 약관의 위치·크기가 비슷한 경우 높은 M6. 겹치는 글자나 값은 M6만으로 검출할 수 없음."}
def fmt(x):return '—' if x is None else f'{x:.3f}'
def mask(f,m):
 p=D[f][m]['pages'][0];h=100*p['height']/p['width'];rect=[]
 for r in p['regions']:
  x,y,X,Y=r['bbox'];rect.append(f'<rect x="{x:.3f}" y="{y*h/100:.3f}" width="{X-x:.3f}" height="{(Y-y)*h/100:.3f}" fill="{colors[r["type"]]}" fill-opacity=".42" stroke="{colors[r["type"]]}" stroke-width=".35"/>')
 return f'<svg viewBox="0 0 100 {h:.3f}" role="img" aria-label="Region mask"><rect width="100" height="{h:.3f}" fill="white"/>{"".join(rect)}</svg>'
def panel(f,m):
 return f'<div><h3>{"원본" if m=="example" else m[4:].title()}</h3><div class="subpair"><figure><figcaption>실제 이미지</figcaption><a href="{raw}/{f}/{m}_x1.png"><img loading="lazy" src="{raw}/{f}/{m}_x1.png" alt="{names[f]} {m}"></a></figure><figure><figcaption>영역 마스크</figcaption>{mask(f,m)}</figure></div></div>'
rows=[];sections=[]
for r in sorted(R,key=lambda r:-r['score']):
 f,m=r['form'],r['model'];i=f+'-'+m;title=names[f]+' · '+m[4:].title();types=r['pages'][0]['types'];rows.append(f'<tr><td><a href="#{i}">{title}</a></td><td><b>{fmt(r["score"])}</b></td>'+''.join(f'<td>{fmt(types[k]["score"])}</td>' for k in colors)+'</tr>')
 sections.append(f'<article id="{i}"><h2>{title} <span>{fmt(r["score"])}</span></h2><p>{notes[f]}</p><div class="pair">{panel(f,"example")}{panel(f,m)}</div><p><a href="{blob}/{f}/{m}.html">기존 생성 HTML</a></p><table><tr><th>유형</th><th>원본 면적</th><th>생성 면적</th><th>IoU</th></tr>'+''.join(f'<tr><td>{k}</td><td>{types[k]["reference_area"]/100:.1f}%</td><td>{types[k]["candidate_area"]/100:.1f}%</td><td>{fmt(types[k]["score"])}</td></tr>' for k in colors)+'</table></article>')
css='*{box-sizing:border-box}body{margin:0;background:#f3f5f8;color:#172334;font:15px/1.6 system-ui,sans-serif}main{max-width:1450px;margin:auto;padding:24px}section,article{background:white;padding:20px;margin:20px 0;border:1px solid #d5dce5;border-radius:8px}table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}th,td{padding:8px;border-bottom:1px solid #d6dce5;text-align:left}th{background:#edf2f7}a{color:#23558d}h2 span{float:right}.pair,.subpair{display:grid;grid-template-columns:1fr 1fr;gap:12px}figure{margin:0;min-width:0}img,svg{width:100%;height:auto;border:1px solid #c8d0dc}figcaption{font-size:12px;color:#64748b}h3{margin:0 0 5px}.legend{display:flex;gap:12px;flex-wrap:wrap}@media(max-width:800px){main{padding:8px}article,section{padding:8px}.pair{grid-template-columns:1fr}td,th{font-size:12px;padding:4px}}'
legend=''.join(f'<span><b style="color:{v}">■</b> {k}</span>' for k,v in colors.items())
page=f'<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>M6 전체 구조 재현도</title><style>{css}</style></head><body><main><h1>M6 전체 구조 재현도 — 실물 서식 v9</h1><p>6종 원본, 18개 기존 생성 렌더. GPT 단회 비블라인드 육안 판독의 대략적인 좌표. 독립 반복 판독·사람 검증 미완료. 이미지에는 인터넷 연결이 필요하다.</p><section><h2>점수순 비교</h2><table><tr><th>문서</th><th>M6</th><th>heading</th><th>table</th><th>text</th><th>graphic</th></tr>{"".join(rows)}</table><p>큰 표가 면적 가중 점수를 지배한다. 같은 유형의 위치 교환은 검출되지 않을 수 있다. 표 내부·겹침·값 정확성은 M6의 평가 대상이 아니다.</p><div class="legend">{legend}</div></section>{"".join(sections)}<p>source commit {source} · validated=false</p></main></body></html>'
(P/'index.html').write_text(page,encoding='utf-8')
