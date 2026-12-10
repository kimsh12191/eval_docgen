"""Render generated HTML to PNG so the pipeline always reads images.

The metrics read pixels, never HTML source. An HTML page is rendered once with
headless Chromium (Playwright) and cached next to the run as a full-page PNG.
Settings are fixed and recorded in the run (render_meta.json).
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

RENDER = {"engine": "playwright-chromium", "viewport_width": 1240, "viewport_height": 1754,
          "device_scale_factor": 1, "full_page": True, "wait": "networkidle"}


def launch(pw):
    """Chromium from Playwright; DOCGEN_CHROMIUM_PATH (or M1_CHROMIUM_PATH) overrides it."""
    exe = os.environ.get("DOCGEN_CHROMIUM_PATH") or os.environ.get("M1_CHROMIUM_PATH")
    if exe:
        return pw.chromium.launch(executable_path=exe, args=["--no-sandbox"])
    try:
        return pw.chromium.launch()
    except Exception:  # noqa: BLE001 - browser build missing; try a known preinstalled one
        for cand in ("/opt/pw-browsers/chromium", "/usr/bin/chromium", "/usr/bin/chromium-browser"):
            if Path(cand).is_file():
                return pw.chromium.launch(executable_path=cand, args=["--no-sandbox"])
        raise


def is_html(path: str) -> bool:
    return Path(path).suffix.lower() in (".html", ".htm")


def to_images(paths: list[str], cache_dir: Path) -> list[str]:
    """Return image paths; HTML entries are rendered into cache_dir."""
    if not any(is_html(p) for p in paths):
        return list(paths)
    from playwright.sync_api import sync_playwright

    cache_dir.mkdir(parents=True, exist_ok=True)
    out = []
    with sync_playwright() as pw:
        browser = launch(pw)
        page = browser.new_page(viewport={"width": RENDER["viewport_width"], "height": RENDER["viewport_height"]},
                                device_scale_factor=RENDER["device_scale_factor"])
        for p in paths:
            if not is_html(p):
                out.append(p)
                continue
            digest = hashlib.sha256(Path(p).read_bytes()).hexdigest()[:16]
            png = cache_dir / f"{Path(p).stem}_{digest}.png"
            if not png.exists():
                page.goto(Path(p).resolve().as_uri(), wait_until=RENDER["wait"])
                page.screenshot(path=str(png), full_page=RENDER["full_page"])
            out.append(str(png))
        browser.close()
    (cache_dir / "render_meta.json").write_text(json.dumps(RENDER, indent=2), encoding="utf-8")
    return out
