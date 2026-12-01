"""v8 가변 표 렌더: v5 브라우저 검사(정상·긴 값) + 쪽 그림 1배(표 구조용)·2배(OCR용).

    python expA/tools/render_v8.py --chromium <chrome>
"""
from __future__ import annotations

import argparse
import json
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image

from render_audit_v5 import SCREEN, browser_script, instrument, run
from variable_v8 import OUT, paginate_js

DOCGEN = Path('/home/user/kimsh12191/document_gen')


def shot(exe, html: Path, size, scale, pre):
    with tempfile.TemporaryDirectory(prefix="v8-", dir=Path.cwd()) as d:
        png = Path(d) / "s.png"
        src = Path(d) / "page.html"
        src.write_text(instrument(html.read_text(encoding="utf-8"), pre), encoding="utf-8")
        html = src
        subprocess.run([str(exe), "--headless", "--no-sandbox", "--disable-gpu", "--hide-scrollbars",
                        "--no-proxy-server", "--host-resolver-rules=MAP * ~NOTFOUND",
                        f"--force-device-scale-factor={scale}", f"--user-data-dir={Path(d) / 'p'}",
                        f"--window-size={size[0]},{size[1]}", f"--screenshot={png}", html.resolve().as_uri()],
                       capture_output=True, timeout=60, check=True)
        with Image.open(png) as im:
            return im.copy()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--chromium", required=True, type=Path)
    ap.add_argument("--tables", nargs="+", default=["card", "yearly"])
    a = ap.parse_args()
    js = browser_script()
    jobs = [(t, p) for t in a.tables for p in sorted((OUT / t).glob("*.html"))]
    man = {t: json.loads((OUT / t / "manifest.json").read_text(encoding="utf-8"))["cases"] for t in a.tables}

    def one(job):
        t, p = job
        c = man[t][p.stem]
        pre = paginate_js(DOCGEN, c["header_repeat"]) if c["paginate"] else ""
        res = run(a.chromium, p, pre + js)
        boxes = [tuple(round(c) for c in pg["box"]) for pg in res["normal"]["pages"]]
        size = SCREEN[0], max(SCREEN[1], max(b[3] for b in boxes) + 20)
        img = p.parent / "img"
        img.mkdir(exist_ok=True)
        for scale in (1, 2):
            im = shot(a.chromium, p, size, scale, pre)
            for i, b in enumerate(boxes, 1):
                im.crop(tuple(c * scale for c in b)).save(img / f"{p.stem}_x{scale}_p{i}.png")
        return t, p.stem, res

    out = {}
    with ThreadPoolExecutor(4) as pool:
        for t, name, res in pool.map(one, jobs):
            out.setdefault(t, {})[name] = res
            print(t, name, "pages", len(res["normal"]["pages"]), flush=True)
    for t, v in out.items():
        (OUT / t / "render.json").write_text(json.dumps(v, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
