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


CSS = """
:root{--bg:#fff;--fg:#1d1d1f;--mut:#6e6e73;--line:#e5e5ea;--card:#fafafa;--pass:#1a7f37;--fail:#c62828;--unk:#9a6700}
@media (prefers-color-scheme:dark){:root{--bg:#161618;--fg:#f2f2f7;--mut:#a1a1a6;--line:#2c2c2e;--card:#1e1e20}}
body{margin:0;padding:24px 16px;background:var(--bg);color:var(--fg);font:14px/1.5 system-ui,-apple-system,"Apple SD Gothic Neo","Malgun Gothic",sans-serif}
main{max-width:1280px;margin:0 auto}h1{font-size:22px;margin:0 0 4px}h2{font-size:17px;margin:28px 0 8px}
.mut{color:var(--mut)}table{border-collapse:collapse;width:100%}th,td{border-bottom:1px solid var(--line);padding:6px 8px;text-align:left;vertical-align:top}
th{cursor:pointer;white-space:nowrap}td.n{text-align:right;font-variant-numeric:tabular-nums}
.st{font-weight:600}.pass{color:var(--pass)}.fail{color:var(--fail)}.unknown,.pending,.failed{color:var(--unk)}
.card{border:1px solid var(--line);border-radius:10px;background:var(--card);padding:14px;margin:14px 0}
.imgs{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-top:10px}.imgs figure{margin:0}
.imgs img{width:100%;max-height:640px;object-fit:contain;object-position:top;border:1px solid var(--line);border-radius:4px;background:#fff;display:block;margin-bottom:6px}
.find{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:8px 16px;margin-top:8px}
.find ul{margin:2px 0 0;padding-left:18px}.filters button{margin-right:6px;padding:4px 10px;border-radius:14px;border:1px solid var(--line);background:var(--card);color:var(--fg);cursor:pointer}
@media (max-width:700px){.imgs{grid-template-columns:1fr}}
"""

JS = """
document.querySelectorAll('th[data-k]').forEach((th,i)=>th.onclick=()=>{const tb=th.closest('table').tBodies[0];
const rows=[...tb.rows];const k=th.cellIndex;const dir=th.dataset.dir=th.dataset.dir==='a'?'d':'a';
rows.sort((x,y)=>{const a=x.cells[k].dataset.v??x.cells[k].textContent,b=y.cells[k].dataset.v??y.cells[k].textContent;
const na=parseFloat(a),nb=parseFloat(b);const c=(isNaN(na)||isNaN(nb))?a.localeCompare(b):na-nb;return dir==='a'?c:-c});rows.forEach(r=>tb.appendChild(r))});
document.querySelectorAll('.filters button').forEach(b=>b.onclick=()=>{const s=b.dataset.s;
document.querySelectorAll('[data-status]').forEach(e=>e.style.display=(s==='all'||e.dataset.status===s)?'':'none')});
"""
