"""Run fixed text and layout changes on the FUNSD test set."""

import argparse
import csv
import io
import json
import os
import re
import subprocess
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from itertools import combinations
from pathlib import Path

from PIL import Image, ImageDraw
from fidelity_current import score
from external import ocr as cropped_ocr
from layout_v5 import layout_distance


def key(text):
    return re.sub(r"[^a-z0-9]+", "", text.casefold())


def overlap(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def words(image):
    data = io.BytesIO()
    image.save(data, format="PNG")
    result = subprocess.check_output(
        ["tesseract", "stdin", "stdout", "-l", "eng", "--psm", "11", "tsv"],
        input=data.getvalue(),
        stderr=subprocess.DEVNULL,
        env={**os.environ, "OMP_THREAD_LIMIT": "1"},
    ).decode()
    groups = defaultdict(list)
    for row in csv.DictReader(
        io.StringIO(result), delimiter="\t", quoting=csv.QUOTE_NONE
    ):
        if row["level"] != "5" or not row["text"].strip():
            continue
        group = tuple(row[k] for k in ("block_num", "par_num", "line_num"))
        x, y, w, h = (int(row[k]) for k in ("left", "top", "width", "height"))
        groups[group].append((row["text"], x, y, x + w, y + h))
    return list(groups.values())


def read(image, labels):
    lines = words(image)
    findings = []
    for label in labels:
        n = len(label.split())
        hit = []
        for words_in_line in lines:
            for start in range(len(words_in_line)):
                for count in range(max(1, n - 1), n + 2):
                    part = words_in_line[start : start + count]
                    if len(part) == count and key(" ".join(w[0] for w in part)) == key(
                        label
                    ):
                        hit.append((words_in_line, start, count))
        if len(hit) != 1:
            continue
        line, start, count = hit[0]
        _, x, y, right, bottom = line[start + count - 1]
        # Link the nearest aligned run to the right using detected OCR boxes only.
        candidates = []
        for other in lines:
            aligned = [w for w in other if w[1] >= right and w[2] < bottom and w[4] > y]
            if aligned:
                rank = min(w[1] - right for w in aligned)
                candidates.append((rank, aligned))
        closest = min(candidates, key=lambda row: row[0])[1] if candidates else []
        value = " ".join(w[0] for w in closest)
        findings.append(
            {
                "label": label,
                "section": "",
                "headers": [],
                "state": "filled" if value else "unreadable",
                "value": value,
            }
        )
    return {"complete": False, "fields": findings}


def document(pairs):
    return {
        "complete": True,
        "fields": [
            {
                "label": label,
                "section": "",
                "headers": [],
                "state": "filled" if value else "empty",
                "value": value,
            }
            for label, value in pairs
        ],
    }


def layout_test(image, entities, image_dir=None):
    valid = [
        e
        for e in entities
        if e["label"] in ("answer", "question")
        and e["box"][2] > e["box"][0]
        and e["box"][3] > e["box"][1]
    ]
    w, h = image.size
    pad = round(w * 0.2)
    src, shift = (Image.new("RGB", (w + pad, h), "white") for _ in range(2))
    src.paste(image, (0, 0))
    shift.paste(image, (pad, 0))
    assert (
        src.crop((0, 0, w, h)).tobytes() == shift.crop((pad, 0, w + pad, h)).tobytes()
    )

    def anchor(e, dy=0, dx=0):
        a, b, c, d = e["box"]
        return (0, ((a + c) / 2 + dx) / (w + pad), ((b + d) / 2 + dy) / h)

    original = {e["id"]: anchor(e) for e in valid}
    translated = {e["id"]: anchor(e, dx=pad) for e in valid}
    shifts = layout_distance(original, translated, remove_translation=True)
    # Require a line free of all annotated text with at least two fields per half.
    cuts = [
        k
        for k in range(round(0.25 * h), round(0.75 * h))
        if all(not (e["box"][1] < k < e["box"][3]) for e in entities)
        and sum(e["box"][3] <= k for e in valid) >= 2
        and sum(e["box"][1] >= k for e in valid) >= 2
    ]
    if not cuts:
        return {"translation": shifts, "blocks": None}
    cut = min(cuts, key=lambda k: abs(k - h / 2))
    moved = Image.new("RGB", image.size, "white")
    moved.paste(image.crop((0, cut, w, h)), (0, 0))
    moved.paste(image.crop((0, 0, w, cut)), (0, h - cut))
    if image_dir:
        image.save(image_dir / "layout-base.png")
        moved.save(image_dir / "layout-blocks.png")
    new = {}
    for e in valid:
        a, b, c, d = e["box"]
        dy = h - cut if b < cut else -cut
        assert (
            image.crop((a, b, c, d)).tobytes()
            == moved.crop((a, b + dy, c, d + dy)).tobytes()
        )
        new[e["id"]] = anchor(e, dy=dy)
    return {
        "translation": shifts,
        "blocks": layout_distance(original, new, remove_translation=True),
    }


def run(path, output_root=None):
    entities = json.loads(path.read_text())["form"]
    counts = Counter(key(e["text"]) for e in entities if e["label"] == "question")
    by = {e["id"]: e for e in entities}
    graph = defaultdict(set)
    for e in entities:
        for a, b in e["linking"]:
            for q, ans in ((a, b), (b, a)):
                if by[q]["label"] == "question" and by[ans]["label"] == "answer":
                    graph[q].add(ans)
    pairs = []
    for q, ans in graph.items():
        if len(ans) != 1:
            continue
        answer = by[next(iter(ans))]
        if (
            counts[key(by[q]["text"])] != 1
            or not key(by[q]["text"])
            or not key(answer["text"])
        ):
            continue
        if any(
            overlap(part["box"], other["box"])
            for part in (by[q], answer)
            for other in entities
            if other["id"] != part["id"]
        ):
            continue
        pairs.append((by[q], answer))
    image = Image.open(path.parent.parent / "images" / f"{path.stem}.png").convert(
        "RGB"
    )
    image_dir = output_root / path.stem if output_root else None
    if image_dir:
        image_dir.mkdir(parents=True, exist_ok=True)
    out = {
        "id": path.stem,
        "layout": layout_test(image, entities, image_dir),
        "eligible": len(pairs),
    }
    if not pairs:
        return out
    src_pairs = [(q["text"], a["text"]) for q, a in pairs]
    labels = [label for label, _ in src_pairs]
    reference = document(src_pairs)
    i, j = next(
        (
            (i, j)
            for i, j in combinations(range(len(pairs)), 2)
            if key(src_pairs[i][1]) != key(src_pairs[j][1])
        ),
        (None, None),
    )
    cases = {"base": (image, src_pairs)}
    q, a = pairs[0]
    for variant in ("blank", "drop"):
        changed = image.copy()
        draw = ImageDraw.Draw(changed)
        for entity in [a] if variant == "blank" else [q, a]:
            x, y, r, b = entity["box"]
            draw.rectangle((x, y, r - 1, b - 1), fill="white")
        truth = (
            src_pairs[1:] if variant == "drop" else [(labels[0], ""), *src_pairs[1:]]
        )
        cases[variant] = (changed, truth)
    if i is not None:
        changed = image.copy()
        for to, source in ((i, j), (j, i)):
            x, y, r, b = pairs[to][1]["box"]
            changed.paste(
                image.crop(pairs[source][1]["box"]).resize((r - x, b - y)), (x, y)
            )
        truth = list(src_pairs)
        truth[i] = (labels[i], src_pairs[j][1])
        truth[j] = (labels[j], src_pairs[i][1])
        cases["swap"] = (changed, truth)
    if image_dir:
        for variant, (pixels, _) in cases.items():
            pixels.save(image_dir / (variant + ".png"))
    rows = {}
    for variant, (pixels, pairs_truth) in cases.items():
        actual = read(pixels, labels)
        crops = [pixels.crop(e["box"]) for pair in pairs for e in pair]
        observed = cropped_ocr(crops)
        located = {
            label: value
            for label, qtext, value in zip(labels, observed[::2], observed[1::2])
            if key(label) == key(qtext)
        }
        metrics = score(reference, actual)
        gold = score(reference, document(pairs_truth))
        rows[variant] = {
            "located_read_values": located,
            "expected_values": dict(pairs_truth),
            "found": [f["label"] for f in actual["fields"]],
            "read_values": {
                f["label"]: f["value"] for f in actual["fields"] if f["value"]
            },
            "fp": metrics["confirmed_field_fraction"],
            "relation_counts": metrics["relation_counts"],
            "oracle_fp": gold["confirmed_field_fraction"],
            "oracle_relation_counts": gold["relation_counts"],
        }
    out.update(
        target=labels[0],
        swaps=[labels[i], labels[j]] if i is not None else [],
        cases=rows,
    )
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("test_dir", type=Path)
    parser.add_argument("--only", nargs="+")
    parser.add_argument("--images", type=Path)
    args = parser.parse_args()
    with ThreadPoolExecutor(max_workers=4) as pool:
        rows = list(
            pool.map(lambda p: run(p, args.images),
                     [p for p in sorted((args.test_dir / "annotations").glob("*.json"))
                      if not args.only or p.stem in args.only])
        )
    print(json.dumps(rows, indent=2))
