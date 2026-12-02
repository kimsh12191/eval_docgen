"""Exploratory raster-only OCR-to-HTML baselines. Gold coordinates used in evaluation only."""

import csv, hashlib, html, io, json, subprocess, sys
from collections import defaultdict
from pathlib import Path
from PIL import Image
from playwright.sync_api import sync_playwright
from external import ocr
from fidelity_current import score

root = Path(sys.argv[1])
here = Path(__file__).parent
eligible = [
    a["id"] for a in json.loads((here / "external.json").read_text()) if a["eligible"]
]
ids = sorted(eligible, key=lambda s: hashlib.sha256(s.encode()).digest())[:10]


def generate(src, w, h, mode, moved):
    result = subprocess.check_output(
        ["tesseract", str(src), "stdout", "-l", "eng", "--psm", str(mode), "tsv"],
        stderr=subprocess.DEVNULL,
    )
    blocks = []
    for line in csv.DictReader(
        io.StringIO(result.decode()), delimiter="\t", quoting=csv.QUOTE_NONE
    ):
        if not line.get("text", "").strip():
            continue
        x, y, b, d = [int(line[k]) for k in ("left", "top", "width", "height")]
        if moved:
            y = (y + h // 2) % h
        blocks.append(
            f'<span data-width="{b}" style="left:{x}px;top:{y}px;font-size:{d}px">{html.escape(line["text"])}</span>'
        )
    return (
        f"<style>*{{margin:0}}body{{width:{w}px;height:{h}px;overflow:hidden}}span{{font-family:Arial,sans-serif;position:absolute;line-height:1;white-space:pre;transform-origin:left top}}</style>"
        + "".join(blocks)
    )


def doc(q, a):
    return {
        "complete": True,
        "fields": [
            dict(
                label=k,
                section="",
                headers=[],
                value=v,
                state="filled" if v else "unreadable",
            )
            for k, v in zip(q, a)
            if k
        ],
    }


out = []
with sync_playwright() as pw:
    browser = pw.chromium.launch(
        executable_path="/usr/bin/chromium",
        args=["--no-sandbox", "--disable-background-networking"],
    )
    for id_ in ids:
        src = root / "images" / (id_ + ".png")
        w, h = Image.open(src).size
        es = json.loads((root / "annotations" / (id_ + ".json")).read_text())["form"]
        by = {e["id"]: e for e in es}
        graph = defaultdict(set)
        for e in es:
            for i, j in e["linking"]:
                if i not in by or j not in by:
                    continue
                for q, a in [(i, j), (j, i)]:
                    if by[q]["label"] == "question" and by[a]["label"] == "answer":
                        graph[a].add(q)
        pairs = [
            (by[next(iter(graph[e["id"]]))], e)
            for e in es
            if len(graph[e["id"]]) == 1
            and e["text"].strip()
            and all(e["box"][i + 2] > e["box"][i] for i in (0, 1))
        ]
        ref = doc([q["text"] for q, a in pairs], [a["text"] for q, a in pairs])
        pg = browser.new_page(viewport={"width": w, "height": h})
        for mode in [3, 6]:
            for moved in [False, True]:
                pg.set_content(generate(src, w, h, mode, moved))
                pg.evaluate("document.fonts.ready")
                pg.evaluate(
                    """document.querySelectorAll('span').forEach(s=>{const w=s.offsetWidth;if(w)s.style.transform='scaleX('+s.dataset.width/w+')'})"""
                )
                im = Image.open(io.BytesIO(pg.screenshot())).convert("RGB")
                patches = []
                for q, a in pairs:
                    for ent in (q, a):
                        x, y, r, b = ent["box"]
                        top = (y + h // 2) % h if moved else y
                        patches.append(im.crop((x, top, r, top + max(1, b - y))))
                val = ocr(patches)
                z = score(ref, doc(val[::2], val[1::2]))
                out.append(
                    dict(
                        id=id_,
                        psm=mode,
                        moved=moved,
                        fp=z["confirmed_field_fraction"],
                        joint=z["relation_counts"].get("correct", 0)
                        / len(ref["fields"]),
                    )
                )
        pg.close()
    browser.close()
print(json.dumps(out, indent=1))
