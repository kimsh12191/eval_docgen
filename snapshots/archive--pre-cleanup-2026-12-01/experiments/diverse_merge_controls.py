"""Split one explicit colspan on each archived HTML and test rendered grid scores."""

import argparse
import json
from pathlib import Path

from playwright.sync_api import sync_playwright

from layout_v5 import structure_summary, table_blocks
from replay_validation import ROOT


def evaluate(browser, folder, out):
    page = browser.new_page(viewport={"width": 980, "height": 1600})
    page.route("**/*", lambda route: route.abort())
    try:
        page.set_content((folder / "gen_opus.html").read_text(encoding="utf-8"))
        page.evaluate("document.fonts.ready")
        options = page.locator("th[colspan], td[colspan]").evaluate_all("""xs => xs.map((e,i)=>{
          const r=e.getBoundingClientRect(), table=e.closest('table');
          return {i, span:e.colSpan, width:table?.getBoundingClientRect().width??0,
                  visible:r.width>0&&r.height>0, label:e.innerText.trim().slice(0,100),
                  html_before:e.outerHTML.slice(0,400)};
        })""")
        eligible = [
            o for o in options if o["width"] >= 200 and o["span"] >= 2 and o["visible"]
        ]
        if not eligible:
            return {"id": folder.name, "status": "no_eligible_cell"}
        target = eligible[0]
        target["before_bounds"] = (
            page.locator("th[colspan], td[colspan]").nth(target["i"]).bounding_box()
        )
        intact, changed = (
            out / f"{folder.name}-{label}.png" for label in ("intact", "split")
        )
        page.screenshot(path=intact)
        target["after_bounds"] = (
            page.locator("th[colspan], td[colspan]")
            .nth(target["i"])
            .evaluate("""e=>{
          e.colSpan-=1;
          const cell=document.createElement(e.tagName.toLowerCase());cell.textContent='';
          e.after(cell);
          const r=cell.getBoundingClientRect();
          return {x:r.x,y:r.y,width:r.width,height:r.height};
        }""")
        )
        page.screenshot(path=changed)
        result = table_blocks([intact], [changed], table_rules=True)
        summary = structure_summary(result)
        # Check whether any detected grid discrepancy lands in the altered slot.
        box = target["before_bounds"]

        def touches(cell):
            l, t, r, b = cell[0]
            return (
                l < box["x"] + box["width"]
                and r > box["x"]
                and t < box["y"] + box["height"]
                and b > box["y"]
            )

        blocks = [*result["blocks"], *result.get("candidate_blocks", [])]
        found = any(touches(cell) for block in blocks for cell in block["cell_regions"])
        return {
            "id": folder.name,
            "target": target,
            "G": result["G"],
            **summary,
            "target_localized": found,
        }
    finally:
        page.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("images", type=Path)
    args = parser.parse_args()
    args.images.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            executable_path="/usr/bin/chromium",
            args=["--no-sandbox", "--disable-background-networking"],
        )
        results = [
            evaluate(browser, folder, args.images)
            for folder in sorted((ROOT / "data_v9").iterdir())
            if (folder / "gen_opus.html").exists()
        ]
        browser.close()
    print(json.dumps(results, indent=2, ensure_ascii=False))
