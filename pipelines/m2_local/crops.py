"""Cut a region out of a page image and enlarge it for the region reader.

bbox is page-normalized 0-1000. A margin (fraction of the page size) is added
on every side so a slightly tight bbox does not cut the region; the reader
reports truncation if it still does. Small crops are enlarged to at least
min_width pixels, by at most max_scale. Needs Pillow.
"""
from __future__ import annotations

import json
from pathlib import Path


def crop(page_png: str, bbox: list[float], out_png: Path, margin: float, min_width: int,
         max_scale: float) -> dict:
    out_png = Path(out_png)
    meta_path = out_png.with_suffix(".json")
    if out_png.exists() and meta_path.exists():
        return json.loads(meta_path.read_text(encoding="utf-8"))
    from PIL import Image

    with Image.open(page_png) as im:
        im = im.convert("RGB")
        W, H = im.size
        x0, y0, x1, y1 = (bbox[0] / 1000 * W, bbox[1] / 1000 * H, bbox[2] / 1000 * W, bbox[3] / 1000 * H)
        mx, my = margin * W, margin * H
        box = (max(0, int(x0 - mx)), max(0, int(y0 - my)), min(W, int(round(x1 + mx))), min(H, int(round(y1 + my))))
        part = im.crop(box)
        scale = min(max_scale, max(1.0, min_width / max(1, part.width)))
        if scale > 1.0:
            part = part.resize((round(part.width * scale), round(part.height * scale)), Image.LANCZOS)
        out_png.parent.mkdir(parents=True, exist_ok=True)
        part.save(out_png)
    meta = {"page": str(page_png), "bbox": bbox, "pixel_box": list(box), "page_size": [W, H],
            "scale": scale, "size": [part.width, part.height]}
    meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return meta
