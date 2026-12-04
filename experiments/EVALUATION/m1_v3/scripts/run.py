"""M1 v3 를 v2 파일럿 자료에 돌리고 보고서를 만든다.
python scripts/run.py → results/rows.json, images/, report.html
"""
import json, re, shutil, sys
from collections import defaultdict
from html import escape as esc
from pathlib import Path

HERE = Path(__file__).resolve().parent
V3 = HERE.parent
PILOT = V3.parent / 'm1_validation_v2' / 'pilot'
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(PILOT / 'scripts'))
from graph_semantic import score_graph, norm_label, rx, VERSION
from spec import DEFECTS, AFFECTED

# v3 기대 (README 와 같음)
SCOPE = {'A1': 'missing', 'A5': 'missing', 'C20': 'missing', 'A3': 'extra', 'A4': 'extra', 'B13': 'extra',
         'B8': 'relation', 'B12': 'relation', 'B16': 'relation', 'A2b': 'relation', 'A6a': 'records'}
PARTIAL = {'B13', 'A2b'}
CK = {'missing': '빠진 필드', 'extra': '남는 필드', 'relation': '틀린 소속', 'records': '레코드 수'}
QN = {'Q1': '겉모습 같음 · 의미 같음', 'Q2': '겉모습 다름 · 의미 같음', 'Q3': '겉모습 같음 · 구조 결함', 'Q4': '겉모습 다름 · 구조 결함'}
SLOTN = {'C0': '원본 서식 그대로(값만 다름)', 'V1': '글꼴·색 변경', 'V4': '카드형 재배치'}

R = lambda p: json.loads(Path(p).read_text(encoding='utf-8'))
key = R(PILOT / 'blind_key.json')
manifest = {(m['form'], m['variant']): m for m in map(json.loads, (PILOT / 'manifest.jsonl').read_text(encoding='utf-8').splitlines())}


def unbound_items(a):
    items = []
    for k, v in a.items():
        if isinstance(v, list) and any(w in k for w in ('unbound', 'unmapped')):
            items += [x for x in v if isinstance(x, dict)]
    return items


def title(form):
    h = (PILOT / 'candidates' / form / 'C0' / 'candidate.html').read_text(encoding='utf-8')
    m = re.search(r'<title>(.*?)</title>', h, re.S)
    return m.group(1).strip() if m else form


cands = [(b, v) for b, v in key.items() if v['kind'] == 'candidate' and (PILOT / 'align' / v['form'] / f'observed_{b}.json').exists()]
baseline = defaultdict(set)
for b, v in cands:
    if v['slot'] == 'C0':
        for u in unbound_items(R(PILOT / 'align' / v['form'] / f'alignment_{b}.json')):
            baseline[v['form']].add(norm_label(u.get('label')))

rows = []
for b, v in sorted(cands, key=lambda x: (x[1]['form'], x[1]['slot'], x[1]['model'])):
    form, slot = v['form'], v['slot']
    W = PILOT / 'align' / form
    C, O = R(W / 'contract.json'), R(W / f'observed_{b}.json')
    A = R(W / f'alignment_{b}.json')
    lab = R(PILOT / 'candidates' / form / slot.replace('+', '_') / 'label.json')
    r = score_graph(C, O, lab, unbound_items(A), baseline[form])
    m = manifest[(form, slot)]
    d = m['defect']
    exp_check = SCOPE.get(d) if d else None
    aff = AFFECTED.get((form, slot), [])

    def hit_items(check):
        hs = []
        for it in r[check]:
            i = it['id'] or ''
            if check == 'extra' and exp_check == 'extra':
                hs.append(i); continue
            for p in aff:
                if rx(p).match(i) or (check == 'records' and p.split('.')[0] == i) or (p.endswith('.*') and i.startswith(p[:-1])):
                    hs.append(i); break
        return hs
    hits = {c: hit_items(c) for c in CK}
    reacting = [c for c in CK if hits[c]]
    q = m['quadrant']
    if q in ('Q1', 'Q2'):
        expect = '목록 비어야 함'
        res = {'pass': ('기대대로', 'good'), 'fail': ('오탐(정상인데 목록이 뜸)', 'bad'), 'unknown': ('판정 불가', 'na')}[r['consistency']]
    elif exp_check:
        expect = f"{CK[exp_check]}에 떠야 함" + (' (일부 지원)' if d in PARTIAL else '')
        if r['consistency'] == 'pass':
            res = ('놓침', 'warn' if d in PARTIAL else 'bad')
        elif reacting:
            res = ('탐지', 'good')
        elif r['consistency'] == 'fail':
            res = ('다른 곳에서만 뜸', 'warn')
        else:
            res = ('판정 불가', 'na')
    else:
        expect = '범위 밖(값 결함) — 목록 비어야 함'
        res = {'pass': ('기대대로(범위 밖)', 'good'), 'fail': ('범위 밖인데 목록이 뜸', 'warn'), 'unknown': ('판정 불가', 'na')}[r['consistency']]
    rows.append({'bid': b, 'form': form, 'slot': slot, 'model': v['model'], 'quad': q, 'defect': d,
                 'exp_check': exp_check, 'expect': expect, 'result': res[0], 'tone': res[1], 'reacting': reacting,
                 'affected': aff, 'ops': [o for o in m['ops'] if o[0] not in ('v1', 'v4')], **{k: r[k] for k in ('consistency', 'counts', 'scope', *CK, 'unknown')}})

(V3 / 'results').mkdir(exist_ok=True)
(V3 / 'results/rows.json').write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding='utf-8')

# 이미지 복사
IMG = V3 / 'images'
shutil.rmtree(IMG, ignore_errors=True)
imgs = {}
for form, slot in {(x['form'], x['slot']) for x in rows} | {(x['form'], 'C0') for x in rows}:
    src = PILOT / 'candidates' / form / slot.replace('+', '_')
    dst = IMG / form / slot.replace('+', '_'); dst.mkdir(parents=True, exist_ok=True)
    ps = []
    for p in sorted(src.glob('candidate*.png')):
        shutil.copy(p, dst / p.name); ps.append(str((dst / p.name).relative_to(V3)).replace('\\', '/'))
    imgs[(form, slot)] = ps

TITLE = {f: title(f) for f in {x['form'] for x in rows}}


def variant(x):
    if x['defect']:
        return ('카드형 재배치 + ' if x['slot'].startswith('V4+') else '') + f"{x['defect']} {DEFECTS[x['defect']]['name']}"
    return SLOTN[x['slot']]


def lists(x):
    parts = []
    for c in CK:
        for it in x[c]:
            mark = ' style="background:#fff8e6"' if it['id'] in sum([[i for i in [it['id']] if c in x['reacting']]], []) else ''
            if c == 'relation':
                d = f"기대 소속 <b>{esc(str(it['expected']))}</b> → 이미지 <b>{esc(str(it['observed']))}</b>"
            elif c == 'records':
                d = f"레코드 {it['expected']}개 → 이미지 {it['observed']}개"
            elif c == 'extra':
                d = f"{'이름표 붙은 새 항목' if it['kind'] == 'unbound' else '라벨에 없는 노드'} · 값 {esc(str(it.get('value')))}"
            else:
                d = '이미지에 없음'
            parts.append(f'<tr{mark}><td>{CK[c]}</td><td><code>{esc(str(it["id"]))}</code></td><td>{d}</td></tr>')
    for it in x['unknown']:
        parts.append(f'<tr class="muted"><td>확인 못 함</td><td><code>{esc(str(it["id"]))}</code></td><td>{esc(it["why"])} ({CK.get(it["check"], it["check"])})</td></tr>')
    if not parts:
        return '<p class="small">네 목록이 모두 비었습니다.</p>'
    return f'<div class="table-wrap"><table><thead><tr><th>목록</th><th>항목</th><th>내용</th></tr></thead><tbody>{"".join(parts)}</tbody></table></div><p class="small">노란 줄 = 결함을 넣은 곳에서 뜬 항목</p>'


def pair(x):
    fig = lambda cap, ps: f'<figure><figcaption>{cap}</figcaption>' + (f'<a href="{ps[0]}"><img loading="lazy" src="{ps[0]}"></a>' if ps else '') + (f'<span class="small">전체 {len(ps)}쪽: ' + ' · '.join(f'<a href="{p}">{i + 1}쪽</a>' for i, p in enumerate(ps)) + '</span>' if len(ps) > 1 else '') + '</figure>'
    return f'<div class="pair">{fig("기준: 같은 서식 원본 그대로(C0)", imgs[(x["form"], "C0")])}{fig("이 문서: " + esc(variant(x)), imgs[(x["form"], x["slot"])])}</div>'


def counts_row(x):
    c = x['counts']
    met = lambda v, t: f'<div class="metric"><strong>{v}</strong><span>{t}</span></div>'
    return f'<div class="row-compare five">{met(c["missing"], "빠진 필드")}{met(c["extra"], "남는 필드")}{met(c["relation"], "틀린 소속")}{met(c["records"], "레코드 수 차이")}{met(c["unknown"], "확인 못 함")}</div>'


def card(x, head=None, body='', open_=False, cls='case'):
    ops = f'<p class="small">조작: <code>{esc(json.dumps(x["ops"], ensure_ascii=False))}</code></p>' if x['ops'] else ''
    inner = f'<p class="case-meta">기대: <b>{esc(x["expect"])}</b> · 결과: <b class="{x["tone"]}">{esc(x["result"])}</b></p>{counts_row(x)}{f"<p>{body}</p>" if body else ""}{lists(x)}{ops}{pair(x)}'
    if head:
        return f'<div class="card"><span class="source-tag">{x["quad"]} · {QN[x["quad"]]}</span><h3>{head}</h3><p class="case-meta">{esc(TITLE[x["form"]])} · {esc(variant(x))} · 판독 {x["model"]}</p>{inner}</div>'
    return (f'<details class="card {cls}" data-q="{x["quad"]}" data-t="{x["tone"]}"{" open" if open_ else ""}><summary>{esc(TITLE[x["form"]])} · {esc(variant(x))}'
            f'<span class="status">{x["quad"]} · 판독 {x["model"]} · <b class="{x["tone"]}">{esc(x["result"])}</b></span></summary>{inner}</details>')


# 요약
def agg(xs):
    return {'n': len(xs), 'good': sum(x['tone'] == 'good' for x in xs), 'bad': sum(x['tone'] == 'bad' for x in xs),
            'warn': sum(x['tone'] == 'warn' for x in xs), 'na': sum(x['tone'] == 'na' for x in xs)}


Q = {q: [x for x in rows if x['quad'] == q] for q in QN}
inscope = [x for x in rows if x['quad'] in ('Q3', 'Q4') and x['exp_check']]
outscope = [x for x in rows if x['quad'] in ('Q3', 'Q4') and not x['exp_check']]
same = Q['Q1'] + Q['Q2']

T1 = ''
for label, xs, exp in (('Q1 ' + QN['Q1'], Q['Q1'], '비어야 함'), ('Q2 ' + QN['Q2'], Q['Q2'], '비어야 함'),
                       ('Q3·Q4 구조 결함 (v3 범위 안)', inscope, '떠야 함'), ('Q3·Q4 값 결함 (v3 범위 밖)', outscope, '비어야 함')):
    a = agg(xs)
    emp = sum(x['consistency'] == 'pass' for x in xs); fl = sum(x['consistency'] == 'fail' for x in xs); un = sum(x['consistency'] == 'unknown' for x in xs)
    T1 += (f'<tr><td><b>{label}</b></td><td>{exp}</td><td>{a["n"]}</td><td>{emp}</td><td>{fl}</td><td>{un}</td>'
           f'<td><b class="{"good" if a["good"] == a["n"] else "warn"}">{a["good"]}/{a["n"]}</b></td></tr>')

TD = ''
order = list(SCOPE) + [d for d in DEFECTS if d not in SCOPE]
for d in order:
    xs = [x for x in rows if x['defect'] == d]
    sc = f'{CK[SCOPE[d]]}{" (일부)" if d in PARTIAL else ""}' if d in SCOPE else '범위 밖'
    if not xs:
        TD += f'<tr><td>{d}</td><td>{esc(DEFECTS[d]["name"])}</td><td>{sc}</td><td colspan="3" class="small">측정 못 함(법인 등기사항전부증명서 정렬 미완료)</td></tr>'
        continue
    chips = ' '.join(f'<a href="#{x["bid"]}" class="chip {x["tone"]}" title="{esc(TITLE[x["form"]])} · {x["model"]}">{x["quad"]}</a>' for x in xs)
    react = ', '.join(sorted({CK[c] for x in xs for c in x['reacting']})) or '–'
    a = agg(xs)
    TD += f'<tr><td><b>{d}</b></td><td>{esc(DEFECTS[d]["name"])}</td><td>{sc}</td><td>{chips}</td><td>{react}</td><td><b class="{"good" if a["good"] == a["n"] else "warn"}">{a["good"]}/{a["n"]}</b></td></tr>'

# 대표 사례
def pick(cond):
    xs = sorted([x for x in rows if cond(x)], key=lambda x: ({'sonnet': 0, 'opus': 1, 'haiku': 2}[x['model']], x['form']))
    return xs[0] if xs else None


SHOW_GOOD = [
    (lambda x: x['quad'] == 'Q2' and x['slot'] == 'V4' and x['tone'] == 'good', '카드형으로 재배치해도 목록이 비어 있습니다.', '겉모습은 완전히 달라졌지만 필드와 소속 관계는 그대로입니다.'),
    (lambda x: x['defect'] == 'A1' and x['tone'] == 'good', '필드를 지우면 "빠진 필드"에 그 필드가 뜹니다.', ''),
    (lambda x: x['defect'] == 'B8' and x['tone'] == 'good', '역할 제목을 맞바꾸면 "틀린 소속"에 뜹니다.', ''),
    (lambda x: x['defect'] in ('A3', 'A4') and x['tone'] == 'good', '원본에 없는 항목이 생기면 "남는 필드"에 뜹니다.', ''),
    (lambda x: x['defect'] == 'A6a' and x['tone'] == 'good', '레코드가 하나 빠지면 "레코드 수"에 뜹니다.', ''),
    (lambda x: x['defect'] == 'B11' and x['tone'] == 'good', '값만 맞바꾼 결함에는 반응하지 않습니다(범위 밖).', '행 구조와 소속은 그대로이고 값만 바뀌었습니다. v3는 값을 보지 않으므로 목록이 비는 것이 기대대로입니다.'),
]
GOOD = ''.join(card(x, h, b) for c, h, b in SHOW_GOOD if (x := pick(c)))
BAD_X = [x for x in rows if x['tone'] in ('bad', 'warn')]
BAD = ''.join(card(x, f'{x["result"]} — {esc(variant(x))}', '') for x in sorted(BAD_X, key=lambda x: (x['tone'] != 'bad', x['quad'], x['defect'] or '')))
NA = [x for x in rows if x['tone'] == 'na']
CASES = ''.join(card(x) for x in sorted(rows, key=lambda x: (x['quad'], x['defect'] or x['slot'], x['form'], x['model'])))
CASES = re.sub(r'<details class="card case" ', lambda m: m.group(0), CASES)
# id anchors
CASES = ''.join(card(x).replace('<details class="card case"', f'<details id="{x["bid"]}" class="card case"', 1) for x in sorted(rows, key=lambda x: (x['quad'], x['defect'] or x['slot'], x['form'], x['model'])))

a_same, a_in, a_out = agg(same), agg(inscope), agg(outscope)
CSS = (PILOT / 'scripts/report_template.html').read_text(encoding='utf-8').split('<style>')[1].split('</style>')[0]
CSS += ('.summary-grid{grid-template-columns:1fr 1fr 1fr}.row-compare{display:grid;gap:9px;margin:12px 0}.row-compare.five{grid-template-columns:repeat(5,minmax(0,1fr))}'
        '.row-compare .metric strong{font-size:21px}.case-meta{color:var(--muted);font-size:14px}.source-tag{font-size:12px;font-weight:700;color:var(--blue)}'
        '.case>summary .status{display:block;font-size:13px;font-weight:400;color:var(--muted);margin-top:4px}.good{color:var(--ok)}.bad{color:var(--bad)}.warn{color:var(--warn)}.na{color:var(--muted)}'
        'tr.muted td{color:var(--muted)}.chip{color:#fff!important}.metrics{grid-template-columns:repeat(4,minmax(0,1fr))}h2{margin-top:48px}')

page = f"""<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>M1 v3 시맨틱 구조 일치 — 동작 확인</title><style>{CSS}</style><main>
<div class="eyebrow">2026-12-04 · M1 v3 · 시맨틱 구조 일치 · 서식 {len(TITLE)}개 · 문서 {len(rows)}건 · v2 파일럿 판독·정렬 재사용(새 판독 없음)</div>
<h1>M1을 "필드와 소속 관계의 뼈대"로 좁혀서<br>제대로 동작하는지 확인했습니다.</h1>
<p class="lead">M1 v3는 문서를 필드(노드)와 소속 관계(간선)의 그래프로 보고, 있어야 할 그래프와 같은지만 봅니다. 결과는 점수가 아니라 <b>빠진 필드 · 남는 필드 · 틀린 소속 · 레코드 수</b> 네 목록입니다. 값이 맞는지는 보지 않습니다. 의미가 같은 문서에서는 목록이 비어야 하고, 뼈대가 깨진 문서에서는 깨진 그 항목이 떠야 합니다.</p>
<nav><a href="#def">정의</a><a href="#sum">상황별 결과</a><a href="#defects">결함 유형별</a><a href="#good">기대대로 나온 사례</a><a href="#bad">기대와 다른 사례</a><a href="#cases">전체 {len(rows)}건</a><a href="#method">방법·한계</a></nav>
<div class="summary-grid">
<div class="box"><span class="pill">의미가 같은 문서</span><h3>{a_same['good']}/{a_same['n']}건에서 목록이 비었습니다.</h3><p>원본 서식 그대로, 글꼴 변경, 카드형 재배치 문서입니다. 오탐 {a_same['bad']}건, 판정 불가 {a_same['na']}건.</p></div>
<div class="box"><span class="pill {'warn' if a_in['good'] < a_in['n'] else ''}">구조 결함 (범위 안)</span><h3>{a_in['good']}/{a_in['n']}건에서 결함 자리가 떴습니다.</h3><p>놓침 {a_in['bad']}건, 일부 지원 결함 놓침·다른 곳에서만 뜸 {a_in['warn']}건, 판정 불가 {a_in['na']}건.</p></div>
<div class="box"><span class="pill">값 결함 (범위 밖)</span><h3>{a_out['good']}/{a_out['n']}건에서 목록이 비었습니다.</h3><p>값 교환·밀림 등은 v3가 보지 않는 결함입니다. 비는 것이 기대대로이고, 값 정확성 지표가 따로 맡습니다.</p></div></div>
<p class="note warn">v3의 범위·기대는 v2 파일럿 결과를 본 뒤 정했습니다(post_hoc). 판독·정렬은 v2 것을 그대로 썼고 판독은 문서당 1회(Q1만 3회)입니다. 건수가 적어 방향을 보는 결과입니다.</p>

<h2 id="def">정의 — 네 목록</h2>
<div class="table-wrap"><table><thead><tr><th>목록</th><th>뜻</th><th>있어야 할 쪽</th><th>이미지 쪽</th></tr></thead><tbody>
<tr><td><b>빠진 필드</b></td><td>있어야 할 필드가 이미지에 없다</td><td>계약의 필수 필드 + 라벨에 있는 레코드의 하위 필드</td><td>정렬된 관측의 필드</td></tr>
<tr><td><b>남는 필드</b></td><td>있어야 할 그래프에 없는 필드·레코드가 있다</td><td>라벨의 키, 같은 서식 원본(C0)에 있던 이름표</td><td>관측 필드 + 바인딩 없이 화면에 보인 이름표 항목</td></tr>
<tr><td><b>틀린 소속</b></td><td>필드가 다른 역할·구획·레코드에 붙어 있다</td><td>계약의 관계 규칙(원천 2장에서 도출)</td><td>화면의 캡션·구획 제목으로 읽은 소속</td></tr>
<tr><td><b>레코드 수</b></td><td>1:N 관계의 레코드 개수가 다르다</td><td>라벨의 레코드 수</td><td>관측의 레코드 번호 수</td></tr>
</tbody></table></div>
<p class="small">판정: 네 목록이 모두 비면 pass, 하나라도 있으면 fail, 목록은 비었는데 판독기가 확인 못 한 항목이 있으면 판정 불가. 보지 않는 것: 값이 맞는지(값 정확성 지표), 표 모양(M2), 블록 배치(M3).</p>

<h2 id="sum">상황별 결과</h2>
<div class="table-wrap"><table><thead><tr><th>상황</th><th>목록은</th><th>문서 수</th><th>비었음</th><th>떴음</th><th>판정 불가</th><th>기대대로</th></tr></thead><tbody>{T1}</tbody></table></div>
<p class="small">구조 결함의 "기대대로"는 목록이 뜨고, 그 안에 결함을 넣은 필드(또는 레코드 그룹)가 있는 경우입니다.</p>

<h2 id="defects">결함 유형별</h2>
<p class="small">칸의 색: 초록 = 기대대로, 빨강 = 놓침/오탐, 주황 = 일부 지원 결함 놓침·다른 곳에서만 뜸·범위 밖인데 뜸, 회색 = 판정 불가. 누르면 해당 문서로 갑니다.</p>
<div class="table-wrap"><table><thead><tr><th>유형</th><th>결함</th><th>v3에서 반응해야 할 목록</th><th>문서</th><th>실제로 뜬 목록</th><th>기대대로</th></tr></thead><tbody>{TD}</tbody></table></div>

<h2 id="good">기대대로 나온 사례</h2>{GOOD}
<h2 id="bad">기대와 다른 사례 ({len(BAD_X)}건)</h2><p class="small">판정 불가 {len(NA)}건은 아래 전체 목록에서 회색으로 볼 수 있습니다.</p>{BAD}

<h2 id="cases">전체 {len(rows)}건</h2>
<div class="filters"><button data-f="all" class="active">전체</button><button data-f="Q1">Q1</button><button data-f="Q2">Q2</button><button data-f="Q3">Q3</button><button data-f="Q4">Q4</button><button data-g="bad">기대와 다름만</button><button data-g="na">판정 불가만</button></div>
{CASES}

<h2 id="method">방법·한계</h2>
<div class="card"><ul>
<li><b>자료:</b> v2 파일럿의 후보 문서, 판독(opus·sonnet·haiku), 서식별 정렬 결과(계약·관측·정렬 기록)를 그대로 썼습니다. 새 판독은 없습니다.</li>
<li><b>계산기:</b> {VERSION} (<a href="scripts/graph_semantic.py">scripts/graph_semantic.py</a>, 테스트 8개).</li>
<li><b>남는 필드의 한계:</b> 정렬 기록의 "바인딩 없는 화면 항목"을 쓰는데, 서식마다 정렬기가 적은 형식과 범위가 다릅니다. 같은 서식 원본(C0)에도 있던 이름표는 제외했습니다.</li>
<li><b>틀린 소속의 한계:</b> 관계 규칙은 원천 2장에서 소속 근거가 보이는 필드에만 있습니다. 서식마다 규칙 수가 다릅니다(관계 규칙 수는 각 사례의 결과 파일에 있음).</li>
<li><b>판정 불가:</b> 판독기가 소속이나 칸을 못 읽은 경우입니다. 점수로 덮지 않고 따로 셉니다.</li>
</ul><p class="small">원자료: <a href="results/rows.json">results/rows.json</a> · <a href="README.md">README.md</a> · v2 파일럿: <a href="../m1_validation_v2/pilot/">../m1_validation_v2/pilot/</a></p></div>
<footer>scripts/run.py 로 생성. 이미지는 images/ 에 복사되어 있습니다.</footer>
</main>
<script>let f='all',g='all';const ap=()=>document.querySelectorAll('.case').forEach(el=>el.classList.toggle('hidden',(f!=='all'&&el.dataset.q!==f)||(g!=='all'&&el.dataset.t!==g)));
document.querySelectorAll('[data-f]').forEach(b=>b.onclick=()=>{{f=b.dataset.f;g='all';document.querySelectorAll('[data-f],[data-g]').forEach(v=>v.classList.toggle('active',v===b));ap()}});
document.querySelectorAll('[data-g]').forEach(b=>b.onclick=()=>{{g=b.dataset.g;f='all';document.querySelectorAll('[data-f],[data-g]').forEach(v=>v.classList.toggle('active',v===b));ap()}});
document.querySelectorAll('a.chip').forEach(a=>a.onclick=()=>{{f='all';g='all';ap();const el=document.getElementById(a.getAttribute('href').slice(1));if(el)el.open=true}});</script></html>"""
(V3 / 'report.html').write_text(page, encoding='utf-8')

for lab, xs in (('same', same), ('in', inscope), ('out', outscope)):
    print(lab, agg(xs))
for x in BAD_X:
    print(x['quad'], x['form'][:18], x['slot'], x['model'], x['result'], x['counts'])
