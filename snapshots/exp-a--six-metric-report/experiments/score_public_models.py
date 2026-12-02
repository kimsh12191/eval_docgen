"""Score generated HTML text/visible pixels. No active scripts or external resources are run."""

import json, subprocess, sys
from pathlib import Path
from bs4 import BeautifulSoup
from PIL import Image
from playwright.sync_api import sync_playwright
from grid2d import score
from render_audit_v5 import browser_script, MARKER
from evaluate_v5 import robust
from score_template import same_fill, ident
from layout_v5 import anchors, layout_distance
from urllib.parse import unquote

src = Path(sys.argv[1]) / "docgen/forms"
work = Path(sys.argv[2])
tess = Path(sys.argv[3])
dest = Path(sys.argv[4])
dest.mkdir(exist_ok=True)


from functools import lru_cache


@lru_cache(maxsize=64)
def read(p):
    text = subprocess.check_output(
        [
            "tesseract",
            p,
            "stdout",
            "--tessdata-dir",
            tess,
            "-l",
            "kor+eng",
            "--psm",
            "11",
        ],
        stderr=subprocess.DEVNULL,
    ).decode()
    return "".join(text.split())


rows = []
snapshots = {}
with sync_playwright() as pw:
    b = pw.chromium.launch(
        executable_path="/usr/bin/chromium",
        args=["--no-sandbox", "--disable-background-networking"],
    )
    for p in sorted(work.glob("*_*.json")):
        r = json.loads(p.read_text())
        if not isinstance(r, dict) or "model" not in r:
            continue
        fid = r["form"]
        original = work / (fid + ".png")
        w, h = Image.open(original).size
        txt = r["text"]
        parsed = BeautifulSoup(txt, "html.parser")
        tagged = bool(
            parsed.find(
                [
                    "html",
                    "body",
                    "table",
                    "form",
                    "div",
                    "section",
                    "label",
                    "input",
                    "span",
                    "p",
                    "article",
                    "h1",
                    "h2",
                    "dl",
                    "header",
                ]
            )
        )
        for tag in parsed.find_all(
            [
                "script",
                "iframe",
                "object",
                "embed",
                "link",
                "meta",
                "base",
                "img",
                "svg",
                "audio",
                "video",
            ]
        ):
            tag.decompose()
        for tag in parsed.find_all():
            tag.attrs = {
                k: v
                for k, v in tag.attrs.items()
                if k
                in (
                    "class",
                    "id",
                    "style",
                    "rowspan",
                    "colspan",
                    "data-field",
                    "type",
                    "value",
                )
            }
        context = b.new_context(
            java_script_enabled=False, viewport={"width": w, "height": h}
        )
        pg = context.new_page()
        pg.route("**/*", lambda route: route.abort())
        pg.set_content(str(parsed) if tagged else "<html></html>")
        result_png = work / (p.stem + ".png")
        pg.screenshot(path=result_png)
        n = pg.locator("[data-field]").count()
        # Only the evaluator script runs through DevTools; page scripts remain disabled.
        measurement = pg.evaluate(
            "() => {"
            + browser_script(stress_empty=True)
            + "; return document.getElementById("
            + json.dumps(MARKER)
            + ").textContent;}"
        )
        audit = json.loads(unquote(measurement))
        snapshots[(r["model"], fid, r["mode"])] = audit["normal"]
        stress = robust(audit)["field_robustness"]
        context.close()
        fields = json.loads((src / fid / "fields.json").read_text())
        labels = (
            [v.get("label", "") for v in fields.get("items", []) if v.get("page") == 0]
            if "items" in fields
            else [v.get("label", "") for v in fields["fields"].values()]
        )
        source_text = read(original)
        output_text = read(result_png)
        labels = sorted(
            {
                x
                for x in labels
                if len(x.strip()) >= 2 and "".join(x.split()) in source_text
            }
        )
        tracers = (
            json.loads((work / (fid + "-tracers.json")).read_text())
            if fid.startswith("hf")
            else []
        )
        rows.append(
            {
                **r,
                "html": tagged,
                "slots": n,
                "robustness": stress,
                "label_n": len(labels),
                "label_ok": sum("".join(x.split()) in output_text for x in labels),
                "tracers": len(tracers),
                "source_tracers": sum(x in source_text for x in tracers),
                "output_tracers": sum(x in output_text for x in tracers),
                "G": score([str(original)], [str(result_png)], table_rules=True)[0]
                if tagged
                else None,
            }
        )
    b.close()
for row in rows:
    a = snapshots.get((row["model"], row["form"], "faithful"))
    b = snapshots.get((row["model"], row["form"], "reorder"))
    row["peer_distance"] = (
        layout_distance(anchors(a, ident(a)), anchors(b, ident(b)))["score"]
        if a and b and same_fill(a, b)[0]
        else None
    )
(dest / "results.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1))
