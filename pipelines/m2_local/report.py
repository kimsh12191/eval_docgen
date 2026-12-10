"""Build <out>/report.html: per-pair M2 document scores, per-region A/B and the region crops.

Reads only what the pipeline wrote under <out> (inputs.jsonl, <pair_id>/run.json,
m2.json, trace.json). No ground truth is involved.
"""
from __future__ import annotations

import html
from collections import Counter
from datetime import date
from pathlib import Path

from ..common.htmlkit import CSS, JS, fmt, image_columns, load_json, pair_ids, relpath

EXTRA_CSS = """
.regions td,.regions th{font-size:13px}.crops{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin:8px 0 14px}
.crops img{width:100%;max-height:360px;object-fit:contain;border:1px solid var(--line);border-radius:4px;background:#fff}
.scored{color:var(--pass)}.no_regions{color:var(--mut)}
"""


def _status(r):
    return r["m2"]["status"] if r["m2"] else r["state"]


def collect(out: Path) -> list[dict]:
    rows = []
    for pid in pair_ids(out):
        d = out / pid
        cfg = load_json(d / "run.json") or {}
        m2 = load_json(d / "m2.json")
        rows.append({"pair_id": pid, "dir": d, "src": cfg.get("src_images", []), "gen": cfg.get("cand_images", []),
                     "m2": m2, "trace": load_json(d / "trace.json") or {},
                     "state": "done" if m2 else ("failed" if (d / "error.txt").exists() else "pending")})
    return rows


def _region_status(x: dict) -> str:
    s = x.get("status", "")
    return s + (f" ({x['reason']})" if x.get("reason") else "")


def render(out: Path) -> Path:
    out = Path(out).resolve()
    rows = collect(out)
    rel, esc = relpath(out), html.escape
    counts = Counter(_status(r) for r in rows)
    first = next((r["m2"] for r in rows if r["m2"]), {})
    H = ["<!doctype html><html lang='ko'><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>",
         f"<title>M2 결과 보고서</title><style>{CSS}{EXTRA_CSS}</style><main>",
         "<h1>M2 Local 결과 보고서</h1>",
         f"<p class='mut'>{date.today().isoformat()} · 쌍 {len(rows)}개 · 백엔드 {esc(str(first.get('backend')))} · "
         f"프롬프트 {esc(str(first.get('prompt_version')))}</p>",
         "<p>" + " · ".join(f"<span class='st {k}'>{k} {v}</span>" for k, v in sorted(counts.items())) + "</p>",
         "<p class='mut'>A: 같은 라벨이 영역 안 같은 자리에 있는가(라벨 중심 위치·상대 벡터). "
         "B: 물리 셀 구획이 같은가(셀 F1·인접 F1). 문서 점수는 원본 영역별 가중 평균(A는 라벨 수, B는 셀 수)이고, "
         "대응 안 된 원본 영역은 0점, null 영역은 빠지고 coverage가 줄어든다. coverage가 1보다 작거나 판독하지 못한 영역이 있으면 unknown. "
         "확인되지 않은 분할·병합이 있는 영역의 B는 null(unverified).</p>",
         "<div class='filters'>" + "".join(f"<button data-s='{s}'>{s}</button>" for s in
                                           ["all", "scored", "unknown", "no_regions", "pending", "failed"]) + "</div>",
         "<h2>전체 점수 (열 제목을 누르면 정렬)</h2><table><thead><tr>"
         "<th data-k>쌍</th><th data-k>상태</th><th data-k>A</th><th data-k>A coverage</th><th data-k>B</th>"
         "<th data-k>B coverage</th><th data-k>최저 A 영역</th><th data-k>최저 B 영역</th><th data-k>영역 짝/미대응</th>"
         "</tr></thead><tbody>"]
    for r in rows:
        st, m = _status(r), r["m2"]
        if m:
            A, B = m["document"]["A"], m["document"]["B"]
            wa = A.get("worst_region") or {}
            wb = B.get("worst_region") or {}
            cells = [fmt(A["score"]), fmt(A["coverage"]), fmt(B["score"]), fmt(B["coverage"]),
                     f"{wa.get('id', '–')} {fmt(wa.get('score')) if wa else ''}",
                     f"{wb.get('id', '–')} {fmt(wb.get('score')) if wb else ''}",
                     f"{len(m['regions'])}/{len(m['unmatched_src'])}+{len(m['unmatched_gen'])}"]
            sort = [A["score"], A["coverage"], B["score"], B["coverage"], wa.get("score"), wb.get("score"),
                    len(m["regions"])]
        else:
            cells, sort = ["–"] * 7, [None] * 7
        tds = "".join(f"<td class='n' data-v='{'-1' if v is None else v}'>{esc(c)}</td>" for c, v in zip(cells, sort))
        H.append(f"<tr data-status='{st}'><td><a href='#{esc(r['pair_id'])}'>{esc(r['pair_id'])}</a></td>"
                 f"<td class='st {st}'>{st}</td>{tds}</tr>")
    H.append("</tbody></table><h2>쌍별 상세</h2>")
    for r in rows:
        st, m, tr = _status(r), r["m2"], r["trace"]
        H.append(f"<section class='card' id='{esc(r['pair_id'])}' data-status='{st}'>"
                 f"<b>{esc(r['pair_id'])}</b> · <span class='st {st}'>{st}</span>")
        if m:
            A, B = m["document"]["A"], m["document"]["B"]
            H.append(f" · A {fmt(A['score'])} (coverage {fmt(A['coverage'])}) · B {fmt(B['score'])} "
                     f"(coverage {fmt(B['coverage'])}) · <a href='{rel(r['dir'] / 'm2.json')}'>m2.json</a> · "
                     f"<a href='{rel(r['dir'] / 'trace.json')}'>trace.json</a>")
            H.append("<table class='regions'><thead><tr><th>원본 영역</th><th>생성 영역</th><th>역할</th>"
                     "<th>A</th><th>A 상태</th><th>B</th><th>B 상태</th><th>분할·병합</th><th>라벨/셀</th></tr></thead><tbody>")
            for g in m["regions"]:
                ev = g["B"].get("events") or []
                kinds = Counter(e["kind"] for e in ev)
                H.append(f"<tr><td>{esc(g['src'])}</td><td>{esc(g['gen'])}</td><td>{esc(g['role'])}</td>"
                         f"<td class='n'>{fmt(g['A'].get('score'))}</td><td>{esc(_region_status(g['A']))}</td>"
                         f"<td class='n'>{fmt(g['B'].get('score'))}</td><td>{esc(_region_status(g['B']))}</td>"
                         f"<td>{esc(', '.join(f'{k} {v}' for k, v in kinds.items()) or '–')}</td>"
                         f"<td class='n'>{g['weight_A']}/{g['weight_B']}</td></tr>")
            for u in m["unmatched_src"]:
                H.append(f"<tr><td>{esc(u['src'])}</td><td>–</td><td>{esc(u['role'])}</td><td class='n'>0</td>"
                         f"<td>대응 없음</td><td class='n'>0</td><td>대응 없음</td><td>–</td>"
                         f"<td class='n'>{u['weight_A']}/{u['weight_B']}</td></tr>")
            for u in m["left_out"]:
                H.append(f"<tr><td>{esc(u['src'])}</td><td>–</td><td></td><td>null</td><td colspan='5'>"
                         f"{esc(u['reason'])}</td></tr>")
            H.append("</tbody></table>")
            if m["unmatched_gen"]:
                H.append(f"<p class='mut'>생성에만 있는 영역: {esc(', '.join(m['unmatched_gen']))}</p>")
            crops = tr.get("crops", {})
            for g in m["regions"]:
                s, c = crops.get("src", {}).get(g["src"]), crops.get("gen", {}).get(g["gen"])
                if s and c:
                    H.append(f"<div class='mut'>{esc(g['src'])} ↔ {esc(g['gen'])} · {esc(g['role'])}</div>"
                             f"<div class='crops'><a href='{rel(s)}'><img loading='lazy' src='{rel(s)}'></a>"
                             f"<a href='{rel(c)}'><img loading='lazy' src='{rel(c)}'></a></div>")
        elif st == "failed":
            H.append(f" · <a href='{rel(r['dir'] / 'error.txt')}'>error.txt</a>")
        H.append(image_columns([("원본", r["src"]), ("생성", r["gen"])], rel))
        H.append("</section>")
    H.append(f"</main><script>{JS}</script></html>")
    path = out / "report.html"
    path.write_text("\n".join(H), encoding="utf-8")
    return path
