"""Supplementary paired stress test on external government Jinja templates, first page."""

import html, json, sys, tempfile, subprocess
from pathlib import Path
from urllib.parse import unquote
from jinja2 import Environment, FileSystemLoader
from playwright.sync_api import sync_playwright
from render_audit_v5 import browser_script, MARKER
from evaluate_v5 import robust
from grid2d import score

root = Path(sys.argv[1]) / "docgen/forms"
rows = json.loads(Path(__file__).with_name("domestic.json").read_text())
results = []
with sync_playwright() as pw, tempfile.TemporaryDirectory() as tmp:
    browser = pw.chromium.launch(
        executable_path="/usr/bin/chromium",
        args=["--no-sandbox", "--disable-background-networking"],
    )
    for r in rows:
        name = r["id"]
        if not name.startswith("gov"):
            continue
        env = Environment(
            loader=FileSystemLoader([root / name / "look", root / "_common/templates"])
        )

        def field(k, *args, **kw):
            return '<span class="fv" data-field="' + html.escape(k) + '">1234</span>'

        body = env.get_template("template.html.j2").render(
            d={}, spec={"name": name}, f=field
        )
        row = {"id": name}
        for clip in [False, True]:
            p = browser.new_page(viewport={"width": 1200, "height": 1800})
            p.route("**/*", lambda route: route.abort())
            p.set_content(body, wait_until="domcontentloaded")
            p.evaluate("document.fonts.ready")
            p.evaluate(
                "document.querySelectorAll('.page ~ .page').forEach(el=>el.remove())"
            )
            if clip:
                p.add_style_tag(
                    content=".entry{max-width:6px!important;overflow:hidden!important;white-space:nowrap!important}"
                )
            if not clip:
                folder = Path(tmp)
                png = folder / "render.png"
                p.locator(".page").first.screenshot(path=png)
                subprocess.run(
                    [
                        "pdftoppm",
                        "-f",
                        "1",
                        "-l",
                        "1",
                        "-singlefile",
                        "-png",
                        "-scale-to-x",
                        str(round(p.locator(".page").first.bounding_box()["width"])),
                        "-scale-to-y",
                        "-1",
                        root / "official_sources" / (name + ".pdf"),
                        folder / "src",
                    ],
                    check=True,
                )
                row["natural_G"] = score(
                    [str(folder / "src.png")], [str(png)], table_rules=True
                )[0]
            p.add_script_tag(content=browser_script(stress_empty=True))
            audit = json.loads(unquote(p.locator("#" + MARKER).text_content()))
            row["clip" if clip else "base"] = robust(audit)["field_robustness"]
            p.close()
        results.append(row)
    browser.close()
print(json.dumps(results, indent=1))
