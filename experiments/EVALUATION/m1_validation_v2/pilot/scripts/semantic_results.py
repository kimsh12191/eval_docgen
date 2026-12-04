"""스킬이 계산한 시맨틱 점수(요소 E, 관계 R)만으로 상황별 결과를 정리한다.
python scripts/semantic_results.py → results/semantic_scores.json, semantic_report.html
- E(요소 점수) = 확인된 필수 필드 중 이미지에 있는 비율 = correct / (correct + missing)
- R(관계 점수) = 확인된 관계 규칙 중 맞는 비율 = correct / (correct + wrong + missing_field)
- 확인 못 함(unknown) 은 점수에서 빼고, 비율로 따로 적는다.
- 높음 = E = 1 이고 R = 1. 낮음 = E < 1 또는 R < 1.
라벨 일치 검사와 라벨 결함(L)은 시맨틱 점수가 아니므로 넣지 않는다.
"""
import json
from collections import defaultdict
from html import escape as esc
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXP = HERE.parent
import sys
sys.path.insert(0, str(HERE))
from spec import DEFECTS

rows = json.loads((EXP / 'results/rows.json').read_text(encoding='utf-8'))
manifest = {(m['form'], m['variant']): m for m in map(json.loads, (EXP / 'manifest.jsonl').read_text(encoding='utf-8').splitlines())}


def title(form):
    import re
    h = (EXP / 'candidates' / form / 'C0' / 'candidate.html').read_text(encoding='utf-8')
    m = re.search(r'<title>(.*?)</title>', h, re.S)
    return (m.group(1).strip() if m else form)


def scores(m):
    pf = list(m['semantic_elements']['per_fact'].values())
    ec, em, eu = pf.count('correct'), pf.count('missing'), pf.count('unknown')
    pr = [x['state'] for x in m['semantic_relations']['per_relation']]
    rc, ru = pr.count('correct'), pr.count('unknown')
    rbad = len(pr) - rc - ru
    E = ec / (ec + em) if ec + em else None
    R = rc / (rc + rbad) if rc + rbad else None
    unk = (eu + ru) / (len(pf) + len(pr)) if pf or pr else 0
    return {'E': E, 'R': R, 'E_missing': em, 'R_wrong': rbad, 'unknown_share': unk,
            'E_n': len(pf), 'R_n': len(pr)}


out = []
for r in rows:
    if 'error' in r or r['quadrant'] not in ('Q1', 'Q2', 'Q3', 'Q4'):
        continue
    p = EXP / 'results/m1' / f"{r['form']}_{r['cond'].replace('+', '_')}_{r['bid']}.json"
    s = scores(json.loads(p.read_text(encoding='utf-8')))
    low = (s['E'] is not None and s['E'] < 1) or (s['R'] is not None and s['R'] < 1)
    out.append({'quad': r['quadrant'], 'form': r['form'], 'slot': r['slot'], 'defect': r['defect'],
                'support': r['support'], 'model': r['model'], 'bid': r['bid'], **s,
                'level': '낮음' if low else '높음'})
(EXP / 'results/semantic_scores.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')

TITLE = {f: title(f) for f in {x['form'] for x in out}}
mean = lambda xs: sum(xs) / len(xs) if xs else None
f2 = lambda x: '–' if x is None else f'{x:.2f}'
pct = lambda a, b: f'{a}/{b}' if b else '–'
EXPECT = {'Q1': '높음', 'Q2': '높음', 'Q3': '낮음', 'Q4': '낮음'}
QN = {'Q1': '겉모습 같음 · 의미 같음', 'Q2': '겉모습 다름 · 의미 같음', 'Q3': '겉모습 같음 · 의미 결함', 'Q4': '겉모습 다름 · 의미 결함'}
SLOTN = {'C0': '원본 서식 그대로(값만 다름)', 'V1': '글꼴·색 변경', 'V4': '카드형 재배치'}


def summary_row(label, xs, expect):
    n = len(xs)
    hi = sum(x['level'] == '높음' for x in xs)
    lo = n - hi
    ok = hi if expect == '높음' else lo
    Es = [x['E'] for x in xs if x['E'] is not None]; Rs = [x['R'] for x in xs if x['R'] is not None]
    return (f'<tr><td>{label}</td><td>{expect}이어야 함</td><td>{n}</td><td>{f2(mean(Es))} <span class="small">(최소 {f2(min(Es) if Es else None)})</span></td>'
            f'<td>{f2(mean(Rs))} <span class="small">(최소 {f2(min(Rs) if Rs else None)})</span></td>'
            f'<td>{hi}</td><td>{lo}</td><td><b class="{"good" if ok == n else "bad" if ok < n / 2 else "warn"}">{ok}/{n}</b></td>'
            f'<td>{f2(mean([x["unknown_share"] for x in xs]))}</td></tr>')


def strip(xs, key):
    """0~1 점 그래프(SVG). 기대 높음은 초록 영역 1.0."""
    w, h = 520, 26
    dots = ''.join(f'<circle cx="{10 + x[key] * (w - 20):.1f}" cy="{13 + ((i * 7) % 11) - 5}" r="4.5" class="{"lo" if x["level"] == "낮음" else "hi"}"><title>{esc(TITLE[x["form"]])} {esc(x["slot"])} {esc(x["model"])}: {key}={x[key]:.2f}</title></circle>'
                   for i, x in enumerate(xs) if x[key] is not None)
    return (f'<svg viewBox="0 0 {w} {h}" class="strip"><line x1="10" x2="{w - 10}" y1="13" y2="13" class="axis"/>'
            f'<text x="10" y="25">0</text><text x="{w - 18}" y="25">1</text>{dots}</svg>')


H = []
H.append('<h2>1. 상황별 결과</h2><p class="small">한 줄이 한 상황입니다. "높음"은 요소 점수와 관계 점수가 모두 1.0인 경우, "낮음"은 둘 중 하나라도 1.0 아래인 경우입니다.</p>')
H.append('<div class="table-wrap"><table><thead><tr><th>상황</th><th>기대</th><th>건수</th><th>요소 점수 E 평균</th><th>관계 점수 R 평균</th><th>높게 나옴</th><th>낮게 나옴</th><th>기대대로</th><th>확인 못 한 비율 평균</th></tr></thead><tbody>')
for q in ('Q1', 'Q2', 'Q3', 'Q4'):
    xs = [x for x in out if x['quad'] == q]
    H.append(summary_row(f'<b>{q}</b> {QN[q]}', xs, EXPECT[q]))
H.append('</tbody></table></div>')

H.append('<h2>2. 점수 분포</h2><p class="small">점 하나가 문서 하나입니다. 초록 = 높음(E=1, R=1), 빨강 = 낮음. 점에 마우스를 올리면 서식과 변형이 보입니다.</p><div class="table-wrap"><table><thead><tr><th>상황</th><th>요소 점수 E</th><th>관계 점수 R</th></tr></thead><tbody>')
for q in ('Q1', 'Q2', 'Q3', 'Q4'):
    xs = [x for x in out if x['quad'] == q]
    H.append(f'<tr><td><b>{q}</b><br><span class="small">{QN[q]} · 기대 {EXPECT[q]}</span></td><td>{strip(xs, "E")}</td><td>{strip(xs, "R")}</td></tr>')
H.append('</tbody></table></div>')

H.append('<h2>3. 의미가 같은 문서 (Q1·Q2) — 변형별</h2><div class="table-wrap"><table><thead><tr><th>상황</th><th>기대</th><th>건수</th><th>요소 점수 E 평균</th><th>관계 점수 R 평균</th><th>높게 나옴</th><th>낮게 나옴</th><th>기대대로</th><th>확인 못 한 비율 평균</th></tr></thead><tbody>')
for q, s in (('Q1', 'C0'), ('Q2', 'V1'), ('Q2', 'V4')):
    xs = [x for x in out if x['quad'] == q and x['slot'] == s]
    H.append(summary_row(f'{q} · {SLOTN[s]}', xs, '높음'))
H.append('</tbody></table></div>')

H.append('<h2>4. 의미 결함 문서 (Q3·Q4) — 결함 유형별</h2><p class="small">지원 수준은 실험 전에 정한 값입니다(지원: 잡아야 함, 부분: 일부만, 미지원: 못 잡을 것으로 예상). 칸 안 숫자는 "낮게 나온 건수 / 전체".</p>')
H.append('<div class="table-wrap"><table><thead><tr><th>유형</th><th>결함</th><th>사전 지원 수준</th><th>Q3 낮게 나옴</th><th>Q4 낮게 나옴</th><th>E 평균</th><th>R 평균</th></tr></thead><tbody>')
order = {'지원': 0, '부분': 1, '미지원': 2}
for d in sorted(DEFECTS, key=lambda d: (order[DEFECTS[d]['support']], d)):
    x3 = [x for x in out if x['quad'] == 'Q3' and x['defect'] == d]
    x4 = [x for x in out if x['quad'] == 'Q4' and x['defect'] == d]
    xs = x3 + x4
    if not xs:
        H.append(f'<tr><td>{d}</td><td>{esc(DEFECTS[d]["name"])}</td><td>{DEFECTS[d]["support"]}</td><td colspan="4" class="small">측정 못 함(해당 서식 정렬 미완료)</td></tr>')
        continue
    lo = lambda ys: pct(sum(y['level'] == '낮음' for y in ys), len(ys))
    H.append(f'<tr><td><b>{d}</b></td><td>{esc(DEFECTS[d]["name"])}</td><td>{DEFECTS[d]["support"]}</td><td>{lo(x3)}</td><td>{lo(x4)}</td>'
             f'<td>{f2(mean([y["E"] for y in xs if y["E"] is not None]))}</td><td>{f2(mean([y["R"] for y in xs if y["R"] is not None]))}</td></tr>')
H.append('</tbody></table></div>')
sup = [x for x in out if x['quad'] in ('Q3', 'Q4')]
H.append('<div class="table-wrap" style="margin-top:14px"><table><thead><tr><th>사전 지원 수준</th><th>결함 문서 수</th><th>낮게 나옴</th></tr></thead><tbody>')
for s in ('지원', '부분', '미지원'):
    ys = [x for x in sup if x['support'] == s]
    H.append(f'<tr><td>{s}</td><td>{len(ys)}</td><td><b>{sum(y["level"] == "낮음" for y in ys)}/{len(ys)}</b></td></tr>')
H.append('</tbody></table></div>')

H.append('<h2>5. 문서별 전체 목록</h2><details><summary>펼치기 (문서 {} 건)</summary><div class="table-wrap"><table><thead><tr><th>상황</th><th>서식</th><th>변형</th><th>판독 모델</th><th>E</th><th>R</th><th>빠진 필드 수</th><th>틀린 관계 수</th><th>확인 못 한 비율</th><th>결과</th><th>이미지</th></tr></thead><tbody>'.format(len(out)))
for x in sorted(out, key=lambda x: (x['quad'], x['defect'] or '', x['form'], x['model'])):
    exp = EXPECT[x['quad']]
    cls = 'good' if x['level'] == exp else 'bad'
    var = SLOTN.get(x['slot'], x['slot']) + (f' · {esc(DEFECTS[x["defect"]]["name"])}' if x['defect'] else '')
    img = f"candidates/{x['form']}/{x['slot'].replace('+', '_')}/"
    pngs = sorted((EXP / img).glob('candidate*.png'))
    H.append(f'<tr><td>{x["quad"]}</td><td>{esc(TITLE[x["form"]])}</td><td>{var}</td><td>{x["model"]}</td><td>{f2(x["E"])}</td><td>{f2(x["R"])}</td>'
             f'<td>{x["E_missing"]}</td><td>{x["R_wrong"]}</td><td>{f2(x["unknown_share"])}</td><td><b class="{cls}">{x["level"]}</b></td>'
             f'<td>{" ".join(f"<a href=\"{img}{p.name}\">{i + 1}쪽</a>" for i, p in enumerate(pngs))}</td></tr>')
H.append('</tbody></table></div></details>')

CSS = """:root{--ink:#183047;--muted:#5c7182;--line:#d8e2e9;--blue:#1565ac;--ok:#137b65;--warn:#a45a0a;--bad:#b3261e;--bg:#f4f7f9}*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.65 system-ui,'Malgun Gothic',sans-serif}main{max-width:1180px;margin:auto;padding:36px 24px 80px}h1{font-size:30px;line-height:1.3;margin:8px 0 16px}h2{font-size:22px;margin:40px 0 10px}.lead{color:var(--muted);max-width:960px}.eyebrow{font-size:13px;font-weight:750;color:var(--blue)}.small{font-size:13px;color:var(--muted)}.card{background:#fff;border:1px solid var(--line);border-radius:12px;padding:18px 22px;margin:16px 0}.table-wrap{overflow:auto;background:#fff;border:1px solid var(--line);border-radius:10px}table{width:100%;border-collapse:collapse;font-size:14px}th,td{text-align:left;padding:8px 10px;border-bottom:1px solid var(--line);vertical-align:middle}th{background:#eef3f7;white-space:nowrap}.good{color:var(--ok)}.bad{color:var(--bad)}.warn{color:var(--warn)}svg.strip{width:100%;min-width:300px;height:34px}svg .axis{stroke:#c9d5de;stroke-width:2}svg text{font:10px system-ui;fill:#8597a5}svg circle.hi{fill:var(--ok);opacity:.75}svg circle.lo{fill:var(--bad);opacity:.8}summary{cursor:pointer;font-weight:650;margin:8px 0}a{color:var(--blue)}"""

page = f"""<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>M1 시맨틱 점수 — 상황별 결과</title><style>{CSS}</style><main>
<div class="eyebrow">M1 시맨틱 지표 검증 · 파일럿 · 스킬 전체 동작(판독 → 정렬 → 계산) 결과</div>
<h1>의미가 같으면 높고, 의미가 깨지면 낮게 나오는가</h1>
<p class="lead">서식 {len(TITLE)}개로 문서 {len(out)}건을 만들어 M1 스킬로 계산했습니다. 시맨틱 점수 두 개만 봅니다.</p>
<div class="card"><b>점수 정의</b><ul>
<li><b>요소 점수 E</b> = 필수 필드 중 이미지에 있는 비율 (원본에 있어야 할 필드가 다 있나)</li>
<li><b>관계 점수 R</b> = 관계 규칙 중 맞는 비율 (각 필드가 맞는 역할·레코드에 붙어 있나)</li>
<li>판독기가 확인하지 못한 항목은 점수 계산에서 빼고 "확인 못 한 비율"로 따로 적었습니다.</li>
<li><b>높음</b> = E와 R이 모두 1.0 · <b>낮음</b> = 둘 중 하나라도 1.0 미만</li></ul>
<b>실험 설계</b><ul>
<li><b>Q1</b> 원본과 같은 서식(값만 다름) · <b>Q2</b> 같은 내용을 글꼴·색만 바꾸거나 카드형으로 재배치 → 의미가 같으니 <b>높아야</b> 합니다.</li>
<li><b>Q3</b> 겉모습은 같고 의미 관계에 결함(누락·역할 교환·값 섞임·병합 등 19종) · <b>Q4</b> 카드형으로 재배치한 뒤 결함 → <b>낮아야</b> 합니다.</li>
<li>판독은 문서당 1회(Q1만 opus·sonnet·haiku 3회)라서, 결과는 방향을 보는 신호입니다.</li></ul></div>
{''.join(H)}
<p class="small" style="margin-top:30px">생성: scripts/semantic_results.py · 원자료: results/m1/*.json · 문서별 점수: results/semantic_scores.json · 법인 등기사항전부증명서는 정렬이 끝나지 않아 빠졌습니다.</p>
</main></html>"""
(EXP / 'semantic_report.html').write_text(page, encoding='utf-8')

for q in ('Q1', 'Q2', 'Q3', 'Q4'):
    xs = [x for x in out if x['quad'] == q]
    print(q, len(xs), 'high', sum(x['level'] == '높음' for x in xs), 'E', f2(mean([x['E'] for x in xs if x['E'] is not None])), 'R', f2(mean([x['R'] for x in xs if x['R'] is not None])))
for s in ('지원', '부분', '미지원'):
    ys = [x for x in sup if x['support'] == s]
    print(s, sum(y['level'] == '낮음' for y in ys), '/', len(ys))
