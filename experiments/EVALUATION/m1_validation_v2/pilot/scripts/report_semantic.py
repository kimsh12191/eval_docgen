"""M1 시맨틱 점수 보고서(semantic_report.html). m2_3_validation_v2/report.html 과 같은 구성.
python scripts/semantic_results.py && python scripts/report_semantic.py
표와 사례는 모두 HTML 로 미리 그린다(스크립트 없이 보임). 필터 버튼만 스크립트를 쓴다.
"""
import json, re, sys
from html import escape as esc
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXP = HERE.parent
sys.path.insert(0, str(HERE))
from spec import DEFECTS

out = json.loads((EXP / 'results/semantic_scores.json').read_text(encoding='utf-8'))
manifest = {(m['form'], m['variant']): m for m in map(json.loads, (EXP / 'manifest.jsonl').read_text(encoding='utf-8').splitlines())}


def title(form):
    h = (EXP / 'candidates' / form / 'C0' / 'candidate.html').read_text(encoding='utf-8')
    m = re.search(r'<title>(.*?)</title>', h, re.S)
    return (m.group(1).strip() if m else form)


TITLE = {f: title(f) for f in {x['form'] for x in out}}
EXPECT = {'Q1': '높음', 'Q2': '높음', 'Q3': '낮음', 'Q4': '낮음'}
QN = {'Q1': '겉모습 같음 · 의미 같음', 'Q2': '겉모습 다름 · 의미 같음', 'Q3': '겉모습 같음 · 의미 결함', 'Q4': '겉모습 다름 · 의미 결함'}
SLOTN = {'C0': '원본 서식 그대로(값만 다름)', 'V1': '글꼴·색 변경', 'V4': '카드형 재배치'}
mean = lambda xs: sum(xs) / len(xs) if xs else None
f2 = lambda x: '–' if x is None else f'{x:.2f}'
for x in out:
    x['ok'] = x['level'] == EXPECT[x['quad']]
    x['id'] = f"{x['form']}-{x['slot']}-{x['model']}".replace('+', '_')


def pngs(form, slot):
    d = EXP / 'candidates' / form / slot.replace('+', '_')
    return [str(p.relative_to(EXP)).replace('\\', '/') for p in sorted(d.glob('candidate*.png'))]


def variant(x):
    if x['defect']:
        pre = '카드형 재배치 + ' if x['slot'].startswith('V4+') else ''
        return f"{pre}{x['defect']} {DEFECTS[x['defect']]['name']}"
    return SLOTN[x['slot']]


def pair(x):
    ref, cand = pngs(x['form'], 'C0'), pngs(x['form'], x['slot'])
    fig = lambda cap, ps: f'<figure><figcaption>{cap}</figcaption>' + ''.join(f'<a href="{p}"><img loading="lazy" src="{p}" alt="{esc(cap)}"></a>' for p in ps[:1]) + (f'<span class="small">전체 {len(ps)}쪽: ' + ' · '.join(f'<a href="{p}">{i + 1}쪽</a>' for i, p in enumerate(ps)) + '</span>' if len(ps) > 1 else '') + '</figure>'
    return f'<div class="pair">{fig("기준: 같은 서식 원본 그대로(C0)", ref)}{fig("이 문서: " + esc(variant(x)), cand)}</div>'


def scoreline(x):
    exp = EXPECT[x['quad']]
    return (f'<div class="row-compare"><div class="metric"><strong>{f2(x["E"])}</strong><span>요소 점수 E · 빠진 필드 {x["E_missing"]}개</span></div>'
            f'<div class="metric"><strong>{f2(x["R"])}</strong><span>관계 점수 R · 틀린 관계 {x["R_wrong"]}개</span></div>'
            f'<div class="metric"><strong class="{"ok" if x["ok"] else "warn"}">{x["level"]}</strong><span>결과 (기대: {exp})</span></div>'
            f'<div class="metric"><strong>{f2(x["unknown_share"])}</strong><span>판독기가 확인 못 한 비율</span></div></div>')


def ops_text(x):
    m = manifest.get((x['form'], x['slot']), {})
    o = [op for op in m.get('ops', []) if op[0] not in ('v1', 'v4')]
    return f'<p class="small">조작: <code>{esc(json.dumps(o, ensure_ascii=False))}</code></p>' if o else ''


def pick(cond):
    xs = [x for x in out if cond(x)]
    xs.sort(key=lambda x: ({'sonnet': 0, 'opus': 1, 'haiku': 2}[x['model']], x['form']))
    return xs[0] if xs else None


def showcase(x, head, body):
    return (f'<div class="card"><span class="source-tag">{x["quad"]} · {QN[x["quad"]]}</span><h3>{head}</h3>'
            f'<p class="case-meta">{esc(TITLE[x["form"]])} · {esc(variant(x))} · 판독 {x["model"]}</p>{scoreline(x)}<p>{body}</p>{ops_text(x)}{pair(x)}</div>')


good = [
    (lambda x: x['quad'] == 'Q2' and x['slot'] == 'V4' and x['ok'] and x['form'] == 'building_register',
     '겉모습을 완전히 바꿔도 점수가 1.0으로 유지됩니다.',
     '표 서식을 카드형으로 재배치했습니다. 필드와 소속 관계는 그대로이므로 요소·관계 점수가 모두 1.0입니다. Q2의 18건 중 17건이 이렇게 나왔습니다.'),
    (lambda x: x['quad'] == 'Q3' and x['defect'] == 'A1',
     '필수 필드를 통째로 지우면 요소 점수가 떨어집니다.',
     '캡션과 값을 함께 지웠습니다. 요소 점수가 1.0 아래로 내려갔습니다. A1은 Q3·Q4 6건 모두 낮게 나왔습니다.'),
    (lambda x: x['quad'] == 'Q3' and x['defect'] == 'B8',
     '두 역할의 제목을 맞바꾸면 관계 점수가 떨어집니다.',
     '"근저당권설정자"와 "채무자" 제목을 교환했습니다. 값은 그대로지만 소속 역할이 뒤바뀌어 관계 점수가 내려갔습니다. B8은 4건 모두 낮게 나왔습니다.'),
    (lambda x: x['quad'] == 'Q4' and x['defect'] == 'B8',
     '재배치한 뒤 역할을 바꿔도 잡습니다.',
     '겉모습 변화와 의미 결함이 겹쳐도 관계 점수가 내려갔습니다.'),
]
bad = [
    (lambda x: x['quad'] == 'Q3' and x['defect'] == 'B11',
     '두 레코드의 값을 맞바꿔도 점수가 1.0입니다.',
     '같은 표의 두 행에서 값을 교환했습니다. 필드와 행 구조는 그대로라 요소·관계 점수가 변하지 않았습니다. B11은 4건 모두 높게 나왔습니다.'),
    (lambda x: x['quad'] == 'Q3' and x['defect'] == 'B9',
     '캡션과 값이 한 칸씩 밀려도 점수가 1.0입니다.',
     '같은 줄의 값 세 개를 한 칸씩 돌렸습니다. 캡션과 값의 짝이 틀어졌지만 요소·관계 점수는 그대로입니다.'),
    (lambda x: x['quad'] == 'Q3' and x['defect'] == 'A6a',
     '반복 레코드 하나가 화면에서 빠져도 점수가 1.0입니다.',
     '표의 한 행을 렌더에서 지웠습니다(학습 라벨에는 남아 있음). 반복 필드는 "있는가"만 보기 때문에 요소 점수가 떨어지지 않았습니다.'),
    (lambda x: x['quad'] == 'Q2' and not x['ok'],
     '의미가 같은데 낮게 나온 문서가 1건 있습니다.',
     '카드형 재배치(V4) 문서입니다. 필드 1개가 빠진 것으로, 관계 2개가 틀린 것으로 계산되었습니다.'),
]
GOOD = ''.join(showcase(x, h, b) for c, h, b in good if (x := pick(c)))
BAD = ''.join(showcase(x, h, b) for c, h, b in bad if (x := pick(c)))


def qrow(label, xs, expect):
    n = len(xs); ok = sum(x['ok'] for x in xs)
    Es = [x['E'] for x in xs if x['E'] is not None]; Rs = [x['R'] for x in xs if x['R'] is not None]
    return (f'<tr><td>{label}</td><td>{expect}</td><td>{n}</td><td>{f2(mean(Es))} <span class="small">최소 {f2(min(Es))}</span></td>'
            f'<td>{f2(mean(Rs))} <span class="small">최소 {f2(min(Rs))}</span></td><td><b class="{"ok" if ok == n else "warn"}">{ok}/{n}</b></td></tr>')


TQ = ''.join(qrow(f'<b>{q}</b> {QN[q]}', [x for x in out if x['quad'] == q], EXPECT[q]) for q in ('Q1', 'Q2', 'Q3', 'Q4'))
TQ += ''.join(qrow(f'<span class="small">└</span> {q} · {SLOTN[s]}', [x for x in out if x['quad'] == q and x['slot'] == s], '높음') for q, s in (('Q1', 'C0'), ('Q2', 'V1'), ('Q2', 'V4')))

order = {'지원': 0, '부분': 1, '미지원': 2}
TD = ''
for d in sorted(DEFECTS, key=lambda d: (order[DEFECTS[d]['support']], d)):
    xs = [x for x in out if x['defect'] == d]
    def cell(q):
        ys = [y for y in xs if y['quad'] == q]
        return f'{sum(y["level"] == "낮음" for y in ys)}/{len(ys)}' if ys else '–'
    if not xs:
        TD += f'<tr><td>{d}</td><td>{esc(DEFECTS[d]["name"])}</td><td>{DEFECTS[d]["support"]}</td><td colspan="4" class="small">측정 못 함(법인 등기사항전부증명서 정렬 미완료)</td></tr>'
        continue
    lo = sum(y['level'] == '낮음' for y in xs)
    TD += (f'<tr><td><b>{d}</b></td><td>{esc(DEFECTS[d]["name"])}</td><td>{DEFECTS[d]["support"]}</td><td>{cell("Q3")}</td><td>{cell("Q4")}</td>'
           f'<td>{f2(mean([y["E"] for y in xs]))} / {f2(mean([y["R"] for y in xs]))}</td><td><b class="{"ok" if lo == len(xs) else "warn" if lo else "bad"}">{lo}/{len(xs)}</b></td></tr>')

SUP = ''
for s in ('지원', '부분', '미지원'):
    ys = [x for x in out if x['support'] == s]
    SUP += f'<div class="metric"><strong>{sum(y["level"] == "낮음" for y in ys)}/{len(ys)}</strong><span>사전 "{s}" 결함에서 낮게 나옴</span></div>'


def strip(xs, key):
    w, h = 520, 30
    dots = ''.join(f'<circle cx="{10 + x[key] * (w - 20):.1f}" cy="{15 + ((i * 7) % 13) - 6}" r="4.5" class="{"hi" if x["level"] == "높음" else "lo"}"><title>{esc(TITLE[x["form"]])} · {esc(variant(x))} · {x["model"]}: {x[key]:.2f}</title></circle>'
                   for i, x in enumerate(xs) if x[key] is not None)
    return f'<svg viewBox="0 0 {w} {h}" class="strip"><line x1="10" x2="{w - 10}" y1="15" y2="15" class="axis"/><text x="6" y="29">0</text><text x="{w - 14}" y="29">1</text>{dots}</svg>'


TS = ''.join(f'<tr><td><b>{q}</b><br><span class="small">{QN[q]} · 기대 {EXPECT[q]}</span></td><td>{strip([x for x in out if x["quad"] == q], "E")}</td><td>{strip([x for x in out if x["quad"] == q], "R")}</td></tr>' for q in ('Q1', 'Q2', 'Q3', 'Q4'))

CASES = ''
for x in sorted(out, key=lambda x: (x['quad'], x['defect'] or x['slot'], x['form'], x['model'])):
    st = '기대대로' if x['ok'] else '기대와 다름'
    CASES += (f'<details class="card case" data-q="{x["quad"]}" data-ok="{"ok" if x["ok"] else "bad"}" id="{x["id"]}"><summary>{esc(TITLE[x["form"]])} · {esc(variant(x))}'
              f'<span class="status">{x["quad"]} · 판독 {x["model"]} · E {f2(x["E"])} · R {f2(x["R"])} · <b class="{"ok" if x["ok"] else "warn"}">{x["level"]} ({st})</b></span></summary>'
              f'{scoreline(x)}{ops_text(x)}{pair(x)}</details>')

n = len(out)
q = {k: [x for x in out if x['quad'] == k] for k in ('Q1', 'Q2', 'Q3', 'Q4')}
okc = lambda k: sum(x['ok'] for x in q[k])
CSS = (HERE / 'report_template.html').read_text(encoding='utf-8').split('<style>')[1].split('</style>')[0]
CSS += '.summary-grid{grid-template-columns:1fr 1fr}.row-compare{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:9px;margin:12px 0}.row-compare .metric strong{font-size:21px}.case-meta{color:var(--muted);font-size:14px}.source-tag{font-size:12px;font-weight:700;color:var(--blue)}.case>summary .status{display:block;font-size:13px;font-weight:400;color:var(--muted);margin-top:4px}.ok{color:var(--ok)}.warn{color:var(--warn)}.metrics{grid-template-columns:repeat(3,minmax(0,1fr))}h2{margin-top:48px}'
CSS += 'svg.strip{height:36px;min-width:300px}svg .axis{stroke:#c9d5de;stroke-width:2}svg circle.hi{fill:#137b65;opacity:.75}svg circle.lo{fill:#b3261e;opacity:.8}.bad{color:#b3261e}code{font-size:12.5px;background:#eef3f7;padding:1px 4px;border-radius:4px}.metrics.four{grid-template-columns:repeat(4,minmax(0,1fr))}'

page = f"""<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>M1 시맨틱 지표 검증 파일럿 보고서</title>
<style>{CSS}</style><main>
<div class="eyebrow">2026-12-04 · M1 시맨틱 지표 검증 · 파일럿 · 서식 {len(TITLE)}개 · 문서 {n}건 · 스킬 전체 동작(판독 → 정렬 → 계산)</div>
<h1>의미가 같으면 1.0을 유지합니다.<br>의미가 깨지면 일부 유형에서만 떨어집니다.</h1>
<p class="lead">은행·정부 서식 {len(TITLE)}개로 의미가 같은 문서와 의미 관계에 결함이 있는 문서를 만들고, M1 스킬로 <b>요소 점수 E</b>(필수 필드가 다 있나)와 <b>관계 점수 R</b>(필드가 맞는 역할·레코드에 붙어 있나)을 계산했습니다. 의미가 같으면 높게, 의미가 깨지면 낮게 나와야 합니다.</p>
<nav><a href="#good">기대대로 나온 사례</a><a href="#bad">아직 맞지 않는 사례</a><a href="#table">상황별 결과</a><a href="#defects">결함 유형별 결과</a><a href="#cases">전체 {n}건</a><a href="#method">실험 방법</a></nav>
<div class="summary-grid"><div class="box"><span class="pill">의미가 같을 때 · 기대대로</span><h3>겉모습을 바꿔도 점수가 유지됩니다.</h3><p>원본 서식 그대로인 문서 {okc('Q1')}/{len(q['Q1'])}건, 글꼴을 바꾸거나 카드형으로 재배치한 문서 {okc('Q2')}/{len(q['Q2'])}건이 E·R 모두 1.0이었습니다.</p><p class="small">지표가 겉모습이 아니라 필드와 소속 관계에 반응한다는 뜻입니다.</p></div>
<div class="box"><span class="pill warn">의미가 깨질 때 · 일부만 반응</span><h3>필드가 사라지거나 역할이 바뀌면 떨어지지만, 값이 어긋나는 결함에는 반응하지 않습니다.</h3><p>결함 문서 {len(q['Q3']) + len(q['Q4'])}건 중 {sum(not x['ok'] for x in q['Q3'] + q['Q4'])}건이 1.0 그대로였습니다. 떨어진 유형은 필드 누락, 역할 맞바꿈, 필드 병합, 구획 이동입니다.</p><p class="small">값 교환·밀림·레코드 누락처럼 필드 자리는 그대로인 결함은 점수가 변하지 않았습니다.</p></div></div>
<div class="metrics four"><div class="metric"><strong>{okc('Q1')}/{len(q['Q1'])}</strong><span>Q1 겉모습·의미 같음 → 높음</span></div><div class="metric"><strong>{okc('Q2')}/{len(q['Q2'])}</strong><span>Q2 겉모습만 다름 → 높음</span></div><div class="metric"><strong>{okc('Q3')}/{len(q['Q3'])}</strong><span>Q3 의미 결함 → 낮음</span></div><div class="metric"><strong>{okc('Q4')}/{len(q['Q4'])}</strong><span>Q4 겉모습 다름 + 의미 결함 → 낮음</span></div></div>
<div class="metrics">{SUP}</div>
<p class="note">판독은 문서당 1회(Q1만 opus·sonnet·haiku 3회)입니다. 건수가 적어 방향을 보는 결과로 읽어 주세요. 법인 등기사항전부증명서는 정렬이 끝나지 않아 빠졌습니다.</p>

<h2 id="good">기대대로 나온 사례</h2>{GOOD}
<h2 id="bad">아직 맞지 않는 사례</h2>{BAD}

<h2 id="table">상황별 결과</h2>
<p class="small">높음 = E와 R이 모두 1.0 · 낮음 = 둘 중 하나라도 1.0 미만. 판독기가 확인하지 못한 항목은 점수에서 뺐습니다.</p>
<div class="table-wrap"><table><thead><tr><th>상황</th><th>기대</th><th>문서 수</th><th>요소 점수 E 평균</th><th>관계 점수 R 평균</th><th>기대대로</th></tr></thead><tbody>{TQ}</tbody></table></div>
<h3 style="margin-top:26px">점수 분포</h3><p class="small">점 하나가 문서 하나입니다. 초록 = 높음, 빨강 = 낮음. 점에 마우스를 올리면 서식과 변형이 보입니다.</p>
<div class="table-wrap"><table><thead><tr><th>상황</th><th>요소 점수 E</th><th>관계 점수 R</th></tr></thead><tbody>{TS}</tbody></table></div>

<h2 id="defects">결함 유형별 결과</h2>
<p class="small">지원 수준은 실험 전에 정한 값입니다(지원 = 잡아야 함, 부분 = 일부만, 미지원 = 못 잡을 것으로 예상). 칸은 "낮게 나온 문서 / 전체".</p>
<div class="table-wrap"><table><thead><tr><th>유형</th><th>결함</th><th>사전 지원 수준</th><th>Q3</th><th>Q4</th><th>E / R 평균</th><th>낮게 나옴</th></tr></thead><tbody>{TD}</tbody></table></div>

<h2 id="cases">전체 {n}건</h2>
<div class="filters"><button data-f="all" class="active">전체</button><button data-f="Q1">Q1</button><button data-f="Q2">Q2</button><button data-f="Q3">Q3</button><button data-f="Q4">Q4</button><button data-f="bad">기대와 다름만</button></div>
{CASES}

<h2 id="method">실험 방법</h2>
<div class="card"><ul>
<li><b>문서:</b> 은행·정부 서식 {len(TITLE)}개(표 병합 셀이 많은 정부 서식 포함). 서식마다 원천 2장으로 "원본의 필드와 관계"를 정하고, 후보 문서를 만들었습니다.</li>
<li><b>상황:</b> Q1 원본 서식 그대로(값만 다름) · Q2 글꼴·색 변경, 카드형 재배치 · Q3 결함 19종 · Q4 카드형 재배치 + 결함. 결함과 기대 결과는 실험 전에 등록했습니다(PREREGISTRATION.md).</li>
<li><b>계산:</b> M1 스킬 그대로. 판독 모델이 맹검 ID로 이미지를 읽고, 정렬 에이전트가 원본 필드에 맞추고, 계산기(docgen-training-semantic-v3)가 점수를 냅니다.</li>
<li><b>점수:</b> 요소 점수 E = 필수 필드 중 이미지에 있는 비율, 관계 점수 R = 관계 규칙 중 맞는 비율. 확인 못 한 항목은 빼고 계산했습니다.</li>
</ul><p class="small">원자료: <a href="results/semantic_scores.json">results/semantic_scores.json</a> · <a href="results/m1/">results/m1/</a> · <a href="manifest.jsonl">manifest.jsonl</a> · <a href="PREREGISTRATION.md">PREREGISTRATION.md</a></p></div>
<footer>scripts/semantic_results.py → scripts/report_semantic.py 로 생성. 이미지는 상대 경로라 pilot 폴더 안에서 열어야 보입니다.</footer>
</main>
<script>document.querySelectorAll('[data-f]').forEach(b=>b.onclick=()=>{{document.querySelectorAll('[data-f]').forEach(v=>v.classList.toggle('active',v===b));const f=b.dataset.f;document.querySelectorAll('.case').forEach(el=>el.classList.toggle('hidden',f!=='all'&&(f==='bad'?el.dataset.ok!=='bad':el.dataset.q!==f)))}})</script></html>"""
(EXP / 'semantic_report.html').write_text(page, encoding='utf-8')
print('semantic_report.html', n, 'docs')
