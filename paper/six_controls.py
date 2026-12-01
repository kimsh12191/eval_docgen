"""Run six controlled comparisons using the v9 pension and building forms."""

import argparse
import io
import json
import re
import subprocess
from pathlib import Path
from urllib.parse import unquote

import numpy as np
from bs4 import BeautifulSoup
from PIL import Image, ImageDraw, ImageOps
from playwright.sync_api import sync_playwright

from evaluate_v5 import robust
from fidelity_current import score
from layout_v5 import table_blocks
from grid2d import score as grid_score
from render_audit_v5 import HERE, MARKER, browser_script
from replay_validation import ROOT, browser_pilot
from score_template import compare_peer_layout

PENSION = ROOT / "data_v9/hana_pension/gen_opus.html"
BUILDING = ROOT / "data_v9/gov_building/gen_opus.html"
SNAPSHOT = (HERE / "render_audit_v5.js").read_text(encoding="utf-8")


def load_html(page, dom):
    page.set_content(str(dom), wait_until="domcontentloaded")
    page.evaluate("document.fonts.ready")


def render(page, output, region=None):
    raw = page.locator(region).screenshot() if region else page.screenshot()
    output.write_bytes(raw)
    return Image.open(io.BytesIO(raw)).convert("RGB")


def pixels(page, bounds):
    return Image.open(io.BytesIO(page.screenshot(clip=bounds))).convert("RGB")


def read_text(image, language, tessdata):
    image = ImageOps.expand(
        image.resize((image.width * 2, image.height * 2)), border=12, fill="white"
    )
    buf = io.BytesIO()
    image.save(buf, format="PNG")
    args = ["tesseract", "stdin", "stdout", "--psm", "7", "-l", language]
    if tessdata:
        args.extend(["--tessdata-dir", str(tessdata)])
    return (
        subprocess.check_output(args, input=buf.getvalue(), stderr=subprocess.DEVNULL)
        .decode()
        .strip()
    )


def field_removal(page, out, tessdata):
    data = PENSION.read_text(encoding="utf-8")
    key = "basic_info.name"
    others = [
        "basic_info.birth_date",
        "basic_info.account_number",
        "continuous.corporate.product_1.ratio",
        "one_time.product_1.ratio",
    ]
    labels = dict(
        zip(
            [key, *others],
            ["성명", "생년월일", "계좌번호", "계속성 매수비율", "일회성 매수비율"],
        )
    )
    audited = [key, *others]
    docs = {}
    evidence = {}
    regions = {}
    for case in ("intact", "removed", "blank"):
        dom = BeautifulSoup(data, "html.parser")
        if case == "removed":
            cell = dom.select_one(f'[data-field="{key}"]').find_parent("td")
            for target in (cell.find_previous_sibling("th"), cell):
                target.clear()
                target["style"] = str(target.get("style", "")) + ";visibility:hidden"
        if case == "blank":
            dom.select_one(f'[data-field="{key}"]').clear()
        load_html(page, dom)
        render(page, out / f"field-{case}.png")
        occurrences = []
        for field in audited:
            locator = page.locator(f'[data-field="{field}"]')
            if case == "intact":
                regions[field] = locator.bounding_box()
            bounds = regions[field]
            crop = pixels(page, bounds)
            pixel_array = np.asarray(crop)
            # Use dark character pixels in the original value region as the presence check.
            ink = int(np.count_nonzero(pixel_array.mean(axis=2) < 150))
            if field == key:
                crop.save(out / f"field-{case}-target.png")
                evidence[case] = {
                    "target": field,
                    "dark_pixels": ink,
                    "value_ocr_diagnostic": read_text(
                        crop, "kor+eng" if tessdata else "eng", tessdata
                    ),
                }
            else:
                evidence[case].setdefault("control_dark_pixels", {})[labels[field]] = (
                    ink
                )
            if ink:
                occurrences.append(
                    {
                        "label": labels[field],
                        "section": "",
                        "headers": [],
                        "state": "unreadable",
                        "value": "",
                    }
                )
        docs[case] = {"complete": True, "fields": occurrences}
    return {
        "intact": score(docs["intact"], docs["intact"])["confirmed_field_fraction"],
        "removed": score(docs["intact"], docs["removed"])["confirmed_field_fraction"],
        "missing": score(docs["intact"], docs["removed"])["missing"],
        "evidence": evidence,
    }


def stress_pair(page, out):
    source = PENSION.read_text(encoding="utf-8")
    field = "system_print_area"
    audit_script = browser_script(stress_empty=True)
    filler = re.search(r"const FILL = '([^']+)'", audit_script)[1]
    stress_text = (filler * 2)[:24]
    result = {}
    reference_geometry = None
    for mode in ("wrap", "clip", "self-clip"):
        dom = BeautifulSoup(source, "html.parser")
        dom.select_one(".print").clear()
        dom.select_one(".print").append(
            BeautifulSoup(
                f'<div id="long-test" style="position:absolute;left:20px;top:20px;width:450px;height:72px;'
                f'text-align:left;letter-spacing:0;font:16px/22px sans-serif;color:#111">'
                f'<span data-field="{field}">AB12</span></div>',
                "html.parser",
            )
        )
        load_html(page, dom)
        container = page.locator("#long-test")
        geom = container.evaluate(
            """(el, [text, mode]) => {
          const span=el.firstElementChild;
          span.textContent=text;
          const range=document.createRange();
          range.setStart(span.firstChild,0);range.setEnd(span.firstChild,text.length-1);
          const width=Math.ceil(range.getBoundingClientRect().width);
          span.textContent='AB12';
          el.style.width=width+'px';
          el.style.whiteSpace=mode==='wrap'?'normal':'nowrap';
          el.style.overflowWrap=mode==='wrap'?'anywhere':'normal';
          el.style.overflow=mode==='self-clip'?'visible':'hidden';
          if(mode==='self-clip') Object.assign(span.style,{display:'inline-block',width:width+'px',overflow:'hidden'});
          return {width};
        }""",
            [stress_text, mode],
        )
        encoded = page.evaluate(
            "() => {"
            + audit_script
            + ";return document.getElementById("
            + json.dumps(MARKER)
            + ").textContent;}"
        )
        data = json.loads(unquote(encoded))
        row = next(f for f in data["legacy"]["fields"] if f["key"] == field)
        render(page, out / f"long-{mode}.png")
        render(page, out / f"long-{mode}-target.png", "#long-test")
        crop = Image.open(out / f"long-{mode}-target.png").convert("L")
        ink = np.asarray(crop) < 150
        check = container.evaluate("""el=>{
          const node=el.firstElementChild.firstChild;
          const g=document.createRange(); g.setStart(node,node.length-1);g.setEnd(node,node.length);
          const last=g.getBoundingClientRect(), box=el.getBoundingClientRect();
          return {text:node.textContent, last_right:last.right-box.left,
                  last_top:last.top-box.top, last_left:last.left-box.left};
        }""")
        geometry = {**geom, **check}
        if reference_geometry is None:
            reference_geometry = geometry["text"]
        assert reference_geometry == geometry["text"] == stress_text
        result[mode] = {
            "target": row,
            "full_form": robust(data),
            "last_character": geometry,
            "bottom_line_dark_pixels": int(ink[24:, :].sum()),
        }
    return result


def structure_pair(page, out):
    output = {}
    for name, source, selector, n in (
        ("pension", PENSION, "table.f", 1),
        ("building", BUILDING, "table.t3", 0),
    ):
        text = source.read_text(encoding="utf-8")
        captures = {}
        for mode in ("intact", "split"):
            dom = BeautifulSoup(text, "html.parser")
            table = dom.select(selector)[n]
            table["id"] = "structural-control"
            if mode == "split":
                if name == "building":
                    merged = table.select_one('td[colspan="5"]')
                    merged["colspan"] = "4"
                    blank = dom.new_tag("td")
                    merged.insert_after(blank)
                else:
                    merged = table.select_one('th[rowspan="6"]')
                    merged["rowspan"] = "5"
                    last = merged.parent.find_next_siblings("tr", limit=5)[-1]
                    last.insert(0, dom.new_tag("th"))
            load_html(page, dom)
            path = out / f"{name}-structure-{mode}.png"
            render(page, path)
            region = out / f"{name}-table-{mode}.png"
            render(page, region, "#structural-control")
            captures[mode] = (path, region)
        intact, intact_table = captures["intact"]
        split, split_table = captures["split"]
        im = Image.open(intact).convert("RGB")
        exterior = Image.new("RGB", (im.width, im.height + 32), "white")
        exterior.paste(im)
        ImageDraw.Draw(exterior).line(
            (0, im.height + 16, im.width - 1, im.height + 16), fill="black"
        )
        border = out / f"{name}-structure-exterior.png"
        exterior.save(border)
        result = {}
        for kind, path in (("intact", intact), ("split", split), ("exterior", border)):
            scores = table_blocks([intact], [path], table_rules=True)
            result[kind] = {"G": scores["G"]}
            for side, field in (
                ("reference", "blocks"),
                ("candidate", "candidate_blocks"),
            ):
                result[kind][side + "_changed_blocks"] = [
                    {key: b[key] for key in ("page", "bounds", "different")}
                    for b in scores.get(field, [])
                    if b["different"]
                ]
        result["table_only_split"] = grid_score(
            [intact_table], [split_table], table_rules=True
        )[0]
        output[name] = result
    return output


def translation_pair(page, out):
    """Render the whole form at two offsets on the same larger canvas."""
    audit = (HERE / "render_audit_v5.js").read_text(encoding="utf-8")
    source = PENSION.read_text(encoding="utf-8")
    page.set_viewport_size({"width": 994, "height": 1123})
    captures = []
    for offset in (0, 100):
        dom = BeautifulSoup(source, "html.parser")
        style = dom.new_tag("style")
        style.string = f".page{{width:994px}} .page > *{{translate:{offset}px 0}}"
        dom.head.append(style)
        load_html(page, dom)
        render(page, out / f"translation-{offset}.png")
        captures.append(page.evaluate("() => {" + audit + ";return auditSnapshot();}"))
    return compare_peer_layout(*captures, inputs=("source", "source"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--tessdata", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    layout = browser_pilot(args.output)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            executable_path="/usr/bin/chromium",
            args=["--no-sandbox", "--disable-background-networking"],
        )
        page = browser.new_page(viewport={"width": 794, "height": 1123})
        page.route("**/*", lambda route: route.abort())
        results = {
            "field_removal": field_removal(page, args.output, args.tessdata),
            "robustness": stress_pair(page, args.output),
            "table_structure": structure_pair(page, args.output),
            "value_and_layout": layout,
            "whole_page_translation": translation_pair(page, args.output),
        }
        browser.close()
    (args.output / "six-controls.json").write_text(
        json.dumps(results, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    main()
