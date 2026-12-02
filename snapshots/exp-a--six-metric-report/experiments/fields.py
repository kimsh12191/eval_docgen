"""Exploratory field-removal control: OCR-visible question labels in known regions."""

import json, sys
from pathlib import Path
from collections import defaultdict, Counter
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw
from external import ocr
from fidelity_current import score

root = Path(sys.argv[1])


def overlap(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def run(path):
    es = json.loads(path.read_text())["form"]
    by = {e["id"]: e for e in es}
    graph = defaultdict(set)
    for e in es:
        for i, j in e["linking"]:
            if i not in by or j not in by:
                continue
            for q, a in ((i, j), (j, i)):
                if by[q]["label"] == "question" and by[a]["label"] == "answer":
                    graph[q].add(a)
    qs = [
        by[q]
        for q in sorted(graph)
        if by[q]["text"].strip()
        and by[q]["box"][2] > by[q]["box"][0]
        and by[q]["box"][3] > by[q]["box"][1]
    ]
    labels = Counter(q["text"].strip() for q in qs)
    for ix, q in enumerate(qs):
        cluster = {q["id"]} | graph[q["id"]]
        if labels[q["text"].strip()] != 1 or any(
            overlap(by[k]["box"], e["box"])
            for k in cluster
            for e in es
            if e["id"] not in cluster
        ):
            continue
        break
    else:
        return {"id": path.stem, "eligible": False}
    im = Image.open(root / "images" / (path.stem + ".png")).convert("RGB")
    raw = ocr([im.crop(q["box"]) for q in qs])
    changed = im.copy()
    for k in cluster:
        ImageDraw.Draw(changed).rectangle(tuple(by[k]["box"]), fill="white")
    after = raw.copy()
    after[ix] = ocr([changed.crop(qs[ix]["box"])])[0]

    def doc(ls):
        return {
            "complete": True,
            "fields": [
                dict(label=l, section="", headers=[], value="", state="empty")
                for l in ls
                if l.strip()
            ],
        }

    truth = [q["text"] for q in qs]
    ref = doc(truth)
    fp = lambda ls: score(ref, doc(ls))["confirmed_field_fraction"]["score"]
    return {
        "id": path.stem,
        "eligible": True,
        "n": len(qs),
        "before": fp(raw),
        "after": fp(after),
        "oracle_after": fp(truth[:ix] + truth[ix + 1 :]),
    }


with ThreadPoolExecutor(max_workers=4) as pool:
    print(
        json.dumps(
            list(pool.map(run, sorted((root / "annotations").glob("*.json")))), indent=1
        )
    )
