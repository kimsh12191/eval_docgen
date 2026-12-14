"""Build <out>/report.html: M3 A (position roughly kept) and B (arrangement kept) per pair.

Per pair: the score line, the page summary (every defective chunk drawn on both pages with its number
and listed; amber where its position could not be read), then the details: the chunk table and the
chunk pairs whose arrangement changed.

Reads only what the pipeline wrote under <out> (inputs.jsonl, <pair_id>/run.json, m3.json, the stage
folders). Each pair shows its defects first: chunks whose position was not kept (A) and the chunks
counted out of order (B), with every disagreeing pair folded below.
No ground truth is involved.
"""
from __future__ import annotations

import html
from collections import Counter
from datetime import date
from pathlib import Path

from ..common.htmlkit import (CSS, JS, example_links, fmt, load_json, overall_line, page_overview, pair_ids, relpath, score_cells,
                              stage_links)
from ..common.scoring import describe, first_of, summary

EXTRA_CSS = """
.chunks td,.chunks th{font-size:13px}.scored{color:var(--pass)}.partial,.no_regions{color:var(--unk)}
.ok{color:var(--pass)}.bad{color:var(--fail)}
.overlay{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-top:10px}.overlay figure{margin:0}
tr.ooo td{background:rgba(198,40,40,.06)}
"""
STATE = {"found": "있음", "merged": "합쳐짐", "missing": "없음", "unknown": "위치 못 읽음 (결함)"}
REL = {"x": {"before": "왼쪽", "near-before": "왼쪽(경계)", "overlap": "가로 겹침", "near-after": "오른쪽(경계)",
             "after": "오른쪽"},
       "y": {"before": "위", "near-before": "위(경계)", "overlap": "세로 겹침", "near-after": "아래(경계)", "after": "아래"}}
NAMES = {"A": "A 위치", "B": "B 배치"}


def overall_of(m: dict) -> dict | None:
    """The result's overall block; results written before it existed get one from their counts."""
    if m.get("overall"):
        return m["overall"]
    if m.get("defects") is None:
        return None
    return summary({"A": m["A"].get("defects", 0), "B": m["B"].get("defects", 0)}, m.get("first_defect_score", 0.7))


def _status(r):
    return r["m3"]["status"] if r["m3"] else ("eval_error" if r["state"] == "failed" else r["state"])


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


def _overview_items(m: dict, ooo: set, num: dict) -> list[dict]:
    """Page summary items, numbered as in the chunk table."""
    items = []
    for c in m["chunks"]:
        if c["id"] not in num:
            continue
        a, unj = [], False
        if c["state"] == "missing":
            a.append("생성에 없음")
        elif c["state"] == "unknown" or c.get("position_kept") is None:
            a.append("생성에서 위치를 읽지 못함")
            unj = True
        elif not c.get("position_kept"):
            a.append("위치 바뀜" + (f" ({c['src_page']}→{c['gen_page']}쪽)" if c.get("page_changed") else ""))
        sub = " · ".join(x for x, on in (("A 위치", a), ("B 배치", c["id"] in ooo)) if on)
        text = ", ".join(a + (["다른 덩어리와의 순서 바뀜"] if c["id"] in ooo else []))
        items.append({"num": num[c["id"]], "kind": "unjudged" if unj and c["id"] not in ooo else "defect", "sub": sub,
                      "text": f"{c['role'] or c['evidence'] or c['id']}: {text}",
                      "src": [(c["src_page"], c["src_bbox"])] if c.get("src_bbox") else [],
                      "gen": [(c["gen_page"], c["gen_bbox"])] if c.get("gen_bbox") else [],
                      **({"only": "src"} if c["state"] == "missing" else {})})
    for e in m["extra"]:
        items.append({"num": num[e["id"]], "kind": "defect", "sub": "A 위치",
                      "text": f"{e['role'] or e['evidence'] or e['id']}: "
                              + ("중복" if e["kind"] == "duplicate" else "생성에만 있음 (원본 되묻기에서도 못 찾음)"),
                      "src": [], "gen": [(e["page"], e["bbox"])] if e.get("bbox") else [],
                      **({} if e["kind"] == "duplicate" else {"only": "gen"})})
    return sorted(items, key=lambda x: x["num"])


def _bad_first(m: dict, ooo: set) -> list[dict]:
    return sorted(m["chunks"], key=lambda c: (bool(c.get("position_kept")) and c["id"] not in ooo,))


def _numbering(m: dict, ooo: set) -> dict:
    """Defect numbers shared by the page summary and the chunk table: defective chunks, then extras."""
    num, k = {}, 0
    for c in _bad_first(m, ooo):
        if not c.get("position_kept") or c["id"] in ooo:
            k += 1
            num[c["id"]] = k
    for e in m["extra"]:
        k += 1
        num[e["id"]] = k
    return num


def page_items(r: dict) -> list[dict]:
    """One collected row's page summary items (htmlkit.page_overview format), numbered as in this report."""
    m = r.get("m3")
    if not m or m.get("status") == "no_regions":
        return []
    ooo = set(m["B"].get("out_of_order", []))
    return _overview_items(m, ooo, _numbering(m, ooo))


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
         "<p class='intro'>A는 블록이 원래 자리와 겹치는지, B는 블록 간 위아래와 좌우 관계가 유지됐는지 봅니다. 위치를 읽지 못한 블록은 A에 1건으로 세고 B의 관계 비교에서 제외합니다.</p>",
         "<details class='policy'><summary>판정과 계산 기준</summary>"
         "평가 대상이 있을 때 결함이 없으면 pass, 하나라도 있으면 fail입니다. "
         "eval_error는 점수가 없는 평가 실패입니다. error.txt에서 원인을 확인하세요.<br>"
         "각 항목의 결함 수를 더한 뒤 한 번에 점수로 바꿉니다. "
         f"{esc(describe(first_of(load_json(out / 'config.json'))))}</details>",
         example_links(rows, "m3", overall_of, NAMES),
         "<div class='filters'>" + "".join(f"<button data-s='{s}'>{s}</button>" for s in
                                           ["all", "fail", "pass", "no_regions", "eval_error", "pending"]) + "</div>",
         "<h2>전체 점수 (열 제목을 누르면 정렬)</h2><table><thead><tr>"
         "<th data-k>쌍</th><th data-k>판정</th><th data-k>종합 (결함)</th><th data-k>A 위치 (결함)</th>"
         "<th data-k>B 배치 (결함)</th><th data-k>없음</th><th data-k>생성에만</th><th data-k>합쳐짐</th>"
         "<th data-k>위치 못 읽음</th><th data-k>되묻기로 원본 확인</th><th data-k>쪽수</th><th data-k>쪽 이동</th></tr></thead><tbody>"]
    for r in rows:
        st, m = _status(r), r["m3"]
        if m:
            n = Counter(c["state"] for c in m["chunks"])
            nrec = len(m.get("recovered", []))
            cells = score_cells(None if st == "no_regions" else overall_of(m), ["A", "B"]) + [
                     (str(n["missing"]), n["missing"]), (str(len(m["extra"])), len(m["extra"])),
                     (str(n["merged"]), n["merged"]), (str(n["unknown"]), n["unknown"]), (str(nrec), nrec),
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
            if st == "eval_error":
                err = r["dir"] / "error.txt"
                first_line = err.read_text(encoding="utf-8").splitlines()[0] if err.exists() else ""
                H.append(f" · <a href='{rel(err)}'>error.txt</a><p class='mut'>{esc(first_line)}</p>")
            if r["dir"].is_dir():
                H.append(stage_links(r["dir"], rel))
            H.append("</section>")
            continue
        ooo = set(m["B"].get("out_of_order", []))
        H.append(f" · <a href='{rel(r['dir'] / 'm3.json')}'>m3.json</a> · <a href='{rel(r['dir'] / 'trace.json')}'>trace.json</a>")
        H.append(overall_line(overall_of(m), NAMES, m.get("first_defect_score", 0.7), st))
        if "defects" not in m:
            H.append("<p class='mut'>이 결과는 결함 곡선 이전 규칙으로 계산되었다. 다시 돌려야 같은 척도가 된다.</p>")
        name = {c["id"]: c["role"] or c["evidence"] or c["id"] for c in m["chunks"]}
        name.update({e["id"]: f"[생성에만] {e['role'] or e['evidence']}" for e in m["extra"]})
        bad_first = _bad_first(m, ooo)
        num = _numbering(m, ooo)
        dis = m["disagreeing_pairs"]
        involved = {cid for pair in dis for cid in pair["pair"]}
        if dis:
            chosen = ", ".join(name.get(cid, cid) for cid in sorted(ooo))
            method = ("관련 블록이 17개 이상이어서 충돌이 많은 순서로 고른 근사값입니다."
                      if len(involved) > 16 else "모든 충돌을 해소하는 최소 개수입니다.")
            H.append(f"<div class='explain'><b>표시 {len(num)}개 · A 위치 {m['A'].get('defects', '–')}건 "
                     f"+ B 배치 {len(ooo)}건</b><br>관계가 달라진 {len(dis)}쌍에서 "
                     f"선택한 블록({esc(chosen)})을 비교에서 빼면 충돌이 모두 사라집니다. {method} "
                     "같은 블록이 A와 B에 각각 집계될 수 있습니다. 선택된 블록만 움직였다는 뜻은 아닙니다.</div>")
        if m["A"].get("unknown"):
            H.append(f"<p class='unknown'>생성 위치 미확인 {len(m['A']['unknown'])}건을 A 결함에 포함했습니다.</p>")
        if st != "no_regions":
            H.append("<h3>페이지 요약</h3>" + page_overview(r["src"], r["gen"], _overview_items(m, ooo, num), rel))
        H.append("<h3>세부</h3>")
        H.append("<table class='chunks'><thead><tr><th>덩어리</th><th>역할</th><th>근거 문구</th><th>원본 쪽</th>"
                 "<th>생성</th><th>생성 쪽</th><th>위치 유지 (A)</th><th>순서 (B)</th><th>합계</th></tr></thead><tbody>")
        tag = lambda i: f"<span class='dno'>{num[i]}</span>" if i in num else ""
        for c in bad_first:
            kept = c.get("position_kept")
            mark = "–" if kept is None else ("<span class='ok'>예</span>" if kept else "<span class='bad'>아니오</span>")
            how = STATE[c["state"]] + (f" ({esc(name.get(c['with'], c['with']))}와)" if c["state"] == "merged" else "") + (
                f" · {esc(c['reason'])}" if c.get("reason") else "")
            if c.get("recovered"):
                how += " · <span class='mut'>원본에도 있음(되묻기)</span>"
            if c["id"] in ooo:
                order = "<span class='bad'>순서 바뀜 (결함)</span>"
            elif c["id"] in involved:
                order = "충돌 참여 · 별도 가산 없음"
            elif c["state"] not in ("found", "merged") or m["B"].get("paired_chunks", 2) < 2:
                order = "비교 제외"
            else:
                order = "관계 유지"
            count = int(not kept) + int(c["id"] in ooo)
            H.append(f"<tr{' class=ooo' if c['id'] in ooo else ''}><td>{tag(c['id'])}{esc(c['id'])}</td><td>{esc(c['role'])}</td><td>{esc(c['evidence'])}</td>"
                     f"<td class='n'>{c['src_page']}</td><td>{how}</td><td class='n{" bad" if c.get("page_changed") else ""}'>{c['gen_page'] or '–'}</td><td>{mark}</td><td>{order}</td><td>{count}건</td></tr>")
        for e in m["extra"]:
            H.append(f"<tr><td>{tag(e['id'])}{esc(e['id'])}</td><td>{esc(e['role'])}</td><td>{esc(e['evidence'])}</td><td>–</td>"
                     f"<td class='bad'>{'중복' if e['kind'] == 'duplicate' else '생성에만 있음 (원본 되묻기에서도 못 찾음)'}</td>"
                     f"<td class='n'>{e['page']}</td><td class='bad'>결함</td><td>비교 제외</td><td>1건</td></tr>")
        for e in m.get("recovered", []):
            if e["how"] == "unresolved":
                H.append(f"<tr><td>{esc(e['id'])}</td><td>{esc(e['role'])}</td><td>{esc(e['evidence'])}</td>"
                         f"<td class='n'>{e['src_page']}</td><td class='mut'>원본에도 있음(되묻기, 원본 경계 불명 · "
                         f"{esc(e.get('reason') or '')}): 점수에서 제외</td><td class='n'>{e['page']}</td><td>–</td><td>비교 제외</td><td>0건</td></tr>")
        H.append("</tbody></table>")
        if dis:
            H.append(f"<details class='conflicts'><summary><b>상대 구성이 바뀐 쌍</b> {len(dis)} "
                     f"(순서 바뀜으로 센 덩어리: {esc(', '.join(name.get(x, x) for x in sorted(ooo))) or '–'})</summary><ul>"
                     + "".join(f"<li>{esc(name.get(d['pair'][0], d['pair'][0]))} ↔ {esc(name.get(d['pair'][1], d['pair'][1]))}: "
                               f"원본 {_rel(d['source'])} → 생성 {_rel(d['generated'])}</li>" for d in dis) + "</ul></details>")
        moves = m.get("page_moves", [])
        if m["pages"].get("count_changed") or moves:
            H.append("<p class='bad'>페이지 변화: " + esc(" · ".join(
                ([f"쪽수 {m['pages']['src']}→{m['pages']['gen']}"] if m["pages"].get("count_changed") else [])
                + [f"{x['role'] or x['id']} {x['src_page']}→{x['gen_page']}쪽" for x in moves])) + "</p>")
        if m["source_unresolved"]:
            H.append("<p class='mut'>원본 판독 한계 (생성의 결함으로 세지 않음) — 원본에서 경계를 읽지 못한 덩어리: " + esc(", ".join(
                f"{u.get('role') or u.get('evidence')} ({u['page']}쪽)" for u in m["source_unresolved"])) + "</p>")
        H.append(stage_links(r["dir"], rel))
        H.append("</section>")
    H.append(f"</main><script>{JS}</script></html>")
    path = out / "report.html"
    path.write_text("\n".join(H), encoding="utf-8")
    return path
