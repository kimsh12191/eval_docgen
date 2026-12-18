"""Build <out>/report.html: per-pair M2 defects, scores, and the evidence behind each defect.

Per pair: the score line, the page summary (every defect drawn on both pages with its number and
listed; amber where the evaluator could not judge), then the details: the region table (defects per
region, worst first), then per region its two crops with the label points drawn on them (red:
unpaired, moved or outside the frame; amber: region cut off), the label defects (an unpaired label
with the verification statement that it is missing from the other image, and its answer), and the
structural events with the verification statement, answer and evidence. Folded links to every
stage's request.md / response.txt follow.

Reads only what the pipeline wrote under <out> (inputs.jsonl, <pair_id>/run.json, m2.json,
trace.json, config.json). No ground truth is involved.
"""
from __future__ import annotations

import html
from collections import Counter
from datetime import date
from pathlib import Path

from ..common.htmlkit import (CSS, JS, example_links, fmt, load_json, overall_line, page_overview, pair_ids, relpath, score_cells,
                              stage_links)
from . import calc
from ..common.scoring import describe, first_of, summary

NAMES = {"A": "A 라벨", "B": "B 셀 구조"}


def overall_of(m: dict) -> dict | None:
    """The result's overall block; results written before it existed get one from their counts."""
    if m.get("overall"):
        return m["overall"]
    if "defects" not in m:
        return None
    d = m["document"]
    return summary({"A": d["A"]["defects"], "B": d["B"]["defects"]}, m.get("first_defect_score", 0.7))

ESC = html.escape
EXTRA_CSS = """
.regions td,.regions th{font-size:13px}.crops{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin:8px 0 6px}
.crops figure{margin:0}.pts{position:relative}.pts img{width:100%;display:block;border:1px solid var(--line);border-radius:4px;background:#fff}
.pt{position:absolute;width:10px;height:10px;margin:-5px 0 0 -5px;border-radius:50%;border:2px solid #fff;box-shadow:0 0 0 1px #0006}
.pt.ok{background:#1a7f37}.pt.bad{background:#c62828}.pt.unj{background:#9a6700}.no_regions{color:var(--mut)}
.cell-marks{position:absolute;inset:0;width:100%;height:100%;pointer-events:none}
.cell-marks rect{vector-effect:non-scaling-stroke;stroke-width:2;fill-opacity:.09}
.cell-marks .src{stroke:#1262bc;fill:#1262bc;stroke-dasharray:5 2}
.cell-marks .gen{stroke:#c62828;fill:#c62828}
.cell-marks .unclear{stroke:#a26200;fill:#a26200;stroke-dasharray:4 2}
.region{border-top:1px solid var(--line);margin-top:12px;padding-top:8px}.region ul{margin:4px 0;padding-left:18px}
"""
STATUS = ["all", "fail", "pass", "no_regions", "eval_error", "pending"]
EVENT = {"split": "분할", "merge": "병합", "repartition": "재구획"}
ANSWER = {"true": "참", "false": "거짓", "unknown": "판단 못 함"}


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
                     "state": "done" if m2 else ("eval_error" if (d / "error.txt").exists() else "pending")})
    return rows


def _cell_marks(read, events, side):
    """Use the actual cell spans, including merged cells, in crop coordinates."""
    grid = read.get("grid") or {}
    if not events or grid.get("kind") != "grid":
        return "", {}
    try:
        boxes = calc.validate(grid)
    except (ValueError, KeyError, TypeError, IndexError):
        return "", {}
    xs, ys = grid["x_edges"], grid["y_edges"]
    marks, names = [], {}
    key = "reference" if side == "src" else "candidate"
    for i, event in enumerate(events, 1):
        cells = event.get(key) or []
        if not event.get("defect", True) or not cells or not all(c in boxes for c in cells):
            continue
        desc = []
        for x, y, right, bottom in sorted(boxes[c] for c in cells):
            left, top = xs[x], ys[y]
            width, height = xs[right] - left, ys[bottom] - top
            header = next((l.get("text") for l in read.get("labels", []) if l.get("p")
                           and left <= l["p"][0] < xs[right] and ys[0] <= l["p"][1] < ys[1]), "")
            pos = f"{y+1}행 {x+1}열" + (f" ({header})" if header else "")
            desc.append(pos)
            cls = "unclear" if event.get("answer") == "unknown" else side
            marks.append(f"<rect class='{cls}' x='{left}' y='{top}' width='{width}' height='{height}'>"
                         f"<title>{i} · {ESC(pos)}</title></rect>")
        names[i] = ", ".join(desc)
    if not marks:
        return "", names
    return ("<svg class='cell-marks' viewBox='0 0 1000 1000' preserveAspectRatio='none'>"
            + "".join(marks) + "</svg>"), names


def _points(img: str | None, pts: list[tuple[list, str, str]], rel, marks="", title="") -> str:
    """A crop with label points (0-1000 of the crop) drawn as dots: ok green, bad red, unj amber
    (the region could not be judged)."""
    if not img:
        return "<figure><span class='mut'>crop 없음</span></figure>"
    dots = "".join(f"<span class='pt {cls}' style='left:{p[0] / 10:.1f}%;top:{p[1] / 10:.1f}%' "
                   f"title='{ESC(t)}'></span>" for p, cls, t in pts if p and len(p) == 2)
    return f"<figure><figcaption>{title}</figcaption><div class='pts'><a href='{rel(img)}'><img loading='lazy' src='{rel(img)}'></a>{marks}{dots}</div></figure>"


def _label_points(g: dict, tr: dict) -> tuple[list, list]:
    """(source points, generated points) of one paired region: bad = unpaired / moved / outside;
    every point is unj (amber) when the region's labels could not be judged (region cut off)."""
    reads = tr.get("reads", {})
    sr, gr = reads.get("src", {}).get(g["src"]) or {}, reads.get("gen", {}).get(g["gen"]) or {}
    pairs = (tr.get("alignments", {}).get(f"{g['src']}__{g['gen']}") or {}).get("labels", [])
    A = g["A"]
    disp = {n["id"]: n["displacement"] for n in A.get("nodes", []) or []}
    shift = A.get("shift_threshold", 1)
    bad_s, bad_g, paired_s, paired_g = set(), set(), set(), set()
    for k, (s, t) in enumerate(pairs):
        paired_s.add(s)
        paired_g.add(t)
        d = disp.get(f"n{k}")
        if d is None or d > shift:                     # outside the frame (dropped) or moved
            bad_s.add(s)
            bad_g.add(t)
    found = {(f["side"], f["text"]) for f in A.get("found_other_side", [])}   # in both images: V refuted
    unj = A.get("unjudged") or A.get("status") == "partial"
    cls = lambda bad: "unj" if unj else ("bad" if bad else "ok")
    sp = [(l.get("p"), cls(l["id"] in bad_s or (l["id"] not in paired_s and ("src", l.get("text")) not in found)),
           l.get("text", "")) for l in sr.get("labels", [])]
    gp = [(l.get("p"), cls(l["id"] in bad_g or (l["id"] not in paired_g and ("gen", l.get("text")) not in found)),
           l.get("text", "")) for l in gr.get("labels", [])]
    return sp, gp


def _region_detail(g: dict, tr: dict, rel, number=None) -> str:
    A, B = g["A"], g["B"]
    crops = tr.get("crops", {})
    stmt = {s["qid"]: s["text"] for s in tr.get("statements", [])}
    sp, gp = _label_points(g, tr)
    events = B.get("events") or []
    reads = tr.get("reads") or {}
    sm, sn = _cell_marks(reads.get("src", {}).get(g["src"]) or {}, events, "src")
    gm, gn = _cell_marks(reads.get("gen", {}).get(g["gen"]) or {}, events, "gen")
    attr = f" data-region-no='{number}'" if number else ""
    H = [f"<div class='region'{attr}><b>{ESC(g['src'])} ↔ {ESC(g['gen'])}</b> · {ESC(g['role'])} · "
         f"A 결함 {A.get('defects', '–')} · B 결함 {B.get('defects', '–')}"
         + (f"<br><span class='mut'>대응 근거: {ESC(str(g['evidence']))}</span>" if g.get("evidence") else ""),
         "<div class='crops'>" + _points(crops.get("src", {}).get(g["src"]), sp, rel, sm, "원본")
         + _points(crops.get("gen", {}).get(g["gen"]), gp, rel, gm, "생성본") + "</div>"]
    if sm or gm:
        H.append("<p class='mut'>셀 경계 · 원본 파란 점선 / 생성본 빨간 실선 / 판단 불가 주황 점선. "
                 "행과 열은 머리글을 포함해 1부터 셉니다. 점은 라벨 위치입니다.</p>")
    items = []
    if A.get("unjudged") or A.get("status") == "partial":
        items.append(f"<span class='unknown'>A 판단 불가</span> (평가기가 판단하지 못함, 규칙상 결함 1): {ESC(A.get('reason', ''))}")
    if "label_checks" in A:
        for c in A["label_checks"]:
            own, other = ("원본", "생성") if c["side"] == "src" else ("생성", "원본")
            verdict = ("<span class='bad'>결함</span>" if c["defect"]
                       else f"<span class='ok'>결함 아님 ({other}에도 있음, V가 반박)</span>")
            q = f"<br><span class='mut'>명제: {ESC(stmt.get(c['qid'], ''))}</span>" if c["qid"] in stmt else ""
            items.append(f"{own} 라벨 “{ESC(c['text'])}”: {other} 판독에 짝 없음 · V: "
                         f"{ANSWER.get(c['answer'], c['answer'])}" + (f" — {ESC(c['evidence'])}" if c["evidence"] else "")
                         + f" · {verdict}{q}")
        checked = {(c["side"], c["text"]) for c in A["label_checks"]}
    else:
        checked = set()
    items += [f"원본 라벨 “{ESC(x)}”: 생성에 짝 없음 · V: 검증 안 함" for x in A.get("unpaired_src", [])
              if ("src", x) not in checked]
    items += [f"생성 라벨 “{ESC(x)}”: 원본에 짝 없음 · V: 검증 안 함" for x in A.get("unpaired_gen", [])
              if ("gen", x) not in checked]
    items += [f"“{ESC(x['labels'][0])}” 위치 이동 {x['displacement']:.6g} (기준 {A.get('shift_threshold', 0):g} 초과)"
              for x in A.get("shifted", [])]
    items += [f"“{ESC(s)}”/“{ESC(t)}”: 영역 밖에 있음" for s, t in A.get("outside_frame", [])]
    if B.get("unjudged"):
        items.append(f"<span class='unknown'>B 판단 불가</span> (평가기가 판단하지 못함, 규칙상 결함 1): "
                     f"{ESC(B.get('status', ''))} {ESC(B.get('reason', ''))}")
    if B.get("status") == "representation_changed":
        items.append(f"B 표현 바뀜 (표 ↔ 비표): 결함 {B.get('defects')}")
    for i, e in enumerate(events, 1):
        verdict = ("<span class='bad'>결함</span>" if e.get("defect", True) else "<span class='ok'>결함 아님 (V가 반박)</span>")
        v = (f" · V: {ANSWER.get(e.get('answer'), e.get('answer'))}"
             + (f" — {ESC(e['evidence'])}" if e.get("evidence") else "")) if "answer" in e else " · V: 검증 안 함"
        q = f"<br><span class='mut'>명제: {ESC(stmt.get(e.get('qid'), ''))}</span>" if e.get("qid") in stmt else ""
        if e.get("defect", True):
            location = (f"{ESC(sn[i])} → {ESC(gn[i])}" if i in sn and i in gn
                        else "셀 좌표가 부족해 영역 단위로 표시합니다")
            items.append(f"<b>{i} · {ESC(EVENT.get(e['kind'], e['kind']))} · {location}</b>")
        items.append(f"{EVENT.get(e['kind'], e['kind'])}: 원본 셀 {ESC(', '.join(e['reference']))} → 생성 셀 "
                     f"{ESC(', '.join(e['candidate']))}{v} · {verdict}{q}")
    H.append("<ul>" + "".join(f"<li>{x}</li>" for x in items) + "</ul>" if items
             else "<p class='mut'>이 영역은 결함 없음</p>")
    H.append(f"<p class='mut'>진단: A raw {fmt(A.get('raw'))} · B raw {fmt(B.get('raw'))}"
             f" (셀 F1 {fmt(B.get('cell_f1'))}, 인접 F1 {fmt(B.get('adjacency_f1'))})</p></div>")
    return "".join(H)


def _region_text(g: dict) -> tuple[str, str, bool]:
    """(sub-score name, short description, only unjudged) of a paired region's defects."""
    A, B = g["A"], g["B"]
    a, b = [], []
    if A.get("unjudged") or A.get("status") == "partial":
        a.append("영역이 잘려 판단 불가")
    n = len(A.get("unpaired_src", [])) + len(A.get("unpaired_gen", []))
    if n:
        a.append(f"짝 없는 라벨 {n}")
    if A.get("shifted"):
        a.append(f"위치 이동 {len(A['shifted'])}")
    if A.get("outside_frame"):
        a.append(f"영역 밖 라벨 {len(A['outside_frame'])}")
    if B.get("unjudged"):
        b.append("격자 판단 불가")
    if B.get("status") == "representation_changed":
        b.append(f"표 ↔ 비표 (셀 {B.get('defects')})")
    kinds = Counter(e["kind"] for e in B.get("events") or [] if e.get("defect", True))
    b += [f"{EVENT.get(k, k)} {v}" for k, v in kinds.items()]
    sub = " · ".join(x for x, ys in (("A 라벨", a), ("B 셀 구조", b)) if ys)
    real = (A.get("defects", 0) - (1 if A.get("unjudged") else 0)) + (B.get("defects", 0) - (1 if B.get("unjudged") else 0))
    return sub, " / ".join(x for x in ("A: " + ", ".join(a) if a else "", "B: " + ", ".join(b) if b else "") if x), not real


def _overview_items(m: dict, tr: dict, num: dict) -> list[dict]:
    """Page summary items, numbered as in the region table: region boxes from the layouts."""
    lay = tr.get("layouts", {})
    box = {side: {reg["id"]: (reg["page"], reg["bbox"]) for reg in (lay.get(side) or {}).get("regions", [])}
           for side in ("src", "gen")}
    at = lambda side, i: [box[side][i]] if i in box[side] else []
    items = []
    for g in m["regions"]:
        if ("src", g["src"]) in num:
            sub, text, unj = _region_text(g)
            items.append({"num": num[("src", g["src"])], "kind": "unjudged" if unj else "defect", "sub": sub,
                          "text": f"{g['role']}: {text}", "src": at("src", g["src"]), "gen": at("gen", g["gen"])})
    for u in m["unmatched_src"]:
        items.append({"num": num[("src", u["src"])], "sub": "A 라벨 · B 셀 구조", "kind": "defect",
                      "text": f"{u['role']}: 생성에 대응 영역 없음", "src": at("src", u["src"]), "gen": [], "only": "src"})
    for u in m.get("unmatched_gen", []):
        if isinstance(u, dict):
            items.append({"num": num[("gen", u["gen"])], "sub": "A 라벨 · B 셀 구조", "kind": "defect",
                          "text": f"{u.get('role', '')}: 원본에 대응 영역 없음", "src": [], "gen": at("gen", u["gen"]),
                          "only": "gen"})
    for u in m.get("ambiguous", []):
        items.append({"num": num[("src", u["src"])], "sub": "A 라벨 · B 셀 구조", "kind": "unjudged",
                      "text": f"{u.get('role', '')}: 생성의 어느 영역과 짝인지 판단 불가",
                      "src": at("src", u["src"]), "gen": [p for x in u.get("gen", []) for p in at("gen", x)]})
    for i, u in enumerate(m.get("generated_unreadable", [])):
        bb = u.get("bbox")
        items.append({"num": num[("unreadable", i)], "sub": "A 라벨", "kind": "defect",
                      "text": f"생성 페이지에서 읽을 수 없는 곳: {u.get('reason', '')}", "src": [],
                      "gen": [(u.get("page"), bb)] if bb else []})
    return sorted(items, key=lambda x: x["num"])


def _numbering(m: dict) -> dict:
    """Defect numbers shared by the page summary and the region table: worst region first."""
    num, k = {}, 0
    for g in sorted(m["regions"], key=lambda g: -(g["A"].get("defects", 0) + g["B"].get("defects", 0))):
        if g["A"].get("defects", 0) + g["B"].get("defects", 0):
            k += 1
            num[("src", g["src"])] = k
    for u in list(m["unmatched_src"]) + list(m.get("ambiguous", [])):
        k += 1
        num[("src", u["src"])] = k
    for u in m.get("unmatched_gen", []):
        if isinstance(u, dict):
            k += 1
            num[("gen", u["gen"])] = k
    for i, _ in enumerate(m.get("generated_unreadable", [])):
        k += 1
        num[("unreadable", i)] = k
    return num


def page_items(r: dict) -> list[dict]:
    """One collected row's page summary items (htmlkit.page_overview format), numbered as in this report."""
    m = r.get("m2")
    if not m or "defects" not in m or m.get("status") == "no_regions":
        return []
    return _overview_items(m, r["trace"], _numbering(m))


def render(out: Path) -> Path:
    out = Path(out).resolve()
    rows = collect(out)
    rel = relpath(out)
    counts = Counter(_status(r) for r in rows)
    first = next((r["m2"] for r in rows if r["m2"]), {})
    H = ["<!doctype html><html lang='ko'><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>",
         f"<title>M2 결과 보고서</title><style>{CSS}{EXTRA_CSS}</style><main>",
         "<h1>M2 Local 결과 보고서</h1>",
         f"<p class='mut'>{date.today().isoformat()} · 쌍 {len(rows)}개 · 백엔드 {ESC(str(first.get('backend')))} · "
         f"프롬프트 {ESC(str(first.get('prompt_version')))}</p>",
         "<p>" + " · ".join(f"<span class='st {k}'>{k} {v}</span>" for k, v in sorted(counts.items())) + "</p>",
         "<p class='intro'>표 안에서 라벨이 사라지거나 추가됐는지, 허용 범위를 초과해 이동했는지 확인합니다. 셀이 갈라지거나 합쳐진 경우에는 구조 변화 한 번을 1건으로 셉니다. 영역이 잘리면 A와 B에 각각 1건씩 더합니다.</p>",
         "<details class='policy'><summary>판정과 계산 기준</summary>"
         "평가 대상이 있을 때 결함이 없으면 pass, 하나라도 있으면 fail입니다. "
         "eval_error는 점수가 없는 평가 실패입니다. error.txt에서 원인을 확인하세요.<br>"
         "각 항목의 결함 수를 더한 뒤 한 번에 점수로 바꿉니다. "
         f"{ESC(describe(first_of(load_json(out / 'config.json'))))}</details>",
         example_links(rows, "m2", overall_of, NAMES),
         "<div class='filters'>" + "".join(f"<button data-s='{s}'>{s}</button>" for s in STATUS) + "</div>",
         "<h2>전체 점수 (열 제목을 누르면 정렬)</h2><table><thead><tr>"
         "<th data-k>쌍</th><th data-k>판정</th><th data-k>종합 (결함)</th><th data-k>A 라벨 (결함)</th>"
         "<th data-k>B 셀 구조 (결함)</th><th data-k>결함 많은 영역</th><th data-k>영역 짝/미대응</th>"
         "</tr></thead><tbody>"]
    for r in rows:
        st, m = _status(r), r["m2"]
        if m and "defects" in m:
            A, B = m["document"]["A"], m["document"]["B"]
            worst = max((A.get("worst_region") or {}, B.get("worst_region") or {}), key=lambda w: w.get("defects", 0))
            sc = score_cells(None if st == "no_regions" else overall_of(m), ["A", "B"])
            cells = [c for c, _ in sc] + [f"{worst.get('id', '–')} {worst.get('defects', '')}",
                                          f"{len(m['regions'])}/{len(m['unmatched_src'])}+{len(m['unmatched_gen'])}"]
            sort = [v for _, v in sc] + [worst.get("defects"), len(m["regions"])]
        else:
            cells, sort = ["–"] * 5, [None] * 5
        tds = "".join(f"<td class='n' data-v='{'-1' if v is None else v}'>{ESC(str(c))}</td>" for c, v in zip(cells, sort))
        H.append(f"<tr data-status='{st}'><td><a href='#{ESC(r['pair_id'])}'>{ESC(r['pair_id'])}</a></td>"
                 f"<td class='st {st}'>{st}</td>{tds}</tr>")
    H.append("</tbody></table><h2>쌍별 상세</h2>")
    for r in rows:
        st, m, tr = _status(r), r["m2"], r["trace"]
        H.append(f"<section class='card' id='{ESC(r['pair_id'])}' data-status='{st}'>"
                 f"<p class='summary-line'><b>{ESC(r['pair_id'])}</b> · <span class='st {st}'>{st}</span>")
        if m and "defects" not in m:
            H.append(f" · <a href='{rel(r['dir'] / 'm2.json')}'>m2.json</a></p><p class='mut'>이 결과는 결함 곡선 "
                     "이전 규칙으로 계산되었다. 다시 돌려야 이 보고서에 나온다.</p>")
        elif m:
            A, B = m["document"]["A"], m["document"]["B"]
            H.append(f" · <a href='{rel(r['dir'] / 'm2.json')}'>m2.json</a> · "
                     f"<a href='{rel(r['dir'] / 'trace.json')}'>trace.json</a></p>")
            H.append(overall_line(overall_of(m), NAMES, m.get("first_defect_score", 0.7), st))
            checks = [c for g in m["regions"] for c in
                      ((g["A"].get("label_checks") or []) + (g["B"].get("events") or [])) if "answer" in c]
            unsure = sum(c["answer"] == "unknown" for c in checks)
            skipped = sum(bool(g[key].get("unjudged")) for g in m["regions"] for key in ("A", "B"))
            skipped += 2 * len(m.get("ambiguous", [])) + len(m.get("generated_unreadable", []))
            if checks or skipped:
                removed = sum(c["answer"] == "false" for c in checks)
                H.append(f"<p>재확인 {len(checks)}건 중 제외 {removed}건 · 판단 못 함 {unsure}건을 결함에 포함 "
                         f"· 판독 또는 대응 불가로 별도 가산 {skipped}건</p>")
            if m.get("layout_complete") is False:
                H.append("<p class='unknown'>영역 판독 미완료 · 누락된 영역이 있는지 확인하세요.</p>")
            num = _numbering(m)
            if st != "no_regions":
                H.append("<h3>페이지 요약</h3>" + page_overview(r["src"], r["gen"], _overview_items(m, tr, num), rel))
            H.append("<h3>세부</h3>")
            tag = lambda i, side="src": f"<span class='dno'>{num[(side, i)]}</span>" if (side, i) in num else ""
            H.append("<table class='regions'><thead><tr><th>원본 영역</th><th>생성 영역</th><th>역할</th>"
                     "<th>A 결함</th><th>B 결함</th><th>분할·병합</th><th>라벨/셀</th></tr></thead><tbody>")
            for g in sorted(m["regions"], key=lambda g: -(g["A"].get("defects", 0) + g["B"].get("defects", 0))):
                kinds = Counter(e["kind"] for e in g["B"].get("events") or [] if e.get("defect", True))
                bad = g["A"].get("defects", 0) + g["B"].get("defects", 0)
                H.append(f"<tr class='{'bad' if bad else ''}'><td>{tag(g['src'])}{ESC(g['src'])}</td><td>{ESC(g['gen'])}</td><td>{ESC(g['role'])}</td>"
                         f"<td class='n'>{g['A'].get('defects')}</td><td class='n'>{g['B'].get('defects')}</td>"
                         f"<td>{ESC(', '.join(f'{EVENT.get(k, k)} {v}' for k, v in kinds.items()) or '–')}</td>"
                         f"<td class='n'>{g['weight_A']}/{g['weight_B']}</td></tr>")
            for u in m["unmatched_src"]:
                H.append(f"<tr class='bad'><td>{tag(u['src'])}{ESC(u['src'])}</td><td>–</td><td>{ESC(u['role'])}</td>"
                         f"<td class='n'>{max(1, u['weight_A'] or 0)}</td><td class='n'>{u['weight_B'] or 0}</td>"
                         f"<td>생성에 대응 영역 없음</td><td class='n'>{u['weight_A']}/{u['weight_B']}</td></tr>")
            for u in m.get("unmatched_gen", []):
                if isinstance(u, dict):
                    H.append(f"<tr class='bad'><td>{tag(u['gen'], 'gen')}–</td><td>{ESC(u['gen'])}</td><td>{ESC(u.get('role', ''))}</td>"
                             f"<td class='n'>{max(1, u['weight_A'] or 0)}</td><td class='n'>{u['weight_B'] or 0}</td>"
                             f"<td>원본에 대응 영역 없음</td><td class='n'>{u['weight_A']}/{u['weight_B']}</td></tr>")
            for u in m.get("ambiguous", []):
                H.append(f"<tr class='bad'><td>{tag(u['src'])}{ESC(u['src'])}</td><td>{ESC(', '.join(u.get('gen', [])))}</td>"
                         f"<td>{ESC(u.get('role', ''))}</td><td class='n'>1</td><td class='n'>1</td>"
                         f"<td colspan='2'>대응 판단 불가: {ESC(u.get('reason', ''))}</td></tr>")
            H.append("</tbody></table>")
            if m.get("generated_unreadable"):
                H.append("<p>생성 페이지에서 읽을 수 없는 곳 (각 A 결함 1): " + "; ".join(
                    f"<span class='dno'>{num[('unreadable', i)]}</span>{ESC(str(u.get('page')))}쪽 {ESC(u.get('reason', ''))}"
                    for i, u in enumerate(m["generated_unreadable"])) + "</p>")
            if m.get("source_unreadable"):
                H.append("<p class='mut'>원본 판독 한계 (생성의 결함으로 세지 않음): " + ESC("; ".join(
                    f"{u.get('page')}쪽 {u.get('reason', '')}" for u in m["source_unreadable"])) + "</p>")
            for g in sorted(m["regions"], key=lambda g: -(g["A"].get("defects", 0) + g["B"].get("defects", 0))):
                H.append(_region_detail(g, tr, rel, num.get(("src", g["src"]))))
        elif st == "eval_error":
            err = r["dir"] / "error.txt"
            line = err.read_text(encoding="utf-8").splitlines()[0] if err.exists() else ""
            H.append(f" · <a href='{rel(err)}'>error.txt</a></p><p class='mut'>{ESC(line)}</p>")
        else:
            H.append("</p>")
        if r["dir"].is_dir():
            H.append(stage_links(r["dir"], rel))
        H.append("</section>")
    H.append(f"</main><script>{JS}</script></html>")
    path = out / "report.html"
    path.write_text("\n".join(H), encoding="utf-8")
    return path
