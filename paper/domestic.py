"""Run with PYTHONPATH=expA/tools and document_gen checkout as argv[1]."""

import hashlib, json, sys, tempfile, subprocess
from pathlib import Path
from PIL import Image, ImageDraw
import grid2d
from structure import segments
from layout_v5 import structure_summary, table_blocks

root = Path(sys.argv[1]) / "docgen/forms"
banks = []
for p in root.glob("hf*/fields.json"):
    title = json.loads(p.read_text())["name"]
    if p.parent.name in ("hf025", "hf178", "hf199") or any(
        x in title for x in ("외화송금", "대여금고", "입금예정상품등록")
    ):
        continue
    banks.append((p.parent.name, title, p.parent / "look/original.pdf"))
banks.sort(key=lambda r: hashlib.sha256(r[0].encode()).digest())
gov = [
    (p.stem, p.stem, p)
    for p in sorted((root / "official_sources").glob("gov_*.pdf"))
    if not any(
        x in p.stem for x in ("building", "withholding", "national_tax", "local_tax")
    )
]
selected = banks[30:45] if "--next-bank" in sys.argv else banks[:30] + gov
if "--list" in sys.argv:
    print(
        "\n".join("/" + str(p.relative_to(root.parent.parent)) for _, _, p in selected)
    )
    sys.exit()
results = []
for name, title, src in selected:
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        subprocess.run(
            [
                "pdftoppm",
                "-f",
                "1",
                "-l",
                "1",
                "-scale-to-x",
                "794",
                "-scale-to-y",
                "-1",
                "-singlefile",
                "-png",
                src,
                d / "src",
            ],
            check=True,
            stdout=subprocess.DEVNULL,
        )
        a = d / "src.png"
        im = Image.open(a).convert("RGB")
        canvas = Image.new("RGB", (im.width, im.height + 24), "white")
        canvas.paste(im)
        ImageDraw.Draw(canvas).line(
            (0, im.height + 12, im.width - 1, im.height + 12), fill="black"
        )
        canvas.save(d / "margin.png")
        hs, vs, _, _ = segments(str(a))
        interior = [
            (y1 - y0, y0, y1, x)
            for y0, y1, x in vs
            if 0.15 * im.width < x < 0.85 * im.width
        ]
        targets = ["src", "margin"]
        if interior:
            _, y0, y1, x = max(interior)
            z = im.copy()
            ImageDraw.Draw(z).rectangle(
                (int(x) - 3, int(y0), int(x) + 3, int(y1)), fill="white"
            )
            z.save(d / "erase.png")
            targets += ["erase"]
        row = {"id": name, "title": title}
        for target in targets:
            candidate = d / (target + ".png")
            if "--local-summary" in sys.argv:
                details = table_blocks([a], [candidate], table_rules=True)
                row[target] = {"G": details["G"], **structure_summary(details)}
            else:
                row[target] = [
                    grid2d.score([a], [candidate], table_rules=mode)[0]
                    for mode in (False, True)
                ]
        results.append(row)
print(json.dumps(results, ensure_ascii=False, indent=1))
