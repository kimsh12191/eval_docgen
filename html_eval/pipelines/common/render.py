"""Render generated HTML to PNG so the pipeline always reads images.

The metrics read pixels, never HTML source. An HTML page is rendered once with
headless Chromium (Playwright) and cached next to the run as a full-page PNG.
Settings come from the pipeline config ("render") and are recorded in the run
(render_meta.json).
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path



def launch(pw, exe: str = ""):
    """Chromium from Playwright; render.chromium_path (or DOCGEN_CHROMIUM_PATH) overrides it."""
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


def to_images(paths: list[str], cache_dir: Path, settings: dict) -> list[str]:
    """Return image paths; HTML entries are rendered into cache_dir."""
    if not any(is_html(p) for p in paths):
        return list(paths)
    from playwright.sync_api import sync_playwright

    cache_dir.mkdir(parents=True, exist_ok=True)
    out = []
    with sync_playwright() as pw:
        browser = launch(pw, settings.get("chromium_path", ""))
        page = browser.new_page(viewport={"width": settings["viewport_width"], "height": settings["viewport_height"]},
                                device_scale_factor=settings["device_scale_factor"])
        for p in paths:
            if not is_html(p):
                out.append(p)
                continue
            digest = hashlib.sha256(Path(p).read_bytes()).hexdigest()[:16]
            png = cache_dir / f"{Path(p).stem}_{digest}.png"
            if not png.exists():
                page.goto(Path(p).resolve().as_uri(), wait_until=settings["wait"])
                page.screenshot(path=str(png), full_page=settings["full_page"])
            out.append(str(png))
        browser.close()
    (cache_dir / "render_meta.json").write_text(json.dumps({"engine": "playwright-chromium", **{k: v for k, v in settings.items() if k != "chromium_path"}}, indent=2), encoding="utf-8")
    return out
