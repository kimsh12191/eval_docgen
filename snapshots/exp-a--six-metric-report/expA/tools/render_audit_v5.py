"""Rerender static experiment HTML with a local Chromium headless executable."""
from __future__ import annotations

import argparse
import json
import re
import secrets
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image

HERE = Path(__file__).parent
ROOT = HERE.parent
MARKER = "__docgen_audit_v5_data__"
SCREEN = (1200, 2600)


def instrument(text, script):
    nonce = secrets.token_hex(16)
    csp = ('<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; '
           f"script-src 'nonce-{nonce}'; style-src 'unsafe-inline'; img-src data:; "
           "font-src data:; base-uri 'none'; form-action 'none'\">")
    if re.search(r"<head\b[^>]*>", text, re.I):
        text = re.sub(r"<head\b[^>]*>", lambda m: m[0] + csp, text, count=1, flags=re.I)
    else:
        text = csp + text
    node = f'<script nonce="{nonce}">{script}</script>'
    return re.sub(r"</body\s*>", lambda m: node + m[0], text, count=1, flags=re.I) if re.search(
        r"</body\s*>", text, re.I) else text + node


def run(exe, path, script, screenshot=False, screen=SCREEN):
    with tempfile.TemporaryDirectory(prefix="docgen-render-", dir=Path.cwd()) as d:
        work = Path(d)
        html = work / "audit.html"
        png = work / "audit.png"
        html.write_text(instrument(path.read_text(encoding="utf-8"), script), encoding="utf-8")
        cmd = [str(exe), "--headless", "--no-sandbox", "--disable-gpu", "--hide-scrollbars",
               "--disable-background-networking", "--no-proxy-server",
               "--host-resolver-rules=MAP * ~NOTFOUND", "--force-device-scale-factor=1",
               f"--user-data-dir={work / 'profile'}", f"--window-size={screen[0]},{screen[1]}"]
        cmd += [f"--screenshot={png}"] if screenshot else ["--dump-dom"]
        p = subprocess.run(cmd + [html.as_uri()], capture_output=True, timeout=35, check=True)
        if screenshot:
            with Image.open(png) as im:
                return im.copy()
        found = re.search(rb'<script\b[^>]*\bid="' + MARKER.encode() + rb'"[^>]*>([^<]*)</script>', p.stdout)
        if not found:
            raise RuntimeError(f"Missing Chromium audit data in {path}: {p.stderr.decode(errors='replace')[-1400:]}")
        import urllib.parse
        result = json.loads(urllib.parse.unquote(found[1].decode("ascii")))
        if "error" in result:
            raise RuntimeError(f"{path}: {result['error']}")
        return result


def browser_script(probe=None, *, stress_empty=False):
    legacy = (HERE / "pw.js").read_text(encoding="utf-8")
    head = legacy[legacy.index("const FILL ="):legacy.index("async function open")]
    start = legacy.index("const HELPERS =")
    helpers = legacy[start:legacy.index("const STRESS2 =", start)]
    stress = legacy[legacy.index("const STRESS2 ="):legacy.index("// 값 칸 밖 인쇄")]
    snapshot = (HERE / "render_audit_v5.js").read_text(encoding="utf-8")
    definition = re.search(r"const HELPERS = `(.*?)`;", helpers, re.S)[1]
    stress = stress.replace("eval(window.__helpers);", definition)
    return head + stress + snapshot + f"""
    const node=document.createElement('script');
    node.type='application/json'; node.id={json.dumps(MARKER)};
    try {{
      const normal = auditSnapshot();
      const row = document.querySelectorAll('tr')[{json.dumps(probe)}];
      let expected_boundary=null;
      if(row) {{
        const cells=[...row.cells], i=Math.floor((cells.length-1)/2);
        const a=cells[i].getBoundingClientRect(), b=cells[i+1].getBoundingClientRect();
        const roots=[...document.querySelectorAll('.page')];
        const root=(roots.find(e=>e.contains(row))||document.body).getBoundingClientRect();
        expected_boundary=[(a.right+b.left)/2-root.left, Math.max(a.top,b.top)-root.top,
                           Math.min(a.bottom,b.bottom)-root.top];
      }}
      const legacy = STRESS2({{FILL, stressEmpty: {json.dumps(stress_empty)}}});
      const stress = auditSnapshot();
      node.textContent=encodeURIComponent(JSON.stringify({{normal,stress,legacy,expected_boundary}}));
    }} catch(e) {{
      node.textContent=encodeURIComponent(JSON.stringify({{error:e.stack}}));
    }}
    document.body.append(node);
    """


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--chromium", required=True, type=Path)
    p.add_argument("--output", required=True, type=Path)
    p.add_argument("--screens", type=Path, help="Optional rendered page PNGs for table evaluation")
    p.add_argument("--workers", type=int, default=3)
    p.add_argument("--swaps", action="store_true", help="Include the value-swap control for each form")
    args = p.parse_args()
    jobs = []
    for d in sorted((ROOT / "data").iterdir()):
        optional = [d/"syn_swap.html"] if args.swaps else []
        for path in [d / "I.html", *sorted(d.glob("gen_*/t*.html")), d / "syn_merge1.html", *optional]:
            if path.exists():
                jobs.append((d.name, path))
    js = browser_script()
    def render(job):
        form, path = job
        merge_spec = path.parent/"merge.json"
        probe = json.loads(merge_spec.read_text(encoding="utf-8"))["rows"]["merge1"][0] if (
            path.stem == "I" and merge_spec.exists()) else None
        result = run(args.chromium, path, browser_script(probe) if probe is not None else js)
        name = f"{path.parent.name.replace('gen_', '')}_{path.stem}" if path.parent.name.startswith("gen_") else path.stem
        if args.screens:
            boxes = [tuple(round(c) for c in page["box"]) for page in result["normal"]["pages"]]
            size = SCREEN[0], max(SCREEN[1], max(box[3] for box in boxes)+20)
            im = run(args.chromium, path, "", screenshot=True, screen=size)
            args.screens.mkdir(parents=True, exist_ok=True)
            for i, box in enumerate(boxes, 1):
                if box[0]<0 or box[1]<0 or box[2]>im.width or box[3]>im.height:
                    raise ValueError(f"Page outside screenshot: {path}, {box}")
                im.crop(box).save(args.screens / f"{form}_{name}_p{i}.png")
        return form, name, result
    data = {}
    with ThreadPoolExecutor(args.workers) as pool:
        for form, name, result in pool.map(render, jobs):
            data.setdefault(form, {})[name] = result
            print(form, name, flush=True)
    args.output.write_text(json.dumps(data, ensure_ascii=False, indent=1)+"\n", encoding="utf-8")


if __name__ == "__main__":
    main()
