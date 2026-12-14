"""Build <out>/report.html: M3 A (position roughly kept) and B (arrangement kept) per pair, the chunk
table, the chunk pairs whose arrangement changed, and the chunks drawn over the page images.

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

from ..common.htmlkit import (CSS, JS, diff_note, fmt, load_json, overall_line, overlay, pair_ids,
                              pixel_diff_boxes, relpath, score_cells, stage_links)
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
         "종합점수 = A·B 결함 합계의 곡선이고, 세부점수 A·B는 각자의 결함 수로 낸다. "
         "A 결함: 위치가 유지되지 않은 덩어리(원본과 생성 영역이 겹치지 않음, 없음, 위치를 읽지 못함)와 생성에만 있는 덩어리의 수. "
         "생성에만 있다고 나온 덩어리는 원본 이미지에서 한 번 더 찾고(되묻기), 원본에도 있으면 결함에서 뺀다. "
         "B 결함: 상대 구성(위·아래·왼쪽·오른쪽·겹침)이 바뀐 쌍을 모두 없애려면 빼야 하는 가장 적은 덩어리 수. "
         "덩어리 하나가 자리를 바꾸면 그 덩어리와 얽힌 쌍이 여러 개 바뀌어도 결함 1개다. "
         "겹침 비율이 경계 구간(기본 0.4–0.6)에 있으면 '경계'로 보고 겹침·같은 방향 어느 쪽과도 일치로 본다. "
         "판정은 결함이 하나라도 있으면 fail. 여러 페이지는 위아래로 이어 붙여 본다. "
         "eval_error는 모델 호출이 실패한 쌍으로, 점수 없이 다시 돌려야 한다.<br>"
         f"{esc(describe(first_of(load_json(out / 'config.json'))))}</p>",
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
            cells = score_cells(overall_of(m), ["A", "B"]) + [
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
        H.append(overall_line(overall_of(m), NAMES))
        if "defects" not in m:
            H.append("<p class='mut'>이 결과는 결함 곡선 이전 규칙으로 계산되었다. 다시 돌려야 같은 척도가 된다.</p>")
        name = {c["id"]: c["role"] or c["evidence"] or c["id"] for c in m["chunks"]}
        name.update({e["id"]: f"[생성에만] {e['role'] or e['evidence']}" for e in m["extra"]})
        H.append("<table class='chunks'><thead><tr><th>덩어리</th><th>역할</th><th>근거 문구</th><th>원본 쪽</th>"
                 "<th>생성</th><th>생성 쪽</th><th>위치 유지 (A)</th><th>순서 (B)</th></tr></thead><tbody>")
        bad_first = sorted(m["chunks"], key=lambda c: (bool(c.get("position_kept")) and c["id"] not in ooo,))
        num, k = {}, 0
        for c in bad_first:
            if not c.get("position_kept") or c["id"] in ooo:
                k += 1
                num[c["id"]] = k
        for e in m["extra"]:
            k += 1
            num[e["id"]] = k
        tag = lambda i: f"<span class='dno'>{num[i]}</span>" if i in num else ""
        for c in bad_first:
            kept = c.get("position_kept")
            mark = "–" if kept is None else ("<span class='ok'>예</span>" if kept else "<span class='bad'>아니오</span>")
            how = STATE[c["state"]] + (f" ({esc(name.get(c['with'], c['with']))}와)" if c["state"] == "merged" else "") + (
                f" · {esc(c['reason'])}" if c.get("reason") else "")
            if c.get("recovered"):
                how += " · <span class='mut'>원본에도 있음(되묻기)</span>"
            order = "<span class='bad'>순서 바뀜 (결함)</span>" if c["id"] in ooo else "–"
            H.append(f"<tr{' class=ooo' if c['id'] in ooo else ''}><td>{tag(c['id'])}{esc(c['id'])}</td><td>{esc(c['role'])}</td><td>{esc(c['evidence'])}</td>"
                     f"<td class='n'>{c['src_page']}</td><td>{how}</td><td class='n{" bad" if c.get("page_changed") else ""}'>{c['gen_page'] or '–'}</td><td>{mark}</td><td>{order}</td></tr>")
        for e in m["extra"]:
            H.append(f"<tr><td>{tag(e['id'])}{esc(e['id'])}</td><td>{esc(e['role'])}</td><td>{esc(e['evidence'])}</td><td>–</td>"
                     f"<td class='bad'>{'중복' if e['kind'] == 'duplicate' else '생성에만 있음 (원본 되묻기에서도 못 찾음)'}</td>"
                     f"<td class='n'>{e['page']}</td><td class='bad'>결함</td><td>–</td></tr>")
        for e in m.get("recovered", []):
            if e["how"] == "unresolved":
                H.append(f"<tr><td>{esc(e['id'])}</td><td>{esc(e['role'])}</td><td>{esc(e['evidence'])}</td>"
                         f"<td class='n'>{e['src_page']}</td><td class='mut'>원본에도 있음(되묻기, 원본 경계 불명 · "
                         f"{esc(e.get('reason') or '')}): 점수에서 제외</td><td class='n'>{e['page']}</td><td>–</td><td>–</td></tr>")
        H.append("</tbody></table>")
        dis = m["disagreeing_pairs"]
        if dis:
            H.append(f"<details><summary><b>상대 구성이 바뀐 쌍</b> {len(dis)} "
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
        H.append("<p class='mut'>초록: 위치 유지 · 빨강(번호 = 표의 결함 번호): 위치 바뀜, 없음, 생성에만 있음, 순서 바뀜 · "
                 "주황 점선: 위치를 읽지 못함</p>")
        diffs = {n: pixel_diff_boxes(s_img, g_img) for n, (s_img, g_img) in enumerate(zip(r["src"], r["gen"]), 1)}
        known = [v for v in diffs.values() if v is not None]
        H.append(diff_note(sum(len(v) for v in known) if known else None))
        H.append("<div class='overlay'>")
        cls = {c["id"]: ("u" if c["state"] == "unknown" else "m" if c.get("position_kept") and c["id"] not in ooo
                         else "x") for c in m["chunks"]}
        src_boxes, gen_boxes = {}, {}
        for c in m["chunks"]:
            tip = f"{c['id']} {c['role']}"
            src_boxes.setdefault(c["src_page"], []).append((c["src_bbox"], cls[c["id"]], tip, num.get(c["id"])))
            if c["gen_bbox"]:
                gen_boxes.setdefault(c["gen_page"], []).append((c["gen_bbox"], cls[c["id"]], tip, num.get(c["id"])))
        for e in m["extra"]:
            gen_boxes.setdefault(e["page"], []).append((e["bbox"], "x", f"{e['id']} {e['role']}", num.get(e["id"])))
        for n, v in diffs.items():
            for b in v or []:
                src_boxes.setdefault(n, []).insert(0, (b, "d", "이미지 차이(참고)"))
                gen_boxes.setdefault(n, []).insert(0, (b, "d", "이미지 차이(참고)"))
        H.append("<figure><figcaption class='mut'>원본</figcaption>")
        for n, img in enumerate(r["src"], 1):
            H.append(overlay(img, src_boxes.get(n, []), rel))
        H.append("</figure><figure><figcaption class='mut'>생성</figcaption>")
        for n, img in enumerate(r["gen"], 1):
            H.append(overlay(img, gen_boxes.get(n, []), rel))
        H.append("</figure></div>")
        H.append(stage_links(r["dir"], rel))
        H.append("</section>")
    H.append(f"</main><script>{JS}</script></html>")
    path = out / "report.html"
    path.write_text("\n".join(H), encoding="utf-8")
    return path
