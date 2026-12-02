"""Minimal headless-Chromium helpers for u2 (copied from expA/tools/render_audit_v5.py: instrument, run, MARKER)."""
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
