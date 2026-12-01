"""Exploratory true block-reorder control on bank PDF backgrounds; crop-assisted OCR."""

import json, sys, tempfile, subprocess
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw, ImageFont
from external import ocr
from fidelity_current import score
from score_template import same_fill, ident
from layout_v5 import anchors, layout_distance

root = Path(sys.argv[1]) / "docgen/forms"


def run(row):
    name = row["id"]
    form = root / name
    meta = json.loads((form / "fields.json").read_text())
    with tempfile.TemporaryDirectory() as d:
        base = Path(d) / "p"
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
                "1190",
                "-scale-to-y",
                "-1",
                form / "look/original.pdf",
                base,
            ],
            check=True,
        )
        im = Image.open(base.with_suffix(".png")).convert("RGB")
    w, h = im.size
    sx = w / meta["pages"][0]["width"]
    sy = h / meta["pages"][0]["height"]
    keep = []
    for x in meta["items"]:
        if (
            x.get("page") != 0
            or x.get("t") != "text"
            or not x.get("key")
            or not x.get("label")
            or "rect" not in x
        ):
            continue
        a, b, c, d = [round(v * s) for v, s in zip(x["rect"], (sx, sy, sx, sy))]
        if not (0 <= a < c <= w and 0 <= b < d <= h and c - a >= 50 and d - b >= 18):
            continue
        if any(
            k == x["key"] or (a < r and c > l and b < t and d > y)
            for k, _, (l, y, r, t) in keep
        ):
            continue
        keep.append((x["key"], x["label"], (a, b, c, d)))
    cuts = [
        y
        for y in range(int(0.3 * h), int(0.7 * h))
        if all(not b < y < d for _, _, (_, b, _, d) in keep)
        and any(d <= y for _, _, (_, b, _, d) in keep)
        and any(b >= y for _, _, (_, b, _, d) in keep)
    ]
    if len(keep) < 4 or not cuts:
        return {"id": name, "eligible": False, "fields": len(keep)}
    y = min(cuts, key=lambda v: abs(v - h / 2))
    keep = keep[:40]
    n = len(keep)
    vals = [str(3172 + 19 * i) for i in range(n)]
    if not all(
        any((box[1] < y) == side for _, _, box in keep) for side in [False, True]
    ):
        return {"id": name, "eligible": False, "fields": n}

    def doc(v):
        return {
            "complete": True,
            "fields": [
                dict(
                    label=label,
                    section="",
                    headers=[],
                    value=value,
                    state="filled" if value else "unreadable",
                )
                for (_, label, _), value in zip(keep, v)
            ],
        }

    out = {"id": name, "eligible": True, "fields": n, "conditions": []}
    canonical = doc(vals)
    for swap in (False, True):
        v = vals.copy()
        if swap:
            v[0], v[1] = v[1], v[0]
        a = im.copy()
        draw = ImageDraw.Draw(a)
        for (_, _, (x, t, r, b)), value in zip(keep, v):
            draw.rectangle((x, t, r - 1, b - 1), fill="white")
            draw.text(
                (x + 1, (t + b) // 2),
                value,
                font=ImageFont.truetype(
                    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", 16
                ),
                anchor="lm",
                fill="black",
            )
        for moved in (False, True):
            target = a
            if moved:
                target = Image.new("RGB", im.size, "white")
                target.paste(a.crop((0, y, w, h)), (0, 0))
                target.paste(a.crop((0, 0, w, y)), (0, h - y))
            fields = []
            patches = []
            for (key, label, (x, t, r, b)), value in zip(keep, v):
                dy = (h - y if t < y else -y) if moved else 0
                box = (x, t + dy, r, b + dy)
                patches.append(target.crop(box))
                fields.append(
                    dict(
                        id=key, box=box, page=0, slot=True, state="filled", value=value
                    )
                )
            snap = {"pages": [{"box": [0, 0, w, h]}], "fields": fields}
            if not moved:
                observed = ocr(patches)
                control = [p.tobytes() for p in patches]
            else:
                assert control == [p.tobytes() for p in patches]
            if not swap and not moved:
                left = snap
            z = score(canonical, doc(observed))
            q = score(canonical, doc(v))
            ok, _ = same_fill(left, snap)
            dscore = layout_distance(
                anchors(left, ident(left)), anchors(snap, ident(snap))
            )["score"]
            out["conditions"].append(
                dict(
                    swap=swap,
                    moved=moved,
                    oracle=q["relation_counts"].get("correct", 0) / n,
                    ocr=z["relation_counts"].get("correct", 0) / n,
                    layout=dscore if ok else None,
                    raw_distance=dscore,
                )
            )
    return out


rows = [
    r
    for r in json.loads(Path(__file__).with_name("domestic.json").read_text())
    if r["id"].startswith("hf")
]
with ThreadPoolExecutor(max_workers=4) as pool:
    print(json.dumps(list(pool.map(run, rows)), indent=1))
