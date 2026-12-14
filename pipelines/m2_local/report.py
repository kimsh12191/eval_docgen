"""Build <out>/report.html: per-pair M2 defects, scores, and the evidence behind each defect.

Per pair: one line (verdict, defects, scores), the region table (defects per region, worst first),
then per region its two crops with the label points drawn on them (red: unpaired, moved or outside
the frame), the label defects (an unpaired label with the verification statement that it is missing from
the other image, and its answer), and the structural events with the verification statement,
answer and evidence. Unmatched and ambiguous regions, unreadable areas, the layout boxes on the pages and
folded links to every stage's request.md / response.txt follow.

Reads only what the pipeline wrote under <out> (inputs.jsonl, <pair_id>/run.json, m2.json,
trace.json, config.json). No ground truth is involved.
"""
from __future__ import annotations

import html
from collections import Counter
from datetime import date
from pathlib import Path

from ..common.htmlkit import (CSS, JS, diff_note, fmt, load_json, overall_line, overlay, pair_ids,
                              pixel_diff_boxes, relpath, score_cells, stage_links)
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
.pt.ok{background:#1a7f37}.pt.bad{background:#c62828}.no_regions{color:var(--mut)}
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


def _points(img: str | None, pts: list[tuple[list, bool, str]], rel) -> str:
    """A crop with label points (0-1000 of the crop) drawn as dots; bad dots are red."""
    if not img:
        return "<figure><span class='mut'>crop 없음</span></figure>"
    dots = "".join(f"<span class='pt {'bad' if bad else 'ok'}' style='left:{p[0] / 10:.1f}%;top:{p[1] / 10:.1f}%' "
                   f"title='{ESC(t)}'></span>" for p, bad, t in pts if p and len(p) == 2)
    return f"<figure><div class='pts'><a href='{rel(img)}'><img loading='lazy' src='{rel(img)}'></a>{dots}</div></figure>"


def _label_points(g: dict, tr: dict) -> tuple[list, list]:
    """(source points, generated points) of one paired region, bad = unpaired / moved / outside."""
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
    sp = [(l.get("p"), l["id"] in bad_s or (l["id"] not in paired_s and ("src", l.get("text")) not in found),
           l.get("text", "")) for l in sr.get("labels", [])]
    gp = [(l.get("p"), l["id"] in bad_g or (l["id"] not in paired_g and ("gen", l.get("text")) not in found),
           l.get("text", "")) for l in gr.get("labels", [])]
    return sp, gp


def _region_detail(g: dict, tr: dict, rel) -> str:
    A, B = g["A"], g["B"]
    crops = tr.get("crops", {})
    stmt = {s["qid"]: s["text"] for s in tr.get("statements", [])}
    sp, gp = _label_points(g, tr)
    H = [f"<div class='region'><b>{ESC(g['src'])} ↔ {ESC(g['gen'])}</b> · {ESC(g['role'])} · "
         f"A 결함 {A.get('defects', '–')} · B 결함 {B.get('defects', '–')}"
         + (f"<br><span class='mut'>대응 근거: {ESC(str(g['evidence']))}</span>" if g.get("evidence") else ""),
         "<div class='crops'>" + _points(crops.get("src", {}).get(g["src"]), sp, rel)
         + _points(crops.get("gen", {}).get(g["gen"]), gp, rel) + "</div>"]
    items = []
    if A.get("unjudged") or A.get("status") == "partial":
        items.append(f"A 판단 불가 (결함 1): {ESC(A.get('reason', ''))}")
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
    items += [f"“{ESC(x['labels'][0])}” 위치 이동 {x['displacement']:.2f} (기준 {A.get('shift_threshold', 0):.2f})"
              for x in A.get("shifted", [])]
    items += [f"“{ESC(s)}”/“{ESC(t)}”: 영역 밖에 있음" for s, t in A.get("outside_frame", [])]
    if B.get("unjudged"):
        items.append(f"B 판단 불가 (결함 1): {ESC(B.get('status', ''))} {ESC(B.get('reason', ''))}")
    if B.get("status") == "representation_changed":
        items.append(f"B 표현 바뀜 (표 ↔ 비표): 결함 {B.get('defects')}")
    for e in B.get("events", []) or []:
        verdict = ("<span class='bad'>결함</span>" if e.get("defect", True) else "<span class='ok'>결함 아님 (V가 반박)</span>")
        v = (f" · V: {ANSWER.get(e.get('answer'), e.get('answer'))}"
             + (f" — {ESC(e['evidence'])}" if e.get("evidence") else "")) if "answer" in e else " · V: 검증 안 함"
        q = f"<br><span class='mut'>명제: {ESC(stmt.get(e.get('qid'), ''))}</span>" if e.get("qid") in stmt else ""
        items.append(f"{EVENT.get(e['kind'], e['kind'])}: 원본 셀 {ESC(', '.join(e['reference']))} → 생성 셀 "
                     f"{ESC(', '.join(e['candidate']))}{v} · {verdict}{q}")
    H.append("<ul>" + "".join(f"<li>{x}</li>" for x in items) + "</ul>" if items
             else "<p class='mut'>이 영역은 결함 없음</p>")
    H.append(f"<p class='mut'>진단: A raw {fmt(A.get('raw'))} · B raw {fmt(B.get('raw'))}"
             f" (셀 F1 {fmt(B.get('cell_f1'))}, 인접 F1 {fmt(B.get('adjacency_f1'))})</p></div>")
    return "".join(H)


def _layout_view(r: dict, rel, num: dict) -> str:
    """Region boxes over the pages; num: (side, region id) -> defect number shown in the region table."""
    lay = r["trace"].get("layouts", {})
    m = r["m2"]
    paired_s = {g["src"] for g in m["regions"]}
    paired_g = {g["gen"] for g in m["regions"]}
    gen_num = {g["gen"]: num[("src", g["src"])] for g in m["regions"] if ("src", g["src"]) in num}
    boxes = {"src": {}, "gen": {}}
    for side, paired in (("src", paired_s), ("gen", paired_g)):
        for reg in (lay.get(side) or {}).get("regions", []):
            k = num.get(("src", reg["id"])) if side == "src" else (gen_num.get(reg["id"]) or num.get(("gen", reg["id"])))
            cls = "x" if reg["id"] not in paired or k else ("s" if side == "src" else "m")
            boxes[side].setdefault(reg["page"], []).append((reg["bbox"], cls, f"{reg['id']} {reg.get('role', '')}", k))
    diffs = {n: pixel_diff_boxes(a, b) for n, (a, b) in enumerate(zip(r["src"], r["gen"]), 1)}
    for n, v in diffs.items():
        for b in v or []:
            for side in ("src", "gen"):
                boxes[side].setdefault(n, []).insert(0, (b, "d", "이미지 차이(참고)"))
    known = [v for v in diffs.values() if v is not None]
    H = ["<p class='mut'>영역 상자 — 원본 파랑 / 생성 초록: 결함 없는 짝 영역 · 빨강(번호 = 영역 표의 결함 번호): "
         "결함이 있는 영역, 짝 없는 영역</p>", diff_note(sum(len(v) for v in known) if known else None),
         "<div class='overlay'>"]
    for title, side, imgs in (("원본", "src", r["src"]), ("생성", "gen", r["gen"])):
        H.append(f"<figure><figcaption class='mut'>{title}</figcaption>"
                 + "".join(overlay(img, boxes[side].get(n, []), rel) for n, img in enumerate(imgs, 1)) + "</figure>")
    H.append("</div>")
    return "".join(H)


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
         "<p class='mut'>종합점수 = A·B 결함 합계의 곡선이고, 세부점수 A·B는 각자의 결함 수로 낸다. "
         "A 결함: 짝이 없는 라벨(재확인 V가 반대쪽 이미지에도 있다고 하면 판독 누락으로 보고 제외), 영역 안에서 위치가 기준 이상 옮겨진 라벨, 영역 밖으로 나간 라벨. "
         "B 결함: 셀 분할·병합·재구획(재확인 V가 반박한 것은 제외, V가 판단하지 못한 것은 결함), 표 ↔ 비표 변화. "
         "판단할 수 없는 영역은 결함 1, 짝이 없는 영역은 그 영역의 라벨·셀 전부가 결함이다. "
         "판정은 결함이 하나라도 있으면 fail. eval_error는 모델 호출이 실패한 쌍으로, 점수 없이 다시 돌려야 한다.<br>"
         f"{ESC(describe(first_of(load_json(out / 'config.json'))))}</p>",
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
            sc = score_cells(overall_of(m), ["A", "B"])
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
            H.append(overall_line(overall_of(m), NAMES))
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
                H.append("<p>생성 페이지에서 읽을 수 없는 곳 (각 A 결함 1): " + ESC("; ".join(
                    f"{u.get('page')}쪽 {u.get('reason', '')}" for u in m["generated_unreadable"])) + "</p>")
            if m.get("source_unreadable"):
                H.append("<p class='mut'>원본 판독 한계 (생성의 결함으로 세지 않음): " + ESC("; ".join(
                    f"{u.get('page')}쪽 {u.get('reason', '')}" for u in m["source_unreadable"])) + "</p>")
            for g in sorted(m["regions"], key=lambda g: -(g["A"].get("defects", 0) + g["B"].get("defects", 0))):
                H.append(_region_detail(g, tr, rel))
            H.append(_layout_view(r, rel, num))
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
