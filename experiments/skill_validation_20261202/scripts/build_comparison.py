"""comparison.html: 원천·생성 이미지와 점수를 나란히. 인자 embed 가 있으면 이미지를 JPEG로 줄여 내장한 단일 파일을 만든다."""
import json, sys, base64, io, html
from PIL import Image
EMB = len(sys.argv) > 1 and sys.argv[1] == 'embed'
E = 'experiments/skill_validation_20261202'; D = 'datasets/validation_20261202'
key = json.load(open(f'{E}/blind_key.json')); A = json.load(open(f'{E}/results/analysis.json')); FC = json.load(open(f'{E}/failure_cases.json'))
m1 = json.load(open(f'{E}/results/m1_summary.json')); m2 = json.load(open(f'{E}/results/m2_summary.json')); m3 = json.load(open(f'{E}/results/m3_summary.json')); rev = json.load(open(f'{E}/reviewer_judgments.json'))
bid = {(v['form'], v['scenario']): k for k, v in key.items()}; forms = sorted({v['form'] for v in key.values()})
KO = {'bank_statement': '거래내역확인서', 'board_minutes': '이사회의사록', 'building_register': '집합건축물대장', 'commercial_invoice': '상업송장', 'employment_certificate': '재직증명서', 'loan_application': '대출신청서', 'pay_stub': '급여명세서', 'resident_registration_copy': '주민등록표 등본'}
def src(path, h=560):
    if not EMB: return '../../' + path
    im = Image.open(path).convert('RGB'); im = im.resize((int(im.width * h / im.height), h)); b = io.BytesIO(); im.save(b, 'JPEG', quality=70)
    return 'data:image/jpeg;base64,' + base64.b64encode(b.getvalue()).decode()
P = lambda f, s: f'{D}/sources/{f}/source.png' if s == 'SRC' else f'{D}/candidates/{f}/{s}.png'
f3 = lambda x: '—' if x is None else f'{x:.2f}'
def m1s(f, s):
    c = (m1.get(f'{bid[(f, s)]}_r1') or {}).get('content_fidelity') or {}
    return ('null' if c.get('score') is None else f"{c['score']:.2f}") + f" <small>(P {f3(c.get('precision'))} R {f3(c.get('recall'))}; 추가 {sum(1 for v in (c.get('failed') or {}).values() if v=='extra')})</small>"
def m2s(f, s):
    p = m2['pairs'].get(bid[(f, s)])
    if not p: return '—'
    if 'error' in p: return '<span class="bad">계산기 오류</span>'
    t, g = p['topology'], p['geometry']
    if p['status'] != 'compared': return f"partial <small>(하한 {f3(t['lower'])})</small>"
    return f"{t['score']:.2f} / {g['score']:.2f}"
def m3s(f, s): return f3(m3['pairs'][bid[(f, s)]]['score'])
LV = {'same': '같음', 'moderate': '보통', 'different': '다름'}
def hy(name, ok, text): return f'<tr><td>{name}</td><td class="{"ok" if ok else "bad"}">{"충족" if ok else "기각"}</td><td>{text}</td></tr>'
H = A
rows = ''.join([
 hy('H1 M1 충실 재현(F)이 0.90 이상', H['H1']['pass'], f"8개 중 {H['H1']['count']}개. 단 원천 이미지 자체가 0.69~0.98(상한 문제, FC-M1-1)"),
 hy('H2 M1 재설계(R)가 F보다 0.10 넘게 낮지 않음', H['H2']['pass'], f"최대 하락 {-H['H2']['min']:.3f}. 구조가 달라도 의미가 같으면 높음"),
 hy('H3 M1 부주의 초안(Q)이 F보다 낮음(6/8)', H['H3']['pass'], f"비교 가능 7개 중 {len(H['H3']['Q_lower_than_F'])}개. Q가 정보를 잃지 않아 검증 불가에 가까움"),
 hy('H4 값 맞바꿈 2건 검출', H['H4']['pass'], f"새 오류 {H['H4']['detail']}"),
 hy('H5 값 삭제 3건 검출', H['H5']['pass'], f"새 오류 {H['H5']['detail']}, value_missing 으로 구분"),
 hy('H6 반복 행 1개 삭제의 오류가 2배 이내', H['H6']['pass'], '은행 거래내역: 행 1개(필드 5개) 삭제 → 오류 52건 (FC-M1-3)'),
 hy('H7 같은 이미지 재판독 일치 98% 이상', H['H7']['pass'], '기대 ID 기준 100%. 새로 붙이는 extra: ID 이름만 달라짐'),
 hy('H8 주석 없음/있음 구분', True, '값 모드 실행 확인. 틀린 라벨 3개 → 정확히 3 감소. box 모드는 자료 없어 미실행'),
 hy('H9 M2 F가 Q·R보다 높은 서식 6개 이상', H['H9']['pass'], 'F=Q 동률이 많음(구조가 같아서). 다만 R이 가장 낮은 서식 7/8(1개 오류)'),
 hy('H10 M2 재판독 잡음이 F–R 차이보다 작음', H['H10']['pass'], 'Topology 잡음 ≥0.996, Geometry 잡음 0.955~1.0'),
 hy('H11 M3 F가 R·Q보다 높은 서식 6개 이상', H['H11']['pass'], '8/8'),
 hy('H12 M3 재판독 잡음 < F–R 차이', H['H12']['pass'], f"잡음 최대 {H['H12']['noise_distance_max']:.3f}(문단 문서), F–R 차이 0.19~0.62. 단 F–Q 차이는 5개 서식에서 잡음 안"),
 hy('H13 지표와 검토자 판정 일치 70% 이상', False, f"M3 {H['H13']['M3']['rate_over_scorable']:.0%}(기각). M2 Topology {H['H13']['M2_topology']['rate_over_scorable']:.0%}이나 24칸 중 {H['H13']['M2_topology']['not_scorable(partial/error)']}칸은 점수 없음. 기준값은 사후"),
 hy('H14 M4용 원시 거리가 잡음보다 큼(70%)', H['H14']['pass'], f"M3 후보 쌍 {H['H14']['pairs_above_noise']}/{H['H14']['pairs']}. M2는 후보끼리 표 대응이 없어 미계산")])
def strip(f):
    cells = ''
    for s, lab in (('SRC', '원천'), ('F', 'F 충실'), ('R', 'R 재설계'), ('Q', 'Q 초안')):
        if s == 'SRC': sc = f"<div class='sc'>M1 기준선(원천 이미지를 읽은 값) {m1s(f, 'SRC')}</div>"
        else: sc = f"<div class='sc'>M1 {m1s(f, s)}<br>M2 {m2s(f, s)}<br>M3 {m3s(f, s)}<br><span class='rv'>검토자 배치 {LV[rev['layout_vs_source'][f][s]]} · 표 {LV[rev['table_structure_vs_source'][f][s]]}</span></div>"
        cells += f"<figure><img loading='lazy' src='{src(P(f, s))}' alt='{f} {s}'><figcaption><b>{lab}</b>{sc}</figcaption></figure>"
    return f"<section class='form'><h3>{KO[f]} <small>{f}</small></h3><div class='strip'>{cells}</div></section>"
def fc_imgs(c):
    imgs = c['evidence'].get('images', []) if isinstance(c['evidence'], dict) else []
    return ''.join(f"<img loading='lazy' src='{src(p)}' alt=''>" for p in imgs[:4])
fcs = ''.join(f"<article class='fc'><h4><span class='tag {c['priority']}'>{c['priority']}</span> {c['id']} · {html.escape(c['title'])}</h4><p><b>기대</b> {html.escape(c['expected_judgement'])}<br><b>실제</b> {html.escape(c['actual'])}<br><b>원인</b> {html.escape(c['cause'])}</p><div class='imgs'>{fc_imgs(c)}</div></article>" for c in FC)
css = """:root{--bg:#fff;--fg:#1a1a1a;--mut:#666;--line:#ddd;--ok:#1a7f37;--bad:#c62828;--card:#f6f7f9}
@media(prefers-color-scheme:dark){:root:not([data-theme="light"]){--bg:#15171a;--fg:#e8e8e8;--mut:#9aa;--line:#333;--ok:#4cc26b;--bad:#ff7b72;--card:#1e2126;color-scheme:dark}}
:root[data-theme="dark"]{--bg:#15171a;--fg:#e8e8e8;--mut:#9aa;--line:#333;--ok:#4cc26b;--bad:#ff7b72;--card:#1e2126;color-scheme:dark}
body{margin:0;background:var(--bg);color:var(--fg);font:15px/1.55 system-ui,'Noto Sans KR',sans-serif}main{max-width:1180px;margin:0 auto;padding-block:20px 60px;padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px))}table{display:block;overflow-x:auto}
h1{font-size:22px;margin:.2em 0}h2{font-size:18px;margin:28px 0 8px;border-bottom:1px solid var(--line);padding-bottom:4px}h3{font-size:16px;margin:22px 0 6px}small{color:var(--mut);font-weight:400}
table{border-collapse:collapse;width:100%;font-size:13.5px}td,th{border:1px solid var(--line);padding:5px 8px;text-align:left;vertical-align:top}.ok{color:var(--ok);font-weight:600}.bad{color:var(--bad);font-weight:600}
.strip{display:grid;grid-template-columns:repeat(4,1fr);gap:8px}figure{margin:0;background:var(--card);border-radius:6px;padding:6px}figure img{width:100%;height:auto;border:1px solid var(--line);background:#fff}figcaption{font-size:12.5px;margin-top:4px}.sc{color:var(--fg)}.rv{color:var(--mut)}
.fc{background:var(--card);border-radius:8px;padding:10px 14px;margin:12px 0}.fc h4{margin:0 0 6px;font-size:14.5px}.fc p{margin:4px 0;font-size:13.5px}.imgs{display:flex;gap:6px;flex-wrap:wrap}.imgs img{height:240px;width:auto;border:1px solid var(--line);background:#fff}
.tag{display:inline-block;padding:0 6px;border-radius:4px;font-size:11px;color:#fff;background:#888}.tag.P0{background:var(--bad)}.tag.P1{background:#e08a00}
@media(max-width:760px){.strip{grid-template-columns:repeat(2,1fr)}}"""
head = '<title>스킬 타당성 비교</title><meta name="claude:viewport-fit-sides" content="cover">' if EMB else '<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>스킬 타당성 비교</title>'
tail = '</main>' if EMB else '</main></body></html>'
page = f"""{head}<style>{css}</style>{'' if EMB else '</head><body>'}<main>
<h1>스킬 측정 타당성: 원천·생성 이미지와 점수</h1>
<p>새 합성 원천 8종 × 모델 자연 생성 3종(F 충실, R 재설계, Q 초안)에 맹검 판독 → 스킬 계산기(수정 없음). 점수 표기: M1 = 내용 일치 F1(P 정밀도, R 재현율, 추가 = 기대 범위 밖 사실 수) · M2 = Topology / Geometry · M3 = Layout IoU. 검토자 판정은 사람이 아니라 Claude가 이미지를 보고 매긴 비맹검 판정이다. 계산식·스킬 문서는 바꾸지 않았다. 문서: <code>validation_report.md</code>, <code>failure_cases.json</code>.</p>
<h2>사전 등록 가설 판정</h2><table><tr><th>가설</th><th>판정</th><th>근거</th></tr>{rows}</table>
<h2>서식별 원천·생성 이미지와 점수</h2>{''.join(strip(f) for f in forms)}
<h2>실패·불일치 사례</h2>{fcs}
{tail}"""
out = f'{E}/comparison.html' if not EMB else f'{E}/comparison_embedded.html'
open(out, 'w', encoding='utf-8').write(page); print(out, len(page) // 1024, 'KB')
