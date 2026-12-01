"""Box-read montages for M7/M3: crop each manifest field bbox from the rendered page, number them, 20 per sheet."""
import json, random
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
B = Path("experiments/u2"); rng = random.Random(99)
FONT = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 22) if Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf").exists() else ImageFont.load_default()
SETS = ["I", "copy", "swap", "format", "hide", "mislabel", "clip", "restyle", "stress_I", "stress_clip"]
out = B / "blind/box"; out.mkdir(parents=True, exist_ok=True)
key = {}
for f in ("pay", "ovs", "emp"):
    for v in SETS:
        m = json.load(open(B / f"forms/{f}/{v}.manifest.json"))
        im = Image.open(B / f"forms/{f}/{v}_p1.png"); W, H = im.size
        items = [x for x in m["fields"] if x["value"]]
        rng.shuffle(items)
        sid = f"b{rng.randrange(16**6):06x}"
        key[sid] = {"form": f, "variant": v, "sheets": [], "boxes": {}}
        for s in range(0, len(items), 20):
            crops = []
            for k, x in enumerate(items[s:s+20], s + 1):
                b = x["bbox"]; box = (max(0, int(b[0]*W)-4), max(0, int(b[1]*H)-4), min(W, int(b[2]*W)+4), min(H, int(b[3]*H)+4))
                c = im.crop(box)
                if c.width > 1100: c = c.resize((1100, max(1, int(c.height*1100/c.width))))
                crops.append((k, c)); key[sid]["boxes"][str(k)] = x["id"]
            h = sum(max(44, c.height) + 14 for _, c in crops) + 10
            S = Image.new("RGB", (1220, h), (235, 235, 235)); d = ImageDraw.Draw(S); y = 8
            for k, c in crops:
                d.rectangle([4, y, 80, y + 40], fill=(40, 40, 120)); d.text((10, y + 8), f"#{k}", fill="white", font=FONT)
                S.paste(c, (100, y)); d.rectangle([99, y - 1, 100 + c.width, y + c.height], outline=(220, 0, 0))
                y += max(44, c.height) + 14
            name = f"{sid}_{s//20+1}.png"; S.save(out / name); key[sid]["sheets"].append(name)
json.dump(key, open(B / "reads/box_key.json", "w"), indent=1)
print(len(key), sum(len(x["sheets"]) for x in key.values()))
