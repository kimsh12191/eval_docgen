"""Render v7 variants with the v5 browser audit (normal + long-value stress) and save page PNGs.

    python expA/tools/render_v7.py --chromium /opt/pw-browsers/chromium-1243/chrome-linux64/chrome
"""
from __future__ import annotations

import argparse
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from known_groups_v7 import FORMS, ROOT
from render_audit_v5 import SCREEN, browser_script, run


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--chromium", required=True, type=Path)
    p.add_argument("--workers", type=int, default=4)
    args = p.parse_args()
    js = browser_script()
    jobs = [(f, path) for f in FORMS for path in sorted((ROOT / "data" / f / "v7").glob("*.html"))]

    def render(job):
        form, path = job
        result = run(args.chromium, path, js)
        boxes = [tuple(round(c) for c in page["box"]) for page in result["normal"]["pages"]]
        size = SCREEN[0], max(SCREEN[1], max(b[3] for b in boxes) + 20)
        im = run(args.chromium, path, "", screenshot=True, screen=size)
        img = path.parent / "img"
        img.mkdir(exist_ok=True)
        for i, b in enumerate(boxes, 1):
            im.crop(b).save(img / f"{path.stem}_p{i}.png")
        return form, path.stem, result

    out = {}
    with ThreadPoolExecutor(args.workers) as pool:
        for form, name, result in pool.map(render, jobs):
            out.setdefault(form, {})[name] = result
            print(form, name, flush=True)
    for form, data in out.items():
        (ROOT / "data" / form / "v7" / "render.json").write_text(
            json.dumps(data, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
