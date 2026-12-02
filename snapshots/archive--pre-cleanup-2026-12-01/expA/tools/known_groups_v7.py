"""v7 known-groups: build controlled high/low variants for the five metrics.

    python expA/tools/known_groups_v7.py            # writes expA/data/<form>/v7/*.html and manifest.json

Each variant changes one property on purpose, so the expected direction of
each metric is known before measurement (docs/expA_v7_known_groups.md).
"""
from __future__ import annotations

import copy
import json
import random
import shutil
from pathlib import Path

from bs4 import BeautifulSoup, NavigableString

ROOT = Path(__file__).resolve().parents[1]
FORMS = ["employment_certificate", "overseas_remittance_application", "pay_stub", "withholding_receipt"]
TABLE_FORMS = FORMS[1:]
SEED = 7

CSS = {
    # Style only: font family, colours, border colour. No size change.
    "restyle": """
.page, .page * { font-family: 'Noto Serif CJK KR', 'Nanum Myeongjo', serif !important; }
th, td { border-color: #1f3d6b !important; }
th { background: #fff3d6 !important; }
h1, .title, .letter-title { color: #1f3d6b !important; }
""",
    # Trap for line detection: same structure, light grey rules.
    "lightlines": "th, td, table { border-color: #b4b4b4 !important; }\n",
    # v8 새 변형 (선 검출 조정에 쓰지 않음)
    "lightlines2": "th, td, table { border-color: #c8c8c8 !important; }\n",
    # Robustness low: values cannot wrap and are clipped by their cell.
    "clip": """
table { table-layout: fixed !important; }
td, th, dd, .fv { white-space: nowrap !important; }
td, th, dd { overflow: hidden !important; text-overflow: clip !important; }
""",
    # Robustness low: the same content no longer fits on A4 at normal values.
    "pageover": """
.page { font-size: 21px !important; line-height: 2.1 !important; }
th, td { padding: 12px 14px !important; }
.page > * { margin-bottom: 26px !important; }
""",
}

WATERMARK = ('<div class="v7-watermark" style="position:absolute;left:60px;top:430px;font-size:120px;'
             'font-weight:700;opacity:0.12;transform:rotate(-30deg);color:#000;pointer-events:none;'
             'white-space:nowrap;z-index:5">SAMPLE 견본</div>')


def soup(path):
    return BeautifulSoup(path.read_text(encoding="utf-8"), "html.parser")


def add_css(s, css):
    tag = s.new_tag("style")
    tag.string = css
    (s.head or s).append(tag)
    return s


def fields(s):
    return sorted({e["data-field"] for e in s.select("[data-field]")})


def is_heading(e):
    cls = set(e.get("class", []))
    return e.name in ("h2", "h3") or bool(cls & {"bf-sec", "sec"})


def reorder(s):
    """Keep blocks up to the title; reverse the remaining groups (a heading travels with its block)."""
    for page in s.select(".page"):
        kids = [c for c in page.children if not isinstance(c, NavigableString)]
        cut = next(i for i, c in enumerate(kids)
                   if c.name == "h1" or c.select_one("h1, .wr-title")) + 1
        groups, cur = [], []
        for c in kids[cut:]:
            cur.append(c)
            if not is_heading(c):
                groups.append(cur); cur = []
        if cur:
            groups.append(cur)
        for g in groups:
            for c in g:
                c.extract()
        for g in reversed(groups):
            for c in g:
                page.append(c)
    return s


def kvsplit(s):
    """Split 'th td th td' rows into two 'th td(colspan=3)' rows. Same fields, new arrangement."""
    n = 0
    for tr in s.find_all("tr"):
        # A rowspan in the same table would no longer cover the split rows (checked visually).
        if tr.find_parent("table").find(attrs={"rowspan": True}):
            continue
        cells = tr.find_all(["td", "th"], recursive=False)
        if [c.name for c in cells] == ["th", "td", "th", "td"] and not any(
                c.get("colspan") or c.get("rowspan") for c in cells):
            second = s.new_tag("tr")
            for c in cells[2:]:
                second.append(c.extract())
            for c in (cells[1], cells[3]):
                c["colspan"] = "3"
            tr.insert_after(second)
            n += 1
    return s, n


def slot_unit(e):
    tr = e.find_parent("tr")
    if tr is not None:
        if any(c.get("rowspan") for c in tr.find_all(["td", "th"], recursive=False)):
            return None
        return [tr]
    dd = e.find_parent("dd")
    if dd is not None:
        dt = dd.find_previous_sibling("dt")
        return [dt, dd] if dt else [dd]
    p = e.find_parent(["p", "li"])
    return [p] if p is not None else [e.parent]


def slotdrop(s, keys, frac=0.3):
    """Remove whole slots (label and value) until ≥ frac of the tracer fields are gone."""
    rng = random.Random(SEED)
    order = list(keys)
    rng.shuffle(order)
    removed = set()
    for k in order:
        if len(removed) >= frac * len(keys):
            break
        e = s.select_one(f'[data-field="{k}"]')
        unit = slot_unit(e) if e else None
        if not unit:
            continue
        gone = {x["data-field"] for u in unit for x in u.select("[data-field]")} & set(keys)
        if len(removed | gone) > 0.45 * len(keys):
            continue
        for u in unit:
            u.decompose()
        removed |= gone
    return s, sorted(removed)


def add_col(s):
    t = max(s.find_all("table"), key=lambda t: len(t.find_all("tr")))
    for tr in t.find_all("tr"):
        if tr.find_parent("table") is t:
            tr.append(s.new_tag("td"))
    return s


def drop_table(s, keys):
    tables = [t for t in s.find_all("table") if t.find_parent("table") is None and len(t.find_all("tr")) >= 2]
    t = min(tables, key=lambda t: len(t.find_all(["td", "th"])))
    gone = sorted({x["data-field"] for x in t.select("[data-field]")} & set(keys))
    t.decompose()
    return s, gone


WATERMARK2 = ('<div class="v8-watermark" style="position:absolute;left:120px;top:520px;font-size:96px;'
              'font-weight:900;opacity:0.22;transform:rotate(-18deg);color:#333;pointer-events:none;'
              'white-space:nowrap;z-index:5">COPY 사본 ■■</div>')


def watermark(s, mark=WATERMARK):
    for page in s.select(".page"):
        page.append(BeautifulSoup(mark, "html.parser"))
    return s


def build(form):
    d = ROOT / "data" / form
    out = d / "v7"
    if out.exists():
        shutil.rmtree(out)
    out.mkdir()
    keys = list(json.loads((d / "truth.json").read_text(encoding="utf-8"))["keys"])
    base = soup(d / "I.html")
    keys = [k for k in keys if base.select_one(f'[data-field="{k}"]')]
    man = {"form": form, "tracer_fields": keys, "variants": {}}

    def save(name, s, **info):
        (out / f"{name}.html").write_text(str(s), encoding="utf-8")
        man["variants"][name] = info

    save("I", copy.copy(base), change="reference")
    for name in ("copy", "drop30", "swap"):
        src = soup(d / f"syn_{name}.html")
        syn = json.loads((d / "syn.json").read_text(encoding="utf-8")).get(name, {})
        save(name, src, change={"copy": "identical", "drop30": "30% values blanked, slots kept",
                                "swap": "value pairs swapped"}[name],
             blanked=syn.get("dropped", []), swapped=syn.get("swapped", []))
    for name in ("restyle", "clip", "pageover"):
        save(name, add_css(soup(d / "I.html"), CSS[name]), change=f"css:{name}")
    save("watermark", watermark(soup(d / "I.html")), change="rotated low-opacity watermark")
    save("reorder", reorder(soup(d / "I.html")), change="blocks after title in reverse order")
    s, removed = slotdrop(soup(d / "I.html"), keys)
    save("slotdrop30", s, change="label+value slots removed", removed=removed,
         F_true=1 - len(removed) / len(keys))
    if form in TABLE_FORMS:
        save("lightlines", add_css(soup(d / "I.html"), CSS["lightlines"]), change="css:lightlines")
        save("lightlines2", add_css(soup(d / "I.html"), CSS["lightlines2"]), change="css:lightlines2 (v8)")
        save("watermark2", watermark(soup(d / "I.html"), WATERMARK2), change="second watermark (v8)")
        save("addcol", add_col(soup(d / "I.html")), change="empty column appended to largest table")
        s, gone = drop_table(soup(d / "I.html"), keys)
        save("droptable", s, change="smallest table removed", removed=gone)
        for k in (1, 3, 6):
            save(f"merge{k}", soup(d / f"syn_merge{k}.html"), change=f"{k} neighbouring cells merged")
        s, n = kvsplit(soup(d / "I.html"))
        if n:
            save("kvsplit", s, change=f"{n} key-value rows split into two rows")
    (out / "manifest.json").write_text(json.dumps(man, ensure_ascii=False, indent=1), encoding="utf-8")
    return man


if __name__ == "__main__":
    for f in FORMS:
        m = build(f)
        print(f, len(m["variants"]), {k: v.get("removed") for k, v in m["variants"].items() if "removed" in v})
