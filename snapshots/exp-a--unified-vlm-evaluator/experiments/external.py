"""FUNSD 2x2 with real image patches, oracle boxes, independent OCR and fixed metrics."""

import json, sys, tempfile, subprocess
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from PIL import Image
from fidelity_current import score
from layout_v5 import anchors, layout_distance
from score_template import same_fill, ident

root = None


def ocr(images):
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)
        files = []
        for i, im in enumerate(images):
            im = im.convert("L").resize((max(1, im.width * 2), max(1, im.height * 2)))
            bg = Image.new("L", (im.width + 20, im.height + 20), "white")
            bg.paste(im, (10, 10))
            p = d / f"{i}.png"
            bg.save(p)
            files.append(str(p))
        lst = d / "files.txt"
        lst.write_text("\n".join(files))
        raw = subprocess.check_output(
            ["tesseract", str(lst), "stdout", "-l", "eng", "--psm", "6"],
            stderr=subprocess.DEVNULL,
        ).decode()
        values = [" ".join(v.split()) for v in raw.split("\f")]
        assert len(values) >= len(images)
        return values[: len(images)]


def run(path):
    entities = json.loads(path.read_text())["form"]
    lookup = {x["id"]: x for x in entities}
    links = defaultdict(set)
    for x in entities:
        for i, j in x["linking"]:
            if i in lookup and j in lookup:
                for a, q in [(i, j), (j, i)]:
                    if (
                        lookup[a]["label"] == "answer"
                        and lookup[q]["label"] == "question"
                    ):
                        links[a].add(q)
    answers = [
        x
        for x in entities
        if x["text"].strip()
        and len(links[x["id"]]) == 1
        and x["box"][2] > x["box"][0]
        and x["box"][3] > x["box"][1]
    ]
    pair = next(
        (
            (i, j)
            for i, x in enumerate(answers)
            for j, y in enumerate(answers[i + 1 :], i + 1)
            if x["text"].strip() != y["text"].strip()
            and not (
                x["box"][0] < y["box"][2]
                and y["box"][0] < x["box"][2]
                and x["box"][1] < y["box"][3]
                and y["box"][1] < x["box"][3]
            )
        ),
        None,
    )
    if pair is None:
        return {"id": path.stem, "eligible": False}
    im = Image.open(root / "images" / (path.stem + ".png")).convert("RGB")
    boxes = [a["box"] for a in answers]
    true = [a["text"].strip() for a in answers]
    labels = [lookup[next(iter(links[a["id"]]))]["text"] for a in answers]

    def doc(values):
        return {
            "complete": True,
            "fields": [
                {
                    "section": "",
                    "label": l,
                    "headers": [],
                    "state": "filled" if v else "unreadable",
                    "value": v,
                }
                for l, v in zip(labels, values)
            ],
        }

    i, j = pair
    damaged = im.copy()
    for to, src in [(i, j), (j, i)]:
        x, y, r, b = boxes[to]
        patch = im.crop(boxes[src])
        damaged.paste(patch.resize((r - x, b - y)), (x, y))
    readings = ocr([page.crop(box) for page in (im, damaged) for box in boxes])
    n = len(boxes)
    src = doc(true)
    result = {"id": path.stem, "eligible": True, "n": n, "conditions": []}
    for flip, page, read in [(False, im, readings[:n]), (True, damaged, readings[n:])]:
        values = true.copy()
        if flip:
            values[i], values[j] = values[j], values[i]
        for shift in [False, True]:
            dx = im.width // 5 if shift else 0
            width = im.width + im.width // 5
            canvas = Image.new("RGB", (width, im.height), "white")
            canvas.paste(page, (dx, 0))
            assert all(
                canvas.crop((x + dx, y, r + dx, b)).tobytes()
                == page.crop((x, y, r, b)).tobytes()
                for x, y, r, b in boxes
            )

            def snap(off, vs):
                return {
                    "pages": [{"box": [0, 0, width, im.height]}],
                    "fields": [
                        {
                            "slot": True,
                            "page": 0,
                            "id": str(a["id"]),
                            "value": v,
                            "state": "filled",
                            "box": [x + off, y, r + off, b],
                        }
                        for a, v, (x, y, r, b) in zip(answers, vs, boxes)
                    ],
                }

            left, right = snap(0, true), snap(dx, values)
            ok, _ = same_fill(left, right)
            dist = layout_distance(
                anchors(left, ident(left)), anchors(right, ident(right))
            )["score"]
            row = {
                "swap": flip,
                "shift": shift,
                "layout": dist if ok else None,
                "unconditional_layout": dist,
                "bag_equal": Counter(values) == Counter(true),
            }
            for mode, vs in [("oracle", values), ("ocr", read)]:
                s = score(src, doc(vs))
                row[mode] = [
                    s["confirmed_field_fraction"]["score"],
                    s["relation_preservation_on_judged_matches"]["score"],
                    s["relation_counts"].get("correct", 0) / n,
                ]
            result["conditions"].append(row)
    return result


if __name__ == "__main__":
    root = Path(sys.argv[1])
    with ThreadPoolExecutor(max_workers=4) as pool:
        rows = list(pool.map(run, sorted((root / "annotations").glob("*.json"))))
    print(json.dumps(rows, indent=1))
