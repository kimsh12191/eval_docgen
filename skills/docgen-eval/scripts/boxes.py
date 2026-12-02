"""Box reading for M7 (annotation–render agreement) and M3 (robustness). Standard library + Pillow.

    # 1. crop every annotated value box from the rendered pages into numbered sheets (20 boxes per sheet)
    python skills/docgen-eval/scripts/boxes.py make --manifest render.manifest.json --pages p1.png [p2.png ...] --outdir work/boxes
    # 2. a VLM reads the sheets with skills/docgen-eval/references/box_reader_prompt.md and writes read.json
    # 3. map box numbers back to field IDs
    python skills/docgen-eval/scripts/boxes.py collect --key work/boxes/key.json --read read.json --output boxes.json

The manifest is what the generator emits with its KIE annotation:
{"fields": [{"id", "value", "page", "bbox": [l, t, r, b] normalized to the page}]}.
Box numbers are shuffled so the reader cannot infer field identity from order.
"""
import argparse
import json
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

PER_SHEET = 20


def font():
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/Library/Fonts/Arial Bold.ttf"):
        if Path(p).exists():
            return ImageFont.truetype(p, 22)
    return ImageFont.load_default()


def make(manifest, pages, outdir, seed=0):
    man = json.loads(Path(manifest).read_text(encoding="utf-8"))
    ims = [Image.open(p).convert("RGB") for p in pages]
    items = [f for f in man["fields"] if (f.get("value") or "").strip()]
    random.Random(seed).shuffle(items)
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    key, sheets, fnt = {}, [], font()
    for s in range(0, len(items), PER_SHEET):
        crops = []
        for n, f in enumerate(items[s:s + PER_SHEET], s + 1):
            im = ims[f["page"] - 1]
            W, H = im.size
            b = f["bbox"]
            c = im.crop((max(0, int(b[0] * W) - 4), max(0, int(b[1] * H) - 4), min(W, int(b[2] * W) + 4), min(H, int(b[3] * H) + 4)))
            if c.width > 1100:
                c = c.resize((1100, max(1, int(c.height * 1100 / c.width))))
            crops.append((n, c))
            key[str(n)] = f["id"]
        h = sum(max(44, c.height) + 14 for _, c in crops) + 10
        sheet = Image.new("RGB", (1220, h), (235, 235, 235))
        d = ImageDraw.Draw(sheet)
        y = 8
        for n, c in crops:
            d.rectangle([4, y, 80, y + 40], fill=(40, 40, 120))
            d.text((10, y + 8), f"#{n}", fill="white", font=fnt)
            sheet.paste(c, (100, y))
            d.rectangle([99, y - 1, 100 + c.width, y + c.height], outline=(220, 0, 0))
            y += max(44, c.height) + 14
        name = f"sheet_{s // PER_SHEET + 1}.png"
        sheet.save(outdir / name)
        sheets.append(name)
    (outdir / "key.json").write_text(json.dumps({"sheets": sheets, "boxes": key}, ensure_ascii=False, indent=1), encoding="utf-8")
    return sheets


def collect(key, read):
    k = json.loads(Path(key).read_text(encoding="utf-8"))["boxes"]
    d = json.loads(Path(read).read_text(encoding="utf-8"))
    d = d[0] if isinstance(d, list) else d
    return {"boxes": [{"id": k[str(b["n"])], "text": b.get("text", ""), "cut": b.get("cut", False)}
                      for b in d["boxes"] if str(b["n"]) in k]}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    m = sub.add_parser("make")
    m.add_argument("--manifest", required=True)
    m.add_argument("--pages", nargs="+", required=True)
    m.add_argument("--outdir", required=True)
    m.add_argument("--seed", type=int, default=0)
    c = sub.add_parser("collect")
    c.add_argument("--key", required=True)
    c.add_argument("--read", required=True)
    c.add_argument("--output", required=True)
    a = ap.parse_args()
    if a.cmd == "make":
        print("\n".join(make(a.manifest, a.pages, a.outdir, a.seed)))
    else:
        Path(a.output).write_text(json.dumps(collect(a.key, a.read), ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
