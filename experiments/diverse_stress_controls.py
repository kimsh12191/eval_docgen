"""Paired last-glyph clipping tests on bank and government template renders."""

import argparse
import html
import json
import re
from pathlib import Path
from urllib.parse import unquote

from jinja2 import Environment, FileSystemLoader
from playwright.sync_api import sync_playwright

from evaluate_v5 import robust
from render_audit_v5 import MARKER, browser_script
from replay_validation import ROOT, load


def sources(forms):
    def field(key, *args, **kwargs):
        return f'<span class="fv" data-field="{html.escape(key, quote=True)}"></span>'

    for row in load(Path(__file__).with_name("domestic.json")):
        name = row["id"]
        if name.startswith("gov"):
            env = Environment(
                loader=FileSystemLoader(
                    [forms / name / "look", forms / "_common/templates"]
                )
            )
            yield (
                name,
                env.get_template("template.html.j2").render(
                    d={}, spec={"name": name}, f=field
                ),
            )
    for name in ("hana_remittance", "hana_safebox"):
        yield (
            name,
            (ROOT / "data_v9" / name / "gen_opus.html").read_text(encoding="utf-8"),
        )


def render(page, source):
    page.set_content(source, wait_until="domcontentloaded")
    page.evaluate("document.fonts.ready")
    page.evaluate("document.querySelectorAll('.page ~ .page').forEach(el=>el.remove())")


def evaluate(browser, name, source, screenshot_dir):
    page = browser.new_page(viewport={"width": 1200, "height": 1800})
    page.route("**/*", lambda route: route.abort())
    try:
        render(page, source)
        # Freeze one visible text slot from the wide upper-area slots before seeing scores.
        options = page.locator("[data-field]").evaluate_all("""els=>els.map((e,index)=>{
          const r=e.getBoundingClientRect(), parent=e.parentElement.getBoundingClientRect();
          return {index,id:e.dataset.field,left:r.left,top:r.top,width:parent.width,
                   area:parent.width*parent.height, visible:!!e.getClientRects().length};
        })""")
        ids = [r["id"] for r in options]
        options = [
            r
            for r in options
            if r["visible"]
            and 30 < r["left"] < 690
            and 35 < r["top"] < 1500
            and r["width"] > 115
            and ids.count(r["id"]) == 1
            and not re.search(r"check|stamp|sign|radio|option", r["id"], re.I)
        ]
        if not options:
            return {"id": name, "status": "no_eligible_slot"}
        target = max(options, key=lambda row: (row["width"], -row["index"]))
        results = {}
        script = browser_script(stress_empty=True)
        fill = re.search(r"const FILL = '([^']+)'", script)[1]
        stress = (fill * 2)[:24]
        for clipped in (False, True):
            render(page, source)
            slot = page.locator("[data-field]").nth(target["index"])
            slot.evaluate(
                """(e,[text,clip])=>{
                const wrapper=document.createElement('span');
                Object.assign(wrapper.style,{display:'inline-block',height:'36px',
                    overflow:'hidden',verticalAlign:'top',font:'11px/15px sans-serif',
                    letterSpacing:'0px',whiteSpace:clip?'nowrap':'normal',
                    overflowWrap:clip?'normal':'anywhere'});
                e.before(wrapper);wrapper.append(e);
                e.style.cssText='display:inline;position:static;';
                e.textContent=text;
                const range=document.createRange();
                range.setStart(e.firstChild,0);range.setEnd(e.firstChild,text.length-1);
                const width=Math.ceil(range.getBoundingClientRect().width);
                wrapper.style.width=width+'px';e.textContent='AB12';
            }""",
                [stress, clipped],
            )
            payload = page.evaluate(
                "()=>{"
                + script
                + ";return document.getElementById("
                + json.dumps(MARKER)
                + ").textContent;}"
            )
            raw = json.loads(unquote(payload))
            observed = next(
                (e for e in raw["legacy"]["fields"] if e["key"] == target["id"]), None
            )
            suffix = "clip" if clipped else "wrap"
            geometry = slot.evaluate("""e=>{
              const text=e.firstChild, r=document.createRange();
              r.setStart(text,text.length-1);r.setEnd(text,text.length);
              const g=r.getBoundingClientRect(),w=e.parentElement.getBoundingClientRect();
              return {last:e.textContent.at(-1), last_bottom:g.bottom-w.top,
                      last_left:g.left-w.left,last_right:g.right-w.left,
                      width:w.width,height:w.height};
            }""")
            results[suffix] = {
                "target": observed,
                "counts": robust(raw)["clipped_field_count"],
                "glyph_geometry": geometry,
            }
            if screenshot_dir:
                slot.locator("..").screenshot(
                    path=screenshot_dir / f"{name}-{suffix}.png"
                )
        wrap, clip = (results[k]["target"] for k in ("wrap", "clip"))
        normal_glyph, clipped_glyph = (
            results[k]["glyph_geometry"] for k in ("wrap", "clip")
        )
        manufactured = (
            normal_glyph["last_right"] <= normal_glyph["width"] + 1
            and normal_glyph["last_bottom"] <= normal_glyph["height"] + 1
            and clipped_glyph["last_right"] > clipped_glyph["width"] + 1
        )
        status = (
            "invalid_control"
            if not manufactured
            else "abstained"
            if wrap is None or clip is None
            else "normal_flagged"
            if wrap["broken"]
            else "detected"
            if "clip" in clip["why"]
            else "missed"
        )
        return {"id": name, "status": status, "field": target["id"], **results}
    finally:
        page.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("document_gen", type=Path)
    parser.add_argument("--images", type=Path)
    args = parser.parse_args()
    if args.images:
        args.images.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            executable_path="/usr/bin/chromium",
            args=["--no-sandbox", "--disable-background-networking"],
        )
        result = [
            evaluate(browser, name, src, args.images)
            for name, src in sources(args.document_gen / "docgen/forms")
        ]
        browser.close()
    print(json.dumps(result, indent=2))
