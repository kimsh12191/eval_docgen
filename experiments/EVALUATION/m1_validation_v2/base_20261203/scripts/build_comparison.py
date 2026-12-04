"""사람 검토용 comparison.html: 서식별 원천·후보 이미지 + 조작 내용 + 기대/층 A/층 B 결과."""
import html, json
from pathlib import Path

EXP = Path(__file__).resolve().parents[1]
A = {(r['form'], r['variant']): r for r in json.loads((EXP / 'results/layer_a/summary.json').read_text(encoding='utf-8'))['rows']}
B = {(r['form'], r['slot']): r for r in json.loads((EXP / 'results/layer_b/summary.json').read_text(encoding='utf-8'))}
NAMES = {'power_of_attorney': '위임장', 'auto_transfer_application': '자동이체 신청서',
         'commercial_invoice': '상업송장', 'guarantee_agreement': '보증약정서'}
DESC = {'C0': '무변형 (seed 1)', 'I1': '불변: 글꼴·색 + 칸 순서', 'E1': '필드 1개 삭제', 'E2': '필드 약 1/3 삭제',
        'R1': '소유 교환 1쌍', 'R2': '역할 표시 교환', 'L1': '라벨 1개 손상', 'L2': '라벨 1/3 손상'}


def cell(s):
    if s is None:
        return '<span class="null">null</span>'
    cls = {'pass': 'ok', 'fail': 'bad', 'unknown': 'null'}.get(s, '')
    return f'<span class="{cls}">{s}</span>'


def f1(x):
    return '<span class="null">null</span>' if x is None else f'{x:.3f}'


parts = []
for form, name in NAMES.items():
    parts.append(f'<h2>{name} <code>{form}</code></h2><div class="imgs">')
    parts.append(f'<figure><img src="sources/{form}/source.png" loading="lazy"><figcaption>S 원천 (seed 0)</figcaption></figure>')
    for v in ['C0', 'I1', 'E1', 'E2', 'R1', 'R2']:
        pert = json.loads((EXP / f'candidates/{form}/{v}/perturbation.json').read_text(encoding='utf-8'))
        what = pert.get('deleted') or pert.get('pairs') or pert.get('roles') or ''
        parts.append(f'<figure><a href="candidates/{form}/{v}/candidate.png" target="_blank"><img src="candidates/{form}/{v}/candidate.png" loading="lazy"></a>'
                     f'<figcaption><b>{v}</b> {DESC[v]}<br><small>{html.escape(json.dumps(what, ensure_ascii=False))}</small></figcaption></figure>')
    parts.append('</div><table><tr><th>조건</th><th>층 A 기대=관측</th><th>층 A el / rel / F1</th>'
                 '<th>층 B el / rel / F1</th><th>층 B 판정</th><th>주입 필드 표시</th><th>층 B 라벨 불일치 키</th></tr>')
    for v in ['C0', 'C0r', 'I1', 'E1', 'E2', 'R1', 'R2', 'L1', 'L1r', 'L2', 'L2r']:
        a = A.get((form, v.rstrip('r') if v.endswith('r') and v != 'C0r' else ('C0' if v == 'C0r' else v)))
        b = B.get((form, v))
        ao = a['observed'] if a else None
        bs = b['summary'] if b else None
        parts.append('<tr>'
                     f'<td><b>{v}</b> {DESC.get(v.rstrip("r") if v != "C0r" else "C0", "")}{" (재판독)" if v.endswith("r") else ""}</td>'
                     f'<td>{cell("pass" if a and a["match"] else "fail") if a else ""}</td>'
                     f'<td>{cell(ao["elements"])} / {cell(ao["relations"])} / {f1(ao["f1"])}</td>' if ao else '<td></td><td></td>')
        if bs:
            parts.append(f'<td>{cell(bs["elements"])} / {cell(bs["relations"])} / {f1(bs["f1"])}</td><td>{cell(b["verdict"])}</td>'
                         f'<td>{len(b["injected_flagged"])}/{len(b["injected"])}</td><td><small>{html.escape(", ".join(bs["label_failed"]))}</small></td>')
        parts.append('</tr>')
    parts.append('</table>')

page = f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>M1 검증 비교</title><style>
:root{{--bg:#fff;--fg:#1d1d1f;--mut:#666;--line:#ddd;--ok:#16794a;--bad:#b42318;--null:#8a6d00}}
@media (prefers-color-scheme: dark){{:root{{--bg:#151515;--fg:#eee;--mut:#aaa;--line:#333;--ok:#4cc38a;--bad:#ff7b72;--null:#e3b341}}}}
body{{background:var(--bg);color:var(--fg);font:14px/1.5 system-ui,'Malgun Gothic',sans-serif;margin:0 auto;max-width:1400px;padding:16px}}
.imgs{{display:grid;grid-template-columns:repeat(auto-fill,minmax(170px,1fr));gap:10px}} figure{{margin:0}}
img{{width:100%;border:1px solid var(--line)}} figcaption{{font-size:12px;color:var(--mut)}}
table{{border-collapse:collapse;width:100%;margin:12px 0 32px;font-size:13px}} td,th{{border:1px solid var(--line);padding:4px 6px;text-align:left;vertical-align:top}}
.ok{{color:var(--ok);font-weight:600}} .bad{{color:var(--bad);font-weight:600}} .null{{color:var(--null);font-weight:600}}
</style></head><body><h1>M1 Semantic 검증 — 원천·후보 비교</h1>
<p>보고서: <a href="REPORT.md">REPORT.md</a>. 층 A = 오라클 입력(계산기 검증), 층 B = 맹검 판독 + 정렬 에이전트(전체 스킬). 이미지를 누르면 원본 크기.</p>
{''.join(parts)}</body></html>"""
(EXP / 'comparison.html').write_text(page, encoding='utf-8')
print('wrote comparison.html')
