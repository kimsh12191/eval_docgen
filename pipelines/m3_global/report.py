"""Build <out>/report.html: M3 A/B per page pair, the weakest regions, order reversals, and the
regions read on each page drawn over the images.

Reads only what the pipeline wrote under <out> (inputs.jsonl, <pair_id>/run.json, m3.json,
trace.json). No ground truth is involved. There is no document score: one row per page pair.
"""
from __future__ import annotations

import html
from collections import Counter
from datetime import date
from pathlib import Path

from ..common.htmlkit import CSS, JS, fmt, load_json, pair_ids, relpath

EXTRA_CSS = """
.pages td,.pages th{font-size:13px}.compared{color:var(--pass)}.partial,.no_regions{color:var(--unk)}
.overlay{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-top:10px}.overlay figure{margin:0}
.ov{position:relative}.ov img{width:100%;height:auto;display:block;border:1px solid var(--line);background:#fff}
.ov svg{position:absolute;inset:0;width:100%;height:100%}
.ov rect{fill:none;stroke-width:3;vector-effect:non-scaling-stroke}.m{stroke:#1a7f37}.x{stroke:#c62828}.u{stroke:#9a6700;stroke-dasharray:6 4}
.ov text{font-size:22px;paint-order:stroke;stroke:#fff;stroke-width:4px}
"""


def _status(r):
    return r["m3"]["status"] if r["m3"] else r["state"]


def collect(out: Path) -> list[dict]:
    rows = []
    for pid in pair_ids(out):
        d = out / pid
        cfg = load_json(d / "run.json") or {}
        m3 = load_json(d / "m3.json")
        rows.append({"pair_id": pid, "dir": d, "src": cfg.get("src_images", []), "gen": cfg.get("cand_images", []),
                     "m3": m3, "trace": load_json(d / "trace.json") or {},
                     "state": "done" if m3 else ("failed" if (d / "error.txt").exists() else "pending")})
    return rows


def _name(m3: dict, role: str) -> str:
    lab = m3.get("roles", {}).get(role, {})
    side = lab.get("src") or lab.get("gen") or {}
    return side.get("role") or role


def _overlay(img: str, regions: list[dict], kind_of, rel) -> str:
    """Image with its regions (bbox 0-1000) drawn on top: green matched, red missing/extra, dashed unknown."""
    esc = html.escape
    rects = "".join(
        f"<rect class='{kind_of(r)}' x='{r['bbox'][0]}' y='{r['bbox'][1]}' width='{r['bbox'][2] - r['bbox'][0]}' "
        f"height='{r['bbox'][3] - r['bbox'][1]}'><title>{esc(r['id'])} {esc(r['role'])} · {esc(r['evidence'])}</title></rect>"
        for r in regions)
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
         f"프롬프트 {esc(str(first.get('prompt_version')))} · 계산기 {esc(str(first.get('engine')))}</p>",
         "<p>" + " · ".join(f"<span class='st {k}'>{k} {v}</span>" for k, v in sorted(counts.items())) + "</p>",
         "<p class='mut'>A: 같은 역할의 영역이 페이지 위 같은 자리에 있는가(정규화 bbox IoU 평균, 최저값). "
         "B: 영역 사이의 상대 배치가 같은가(영역 중심 간 벡터 유사도 평균, 최저값). B는 중심만 보므로 크기 변화는 A와 "
         "경계 정렬로 본다. 누락·추가·판단 보류 영역이 있으면 A/B는 null이고 대응된 영역만으로 낸 값(조건부)을 따로 둔다. "
         "페이지 쌍마다 따로 계산하며 문서 점수는 없다.</p>",
         "<div class='filters'>" + "".join(f"<button data-s='{s}'>{s}</button>" for s in
                                           ["all", "compared", "partial", "no_regions", "pending", "failed"]) + "</div>",
         "<h2>페이지 쌍별 점수 (열 제목을 누르면 정렬)</h2><table class='pages'><thead><tr>"
         "<th data-k>쌍</th><th data-k>상태</th><th data-k>페이지</th><th data-k>A</th><th data-k>A 조건부</th>"
         "<th data-k>A 최저</th><th data-k>B</th><th data-k>B 조건부</th><th data-k>B 최저</th><th data-k>경계 오차</th>"
         "<th data-k>순서 역전</th><th data-k>대응/원본/생성</th></tr></thead><tbody>"]
    for r in rows:
        st, m = _status(r), r["m3"]
        link = f"<td><a href='#{esc(r['pair_id'])}'>{esc(r['pair_id'])}</a></td><td class='st {st}'>{st}</td>"
        if not m or not m["pages"]:
            H.append(f"<tr data-status='{st}'>{link}" + "<td>–</td>" * 10 + "</tr>")
            continue
        for p in m["pages"]:
            res = p["result"]
            A, B, cov = res["A"], res["B"], res["coverage"]
            cells = [(f"{p['src_page']}→{p['gen_page']}", p["src_page"]), (fmt(A["score"]), A["score"]),
                     (fmt(A["conditional_score"]), A["conditional_score"]), (fmt(A["worst"]), A["worst"]),
                     (fmt(B["score"]), B["score"]), (fmt(B["conditional_score"]), B["conditional_score"]),
                     (fmt(B["worst"]), B["worst"]), (fmt(A["mean_edge_mae"]), A["mean_edge_mae"]),
                     (str(B["order_reversals"]), B["order_reversals"]),
                     (f"{cov['matched']}/{cov['reference']}/{cov['candidate']}", cov["matched"])]
            H.append(f"<tr data-status='{st}'>{link}" + "".join(
                f"<td class='n' data-v='{'-1' if v is None else v}'>{esc(c)}</td>" for c, v in cells) + "</tr>")
    H.append("</tbody></table><h2>쌍별 상세</h2>")
    for r in rows:
        st, m, tr = _status(r), r["m3"], r["trace"]
        H.append(f"<section class='card' id='{esc(r['pair_id'])}' data-status='{st}'>"
                 f"<b>{esc(r['pair_id'])}</b> · <span class='st {st}'>{st}</span>")
        if m:
            H.append(f" · <a href='{rel(r['dir'] / 'm3.json')}'>m3.json</a> · <a href='{rel(r['dir'] / 'trace.json')}'>trace.json</a>")
            notes = []
            if m["unpaired_src_pages"]:
                notes.append(f"짝 페이지가 없는 원본 페이지 {m['unpaired_src_pages']}")
            if m["unpaired_gen_pages"]:
                notes.append(f"짝이 없는 생성 페이지 {m['unpaired_gen_pages']}")
            if not m["page_order_preserved"]:
                notes.append("페이지 순서가 바뀜")
            unk = [f"{k}: {v}" for side in ("src", "gen") for k, v in m["unknown_regions"][side].items()]
            if unk:
                notes.append("판단 보류 영역 " + ", ".join(unk[:8]) + (f" 외 {len(unk) - 8}" if len(unk) > 8 else ""))
            if notes:
                H.append("<p class='mut'>" + esc(" · ".join(notes)) + "</p>")
            for p in m["pages"]:
                res = p["result"]
                nodes = sorted(res["A"]["nodes"], key=lambda n: n["iou"])
                rev = [x for x in res["B"]["relations"] if x["status"] == "reversed"]
                cov = res["coverage"]
                H.append(f"<h3>원본 {p['src_page']}쪽 ↔ 생성 {p['gen_page']}쪽 · {esc(res['status'])}</h3>"
                         "<div class='find'>"
                         "<div><b>IoU 낮은 영역</b><ul>" + "".join(
                             f"<li>{esc(_name(m, n['role']))} {fmt(n['iou'])}{' (겹침 없음)' if n['iou'] == 0 else ''}</li>"
                             for n in nodes[:6]) + "</ul></div>"
                         "<div><b>순서가 뒤집힌 영역 쌍</b><ul>" + ("".join(
                             f"<li>{esc(_name(m, x['roles'][0]))} / {esc(_name(m, x['roles'][1]))} ({x['axis']}축)</li>"
                             for x in rev[:6]) or "<li class='mut'>없음</li>") + "</ul></div>"
                         "<div><b>누락 / 추가</b><ul>" + ("".join(
                             f"<li>누락 {esc(_name(m, k))}</li>" for k in cov["missing"]) + "".join(
                             f"<li>추가 {esc(_name(m, k))}</li>" for k in cov["extra"]) or "<li class='mut'>없음</li>")
                         + "</ul></div></div>")
            reads = tr.get("reads", {})
            matched = {side: {v[side]["id"] for k, v in m.get("roles", {}).items()
                              if "src" in v and "gen" in v and side in v} for side in ("src", "gen")}

            def kind(side):
                return lambda reg: ("u" if reg["id"] in m["unknown_regions"][side]
                                    else "m" if reg["id"] in matched[side] else "x")
            H.append("<p class='mut'>초록: 대응된 영역 · 빨강: 누락/추가 · 점선: 판단 보류</p><div class='overlay'>")
            for side, title in (("src", "원본"), ("gen", "생성")):
                H.append(f"<figure><figcaption class='mut'>{title}</figcaption>")
                for n, img in enumerate(r[side], 1):
                    regs = [{**x, "id": f"p{n}.{x['id']}"} for x in reads.get(side, {}).get(str(n), {}).get("regions", [])]
                    H.append(_overlay(img, regs, kind(side), rel))
                H.append("</figure>")
            H.append("</div>")
        elif st == "failed":
            H.append(f" · <a href='{rel(r['dir'] / 'error.txt')}'>error.txt</a>")
        H.append("</section>")
    H.append(f"</main><script>{JS}</script></html>")
    path = out / "report.html"
    path.write_text("\n".join(H), encoding="utf-8")
    return path
