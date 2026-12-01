"""Replay v9 archived image reads, then test value/position independence on a real form."""
import argparse
import json
from itertools import combinations
from pathlib import Path

from evaluate_v7 import labelled
from fidelity_current import score
from grid2d import score as grid_score
from score_template import compare_peer_layout

ROOT = Path(__file__).resolve().parents[1] / "expA"


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def replay():
    archive = ROOT / "reads_v9"
    reads = {(v["form"], v["variant"]): labelled(load(archive / (key + ".json")))
             for key, v in load(archive / "key.json").items()}
    output = {}
    for directory in sorted((ROOT / "data_v9").iterdir()):
        if (directory.name, "example_a") not in reads:
            continue
        form = directory.name
        ref = directory / "example_x1.png"
        archives = load(directory / "render.json")
        cases = {}
        for (name, variant), candidate in reads.items():
            png = directory / (variant + "_x1.png")
            if name != form or not png.exists():
                continue
            counts = {}
            for source in ("example_a", "example_b"):
                fidelity = score(reads[form, source], candidate, form)
                counts[source] = {"fields": fidelity["confirmed_field_fraction"],
                                  "relation": fidelity["relation_preservation_on_judged_matches"],
                                  "relation_counts": fidelity["relation_counts"]}
            cases[variant] = {"read_counts": counts,
                              "grid": grid_score([ref], [png], table_rules=True)[0]}
        peers = {}
        for left, right in combinations(sorted(k for k in cases if k.startswith("gen_")), 2):
            peers[left + "__" + right] = compare_peer_layout(
                archives[left]["normal"], archives[right]["normal"], inputs=(form, form))
        output[form] = {"saved_images": cases, "layout_pairs": peers}
    return output


def browser_pilot(outdir):
    """Compare four renderings of the archived Hana pension template.

    Renderer coordinates locate two ratio crops for OCR. This validates the
    interception and scoring path with known anchors, not full-page reading.
    """
    import io
    import subprocess

    from bs4 import BeautifulSoup
    from PIL import Image
    from playwright.sync_api import sync_playwright
    from render_audit_v5 import HERE

    source = ROOT / "data_v9/hana_pension/gen_opus.html"
    ratios = [f"continuous.corporate.product_{i}.ratio" for i in (1, 2)]
    text = source.read_text(encoding="utf-8")
    snapshot_script = (HERE / "render_audit_v5.js").read_text(encoding="utf-8")
    original = BeautifulSoup(text, "html.parser")
    expected = [original.select_one(f'[data-field="{key}"]').get_text(strip=True) for key in ratios]

    def read(values):
        return {"complete": True, "fields": [
            {"label": "매수비율(%)", "headers": [], "section": f"기업부담금 상품 {i}",
             "state": "filled" if value else "unreadable", "value": value}
            for i, value in enumerate(values, 1)]}

    outdir.mkdir(parents=True, exist_ok=True)
    original_snapshot = None
    rows = {}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path="/usr/bin/chromium",
                                     args=["--no-sandbox", "--disable-background-networking"])
        page = browser.new_page(viewport={"width": 794, "height": 1123}, device_scale_factor=3)
        page.route("**/*", lambda route: route.abort())
        for name, move, swap in (("original", False, False), ("swap", False, True),
                                 ("moved", True, False), ("moved_and_swap", True, True)):
            dom = BeautifulSoup(text, "html.parser")
            if move:
                children = dom.select_one(".content").find_all(recursive=False)
                group = dom.new_tag("div", attrs={"class": "investment-columns"})
                left, right = dom.new_tag("div"), dom.new_tag("div")
                children[3].insert_before(group)
                group.extend([left, right])
                left.extend([node.extract() for node in children[3:6]])
                right.extend([node.extract() for node in children[6:8]])
                style = dom.new_tag("style")
                style.string = ".investment-columns{display:grid;grid-template-columns: 2fr 1fr;gap:15px;align-items:start}.investment-columns>div{min-width:0}.investment-columns td .hint{display:none}"
                dom.head.append(style)
            if swap:
                for key, value in zip(ratios, reversed(expected)):
                    dom.select_one(f'[data-field="{key}"]').string = value
            page.set_content(str(dom), wait_until="domcontentloaded")
            page.evaluate("document.fonts.ready")
            raw = page.screenshot()
            (outdir / (name + ".png")).write_bytes(raw)
            image = Image.open(io.BytesIO(raw))
            observed = []
            for key in ratios:
                box = page.locator(f'[data-field="{key}"]').bounding_box()
                coords = (box["x"], box["y"], box["x"] + box["width"], box["y"] + box["height"])
                crop = image.crop(tuple(round(x * 3) for x in coords)).convert("L")
                padded = Image.new("L", (crop.width + 22, crop.height + 22), 255)
                padded.paste(crop, (11, 11))
                buf = io.BytesIO()
                padded.save(buf, format="PNG")
                value = subprocess.check_output(
                    ["tesseract", "stdin", "stdout", "--psm", "7", "-c", "tessedit_char_whitelist=0123456789"],
                    input=buf.getvalue(), stderr=subprocess.DEVNULL).decode().strip()
                observed.append(value)
            snapshot = page.evaluate("() => {" + snapshot_script + ";return auditSnapshot();}")
            if original_snapshot is None:
                original_snapshot = snapshot
            layout = compare_peer_layout(original_snapshot, snapshot, inputs=("archived", "archived"))
            fidelity = score(read(expected), read(observed))
            left = {f["id"]: f for f in original_snapshot["fields"] if f["slot"]}
            right = {f["id"]: f for f in snapshot["fields"] if f["slot"]}
            changed_values = sorted(key for key in left.keys() & right.keys()
                                    if (left[key]["state"], left[key]["value"])
                                    != (right[key]["state"], right[key]["value"]))
            rows[name] = {"layout": layout, "ocr_ratios": observed,
                          "target_field_preservation": fidelity["confirmed_field_fraction"],
                          "relation_counts": fidelity["relation_counts"],
                          "dom_diagnostic": {"source_slots": len(left),
                                             "candidate_slots": len(right),
                                             "missing": sorted(left.keys() - right.keys()),
                                             "changed_values": changed_values}}
        browser.close()
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--browser-output", type=Path)
    args = parser.parse_args()
    results = {"archive_replay": replay()}
    if args.browser_output:
        results["browser_pilot"] = browser_pilot(args.browser_output)
    print(json.dumps(results, ensure_ascii=False, indent=2))
