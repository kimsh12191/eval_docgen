"""Shared pieces of the per-metric report.html: styles, sort/filter script, helpers."""
from __future__ import annotations

import html
import json
import os
from pathlib import Path


def load_json(path: Path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def fmt(x) -> str:
    return "null" if x is None else (f"{x:.3f}" if isinstance(x, float) else str(x))


def pair_ids(out: Path) -> list[str]:
    """Pair IDs of a run, in input order (from <out>/inputs.jsonl)."""
    return [json.loads(l)["pair_id"] for l in (Path(out) / "inputs.jsonl").read_text(encoding="utf-8").splitlines()
            if l.strip()]


def relpath(out: Path):
    """Function turning an absolute path into an escaped link relative to <out>."""
    return lambda p: html.escape(os.path.relpath(p, out).replace(os.sep, "/"))


def image_columns(columns: list[tuple[str, list[str]]], rel) -> str:
    """Side-by-side image columns, e.g. [("원본", [...]), ("생성", [...])]."""
    H = ["<div class='imgs'>"]
    for title, imgs in columns:
        H.append(f"<figure><figcaption class='mut'>{html.escape(title)} ({len(imgs)}쪽)</figcaption>"
                 + "".join(f"<a href='{rel(p)}'><img loading='lazy' src='{rel(p)}' alt='{html.escape(title)} {i}'></a>"
                           for i, p in enumerate(imgs, 1)) + "</figure>")
    H.append("</div>")
    return "".join(H)


def overlay(img: str, boxes: list[tuple], rel) -> str:
    """A page image with boxes drawn over it. boxes: (bbox 0-1000 of the page, css class, tooltip[,
    number label]). Classes .m (green), .x (red), .u (amber, dashed), .s (blue), .d (grey, dashed:
    image difference) are styled in CSS. A number label is drawn at the box's top-left corner."""
    esc = html.escape
    rects, tags, used = [], [], []
    for b in boxes:
        box, cls, tip = b[0], b[1], b[2]
        if not (box and len(box) == 4):
            continue
        rects.append(f"<rect class='{cls}' x='{box[0]}' y='{box[1]}' width='{box[2] - box[0]}' "
                     f"height='{box[3] - box[1]}'><title>{esc(tip)}</title></rect>")
        if len(b) > 3 and b[3] not in (None, ""):
            left, top = box[0] / 10, box[1] / 10
            while any(abs(left - u) < 2.2 and abs(top - v) < 1.5 for u, v in used):   # tags at one spot sit side by side
                left += 2.4
            used.append((left, top))
            tags.append(f"<span class='ovn {cls}' style='left:{left:.1f}%;top:{top:.1f}%' "
                        f"title='{esc(tip)}'>{esc(str(b[3]))}</span>")
    return (f"<div class='ov'><a href='{rel(img)}'><img loading='lazy' src='{rel(img)}'></a>"
            f"<svg viewBox='0 0 1000 1000' preserveAspectRatio='none'>{''.join(rects)}</svg>{''.join(tags)}</div>")


def pixel_diff_boxes(src_png: str, gen_png: str, max_share: float = 0.25, cell: int = 8,
                     threshold: int = 40) -> list[list[float]] | None:
    """Where two page images differ, as boxes 0-1000 of the page (for reports only, never scored).

    Only for pages of the same pixel size; None when the sizes differ, a file cannot be read, or more
    than max_share of the page differs (a re-rendered document differs everywhere, so boxes would say
    nothing). Differing pixels are gathered on a grid of `cell` pixels; touching cells (one cell gap
    allowed) form one box."""
    try:
        from PIL import Image, ImageChops
        a, b = Image.open(src_png).convert("L"), Image.open(gen_png).convert("L")
    except Exception:
        return None
    if a.size != b.size:
        return None
    w, h = a.size
    mask = ImageChops.difference(a, b).point(lambda v: 255 if v > threshold else 0)
    if not mask.getbbox():
        return []
    gw, gh = max(1, -(-w // cell)), max(1, -(-h // cell))
    grid = mask.resize((gw, gh), Image.BOX)
    data = grid.load()
    on = {(x, y) for y in range(gh) for x in range(gw) if data[x, y] > 0}
    if len(on) > max_share * gw * gh:
        return None
    boxes, seen = [], set()
    for start in sorted(on):
        if start in seen:
            continue
        stack, comp = [start], []
        seen.add(start)
        while stack:
            x, y = stack.pop()
            comp.append((x, y))
            for dx in (-2, -1, 0, 1, 2):
                for dy in (-2, -1, 0, 1, 2):
                    q = (x + dx, y + dy)
                    if q in on and q not in seen:
                        seen.add(q)
                        stack.append(q)
        xs, ys = [c[0] for c in comp], [c[1] for c in comp]
        boxes.append([round(min(xs) * cell * 1000 / w, 1), round(min(ys) * cell * 1000 / h, 1),
                      round(min(w, (max(xs) + 1) * cell) * 1000 / w, 1),
                      round(min(h, (max(ys) + 1) * cell) * 1000 / h, 1)])
    inside = lambda q, r: q is not r and r[0] <= q[0] and r[1] <= q[1] and q[2] <= r[2] and q[3] <= r[3]
    boxes = [q for q in boxes if not any(inside(q, r) for r in boxes)]
    return sorted(boxes, key=lambda bb: (bb[1], bb[0]))


def diff_note(n_boxes: int | None) -> str:
    """One caption line for the grey dashed boxes."""
    if n_boxes is None:
        return ""
    if n_boxes == 0:
        return "<p class='mut'>이미지 차이(참고): 두 이미지가 픽셀 단위로 같다.</p>"
    return (f"<p class='mut'>회색 점선 = 이미지 차이(참고, {n_boxes}곳): 같은 크기 페이지의 픽셀 비교. "
            "점수에는 쓰지 않는다. 결함 상자가 없는 회색 상자는 평가기가 보지 못한 변화일 수 있다.</p>")


def overall_line(overall: dict | None, names: dict[str, str]) -> str:
    """'종합 0.54 = 결함 2 (A 1 · B구조 1)' from a result's overall block (common/scoring.summary)."""
    if not overall:
        return ""
    parts = " · ".join(f"{names.get(k, k)} {v['defects']}" for k, v in overall["parts"].items())
    cls = "bad" if overall["defects"] else "ok"
    return (f"<p class='summary-line'><b>종합 {fmt(overall['score'])}</b> = <span class='{cls}'>결함 "
            f"{overall['defects']}</span> ({esc_(parts)})</p>")


def score_cells(overall: dict | None, keys: list[str]) -> list[tuple[str, float | None]]:
    """Summary-table cells: overall then each sub-score as 'score (결함 n)', with sort values."""
    if not overall:
        return [("–", None)] * (1 + len(keys))
    out = [(f"{fmt(overall['score'])} ({overall['defects']})", overall["score"])]
    for k in keys:
        v = overall["parts"].get(k)
        out.append(("–", None) if v is None else (f"{fmt(v['score'])} ({v['defects']})", v["score"]))
    return out


def esc_(x) -> str:
    return html.escape(str(x))


def stage_links(run_dir: Path, rel, title: str = "원문 (단계별 요청·응답)") -> str:
    """Folded links to every stage folder's request.md / response.txt / reasoning.txt / error.txt."""
    files = ("request.md", "response.txt", "reasoning.txt", "error.txt")
    rows = []
    for d in sorted(p for p in Path(run_dir).iterdir() if p.is_dir()):
        links = [f"<a href='{rel(d / f)}'>{f}</a>" for f in files if (d / f).exists()]
        links += [f"<a href='{rel(x)}'>{x.name}</a>" for x in sorted(d.glob("response.rejected*.txt"))]
        if links:
            rows.append(f"<li><b>{html.escape(d.name)}</b> " + " · ".join(links) + "</li>")
    if not rows:
        return ""
    return f"<details class='raw'><summary>{html.escape(title)} {len(rows)}</summary><ul>{''.join(rows)}</ul></details>"


def thumb(path: str | None, rel, alt: str = "") -> str:
    if not path or not Path(path).exists():
        return "<span class='mut'>–</span>"
    return f"<a href='{rel(path)}'><img class='thumb' loading='lazy' src='{rel(path)}' alt='{html.escape(alt)}'></a>"


CSS = """
:root{--bg:#fff;--fg:#1d1d1f;--mut:#6e6e73;--line:#e5e5ea;--card:#fafafa;--pass:#1a7f37;--fail:#c62828;--unk:#9a6700}
@media (prefers-color-scheme:dark){:root{--bg:#161618;--fg:#f2f2f7;--mut:#a1a1a6;--line:#2c2c2e;--card:#1e1e20}}
body{margin:0;padding:24px 16px;background:var(--bg);color:var(--fg);font:14px/1.5 system-ui,-apple-system,"Apple SD Gothic Neo","Malgun Gothic",sans-serif}
main{max-width:1280px;margin:0 auto}h1{font-size:22px;margin:0 0 4px}h2{font-size:17px;margin:28px 0 8px}
.mut{color:var(--mut)}table{border-collapse:collapse;width:100%}th,td{border-bottom:1px solid var(--line);padding:6px 8px;text-align:left;vertical-align:top}
th{cursor:pointer;white-space:nowrap}td.n{text-align:right;font-variant-numeric:tabular-nums}
.st{font-weight:600}.pass{color:var(--pass)}.fail{color:var(--fail)}.unknown,.pending,.failed,.eval_error{color:var(--unk)}
.card{border:1px solid var(--line);border-radius:10px;background:var(--card);padding:14px;margin:14px 0}
.imgs{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-top:10px}.imgs figure{margin:0}
.imgs img{width:100%;max-height:640px;object-fit:contain;object-position:top;border:1px solid var(--line);border-radius:4px;background:#fff;display:block;margin-bottom:6px}
.find{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:8px 16px;margin-top:8px}
.find ul{margin:2px 0 0;padding-left:18px}.filters button{margin-right:6px;padding:4px 10px;border-radius:14px;border:1px solid var(--line);background:var(--card);color:var(--fg);cursor:pointer}
.overlay{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-top:10px}.overlay figure{margin:0}
.ov{position:relative;margin-bottom:6px}.ov img{width:100%;height:auto;display:block;border:1px solid var(--line);background:#fff}
.ov svg{position:absolute;inset:0;width:100%;height:100%}
.ov rect{fill:none;stroke-width:3;vector-effect:non-scaling-stroke}.m{stroke:#1a7f37}.x{stroke:#c62828}.u{stroke:#9a6700;stroke-dasharray:6 4}.s{stroke:#1f6feb}
.ov rect.d{stroke:#6e7781;stroke-width:2;stroke-dasharray:3 3}
.ovn{position:absolute;transform:translate(-2px,-100%);font:700 11px/1.3 sans-serif;color:#fff;background:#c62828;padding:0 4px;border-radius:3px;pointer-events:auto}
.ovn.m{background:#1a7f37}.ovn.u{background:#9a6700}.ovn.s{background:#1f6feb}.ovn.d{background:#6e7781}
.dno{display:inline-block;min-width:16px;text-align:center;font-weight:700;font-size:11px;color:#fff;background:#c62828;border-radius:3px;padding:0 3px;margin-right:4px}
.thumb{max-width:220px;max-height:120px;border:1px solid var(--line);background:#fff;display:block}
.ledger td,.ledger th{font-size:13px}.ledger tr.bad td:first-child{border-left:3px solid var(--fail)}
details.raw{margin-top:10px}details.raw ul{margin:4px 0;padding-left:18px;font-size:13px}
.eval_error{color:var(--unk)}.summary-line{font-size:15px;margin:4px 0}
@media (max-width:700px){.imgs,.overlay{grid-template-columns:1fr}}
"""

JS = """
document.querySelectorAll('th[data-k]').forEach((th,i)=>th.onclick=()=>{const tb=th.closest('table').tBodies[0];
const rows=[...tb.rows];const k=th.cellIndex;const dir=th.dataset.dir=th.dataset.dir==='a'?'d':'a';
rows.sort((x,y)=>{const a=x.cells[k].dataset.v??x.cells[k].textContent,b=y.cells[k].dataset.v??y.cells[k].textContent;
const na=parseFloat(a),nb=parseFloat(b);const c=(isNaN(na)||isNaN(nb))?a.localeCompare(b):na-nb;return dir==='a'?c:-c});rows.forEach(r=>tb.appendChild(r))});
document.querySelectorAll('.filters button').forEach(b=>b.onclick=()=>{const s=b.dataset.s;
document.querySelectorAll('[data-status]').forEach(e=>e.style.display=(s==='all'||e.dataset.status===s)?'':'none')});
"""
