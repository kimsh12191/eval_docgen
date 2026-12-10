"""Build <out>/report.html: M3 A (position roughly kept) and B (arrangement kept) per pair, the chunk
table, the chunk pairs whose arrangement changed, and the chunks drawn over the page images.

Reads only what the pipeline wrote under <out> (inputs.jsonl, <pair_id>/run.json, m3.json).
No ground truth is involved.
"""
from __future__ import annotations

import html
from collections import Counter
from datetime import date
from pathlib import Path

from ..common.htmlkit import CSS, JS, fmt, load_json, pair_ids, relpath

EXTRA_CSS = """
.chunks td,.chunks th{font-size:13px}.scored{color:var(--pass)}.partial,.no_regions{color:var(--unk)}
.ok{color:var(--pass)}.bad{color:var(--fail)}
.overlay{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-top:10px}.overlay figure{margin:0}
.ov{position:relative;margin-bottom:6px}.ov img{width:100%;height:auto;display:block;border:1px solid var(--line);background:#fff}
.ov svg{position:absolute;inset:0;width:100%;height:100%}
.ov rect{fill:none;stroke-width:3;vector-effect:non-scaling-stroke}.m{stroke:#1a7f37}.x{stroke:#c62828}.u{stroke:#9a6700;stroke-dasharray:6 4}
"""
STATE = {"found": "있음", "merged": "합쳐짐", "missing": "없음", "unknown": "판단 보류"}
REL = {"x": {"before": "왼쪽", "overlap": "가로 겹침", "after": "오른쪽"},
       "y": {"before": "위", "overlap": "세로 겹침", "after": "아래"}}


def _status(r):
    return r["m3"]["status"] if r["m3"] else r["state"]


def collect(out: Path) -> list[dict]:
    rows = []
    for pid in pair_ids(out):
        d = out / pid
        cfg = load_json(d / "run.json") or {}
        m3 = load_json(d / "m3.json")
        rows.append({"pair_id": pid, "dir": d, "src": cfg.get("src_images", []), "gen": cfg.get("cand_images", []),
                     "m3": m3, "state": "done" if m3 else ("failed" if (d / "error.txt").exists() else "pending")})
    return rows


def _rel(r: dict | None) -> str:
    return "없음" if r is None else f"{REL['y'][r['y']]}·{REL['x'][r['x']]}"


def _overlay(img: str, boxes: list[tuple[list, str, str]], rel) -> str:
    """boxes: (bbox 0-1000, css class, tooltip)."""
    esc = html.escape
    rects = "".join(f"<rect class='{c}' x='{b[0]}' y='{b[1]}' width='{b[2] - b[0]}' height='{b[3] - b[1]}'>"
                    f"<title>{esc(t)}</title></rect>" for b, c, t in boxes)
    return (f"<div class='ov'><a href='{rel(img)}'><img loading='lazy' src='{rel(img)}'></a>"
            f"<svg viewBox='0 0 1000 1000' preserveAspectRatio='none'>{rects}</svg></div>")


def render(out: Path) -> Path:
    out = Path(out).resolve()
    rows = collect(out)
    rel, esc = relpath(out), html.escape
    counts = Counter(_status(r) for r in rows)
    first = next((r["m3"] for r in rows if r["m3"]), {})
    H = ["<!doctype html><html lang='ko'><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>",
         f"<title>M3 결과 보고서</title><style>{CSS}{EXTRA_CSS}</style><main>",
         "<h1>M3 Global 결과 보고서</h1>",
         f"<p class='mut'>{date.today().isoformat()} · 쌍 {len(rows)}개 · 백엔드 {esc(str(first.get('backend')))} · "
         f"프롬프트 {esc(str(first.get('prompt_version')))} · 지표 {esc(str(first.get('engine')))}</p>",
         "<p>" + " · ".join(f"<span class='st {k}'>{k} {v}</span>" for k, v in sorted(counts.items())) + "</p>",
         "<p class='mut'>덩어리는 원본에서 정하고, 생성 문서에서 같은 덩어리를 찾는다. "
         "A: 덩어리 위치가 대략 유지됐는가(원본과 생성 영역이 겹치는 덩어리의 비율). "
         "B: 덩어리들의 상대 구성이 유지됐는가(두 덩어리 사이의 위·아래·왼쪽·오른쪽·겹침 관계가 같은 쌍의 비율). "
         "없는 덩어리와 생성에만 있는 덩어리는 A와 B 모두에서 실패로 센다. 여러 페이지는 위아래로 이어 붙여 본다.</p>",
         "<div class='filters'>" + "".join(f"<button data-s='{s}'>{s}</button>" for s in
                                           ["all", "scored", "partial", "no_regions", "pending", "failed"]) + "</div>",
         "<h2>전체 점수 (열 제목을 누르면 정렬)</h2><table><thead><tr>"
         "<th data-k>쌍</th><th data-k>상태</th><th data-k>A</th><th data-k>A 통과/전체</th><th data-k>B</th>"
         "<th data-k>B 일치/전체</th><th data-k>없음</th><th data-k>생성에만</th><th data-k>합쳐짐</th>"
         "<th data-k>판단 보류</th><th data-k>쪽수</th><th data-k>쪽 이동</th></tr></thead><tbody>"]
    for r in rows:
        st, m = _status(r), r["m3"]
        if m:
            n = Counter(c["state"] for c in m["chunks"])
            cells = [(fmt(m["A"]["score"]), m["A"]["score"]), (f"{m['A']['passed']}/{m['A']['total']}", m["A"]["passed"]),
                     (fmt(m["B"]["score"]), m["B"]["score"]),
                     (f"{m['B']['agreeing_pairs']}/{m['B']['pairs']}", m["B"]["agreeing_pairs"]),
                     (str(n["missing"]), n["missing"]), (str(len(m["extra"])), len(m["extra"])),
                     (str(n["merged"]), n["merged"]), (str(n["unknown"]), n["unknown"]),
                     (f"{m['pages']['src']}→{m['pages']['gen']}", m["pages"]["gen"]),
                     (str(len(m.get("page_moves", []))), len(m.get("page_moves", [])))]
        else:
            cells = [("–", None)] * 10
        H.append(f"<tr data-status='{st}'><td><a href='#{esc(r['pair_id'])}'>{esc(r['pair_id'])}</a></td>"
                 f"<td class='st {st}'>{st}</td>" + "".join(
                     f"<td class='n' data-v='{'-1' if v is None else v}'>{esc(c)}</td>" for c, v in cells) + "</tr>")
    H.append("</tbody></table><h2>쌍별 상세</h2>")
    for r in rows:
        st, m = _status(r), r["m3"]
        H.append(f"<section class='card' id='{esc(r['pair_id'])}' data-status='{st}'>"
                 f"<b>{esc(r['pair_id'])}</b> · <span class='st {st}'>{st}</span>")
        if not m:
            if st == "failed":
                H.append(f" · <a href='{rel(r['dir'] / 'error.txt')}'>error.txt</a>")
            H.append("</section>")
            continue
        H.append(f" · A {fmt(m['A']['score'])} · B {fmt(m['B']['score'])} · <a href='{rel(r['dir'] / 'm3.json')}'>m3.json</a>")
        name = {c["id"]: c["role"] or c["evidence"] or c["id"] for c in m["chunks"]}
        name.update({e["id"]: f"[생성에만] {e['role'] or e['evidence']}" for e in m["extra"]})
        H.append("<table class='chunks'><thead><tr><th>덩어리</th><th>역할</th><th>근거 문구</th><th>원본 쪽</th>"
                 "<th>생성</th><th>생성 쪽</th><th>위치 유지</th></tr></thead><tbody>")
        for c in m["chunks"]:
            kept = c.get("position_kept")
            mark = "–" if kept is None else ("<span class='ok'>예</span>" if kept else "<span class='bad'>아니오</span>")
            how = STATE[c["state"]] + (f" ({esc(name.get(c['with'], c['with']))}와)" if c["state"] == "merged" else "") + (
                f" · {esc(c['reason'])}" if c.get("reason") else "")
            H.append(f"<tr><td>{esc(c['id'])}</td><td>{esc(c['role'])}</td><td>{esc(c['evidence'])}</td>"
                     f"<td class='n'>{c['src_page']}</td><td>{how}</td><td class='n{" bad" if c.get("page_changed") else ""}'>{c['gen_page'] or '–'}</td><td>{mark}</td></tr>")
        for e in m["extra"]:
            H.append(f"<tr><td>{esc(e['id'])}</td><td>{esc(e['role'])}</td><td>{esc(e['evidence'])}</td><td>–</td>"
                     f"<td class='bad'>{'중복' if e['kind'] == 'duplicate' else '생성에만 있음'}</td>"
                     f"<td class='n'>{e['page']}</td><td>–</td></tr>")
        H.append("</tbody></table>")
        dis = m["disagreeing_pairs"]
        if dis:
            H.append(f"<p><b>상대 구성이 바뀐 쌍</b> {len(dis)}</p><ul>" + "".join(
                f"<li>{esc(name.get(d['pair'][0], d['pair'][0]))} ↔ {esc(name.get(d['pair'][1], d['pair'][1]))}: "
                f"원본 {_rel(d['source'])} → 생성 {_rel(d['generated'])}</li>" for d in dis[:15])
                + (f"<li class='mut'>… 외 {len(dis) - 15}</li>" if len(dis) > 15 else "") + "</ul>")
        moves = m.get("page_moves", [])
        if m["pages"].get("count_changed") or moves:
            H.append("<p class='bad'>페이지 변화: " + esc(" · ".join(
                ([f"쪽수 {m['pages']['src']}→{m['pages']['gen']}"] if m["pages"].get("count_changed") else [])
                + [f"{x['role'] or x['id']} {x['src_page']}→{x['gen_page']}쪽" for x in moves])) + "</p>")
        if m["source_unresolved"]:
            H.append("<p class='mut'>원본에서 경계를 읽지 못한 덩어리: " + esc(", ".join(
                f"{u.get('role') or u.get('evidence')} ({u['page']}쪽)" for u in m["source_unresolved"])) + "</p>")
        H.append("<p class='mut'>초록: 위치 유지 · 빨강: 위치 바뀜, 없음, 생성에만 있음 · 점선: 판단 보류</p><div class='overlay'>")
        cls = {c["id"]: ("u" if c["state"] == "unknown" else "m" if c.get("position_kept") else "x") for c in m["chunks"]}
        src_boxes, gen_boxes = {}, {}
        for c in m["chunks"]:
            tip = f"{c['id']} {c['role']}"
            src_boxes.setdefault(c["src_page"], []).append((c["src_bbox"], cls[c["id"]], tip))
            if c["gen_bbox"]:
                gen_boxes.setdefault(c["gen_page"], []).append((c["gen_bbox"], cls[c["id"]], tip))
        for e in m["extra"]:
            gen_boxes.setdefault(e["page"], []).append((e["bbox"], "x", f"{e['id']} {e['role']}"))
        H.append("<figure><figcaption class='mut'>원본</figcaption>")
        for n, img in enumerate(r["src"], 1):
            H.append(_overlay(img, src_boxes.get(n, []), rel))
        H.append("</figure><figure><figcaption class='mut'>생성</figcaption>")
        for n, img in enumerate(r["gen"], 1):
            H.append(_overlay(img, gen_boxes.get(n, []), rel))
        H.append("</figure></div></section>")
    H.append(f"</main><script>{JS}</script></html>")
    path = out / "report.html"
    path.write_text("\n".join(H), encoding="utf-8")
    return path
