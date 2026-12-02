"""Recompute document-level intervals and paired learning differences without reloading source images."""

import json
from pathlib import Path
import numpy as np

root = Path(__file__).parent


def read(name):
    return json.loads((root / (name + ".json")).read_text())


def wilson(k, n):
    z = 1.96
    p = k / n
    center = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return [float(center - half), float(center + half)]


r = read("learning")
groups = {}
for arm in ("random", "quality", "quality_diverse"):
    groups[arm] = np.mean([v["doc"] for v in r["runs"] if v["arm"] == arm], axis=0)
diff = {}
for a, b in [("quality", "random"), ("quality_diverse", "quality")]:
    v = groups[a][:, 0] - groups[b][:, 0]
    n = groups[a][:, 1]
    ix = np.random.default_rng(2026).integers(0, len(n), (10000, len(n)))
    delta = v[ix].sum(1) / n[ix].sum(1)
    diff[a + " minus " + b] = {
        "estimate": v.sum() / n.sum(),
        "interval": np.quantile(delta, [0.025, 0.975]).tolist(),
    }
external = [v for v in read("external") if v["eligible"]]
domestic = [v for v in read("domestic") if v["src"][1] is not None]
fields = [v for v in read("fields") if v["eligible"]]
events = {
    "OCR swap": (
        sum(
            v["conditions"][0]["ocr"][2] > v["conditions"][2]["ocr"][2]
            for v in external
        ),
        len(external),
    ),
    "field removal": (sum(v["before"] > v["after"] for v in fields), len(fields)),
    "margin stable": (sum(v["margin"][1] == 1 for v in domestic), len(domestic)),
    "interior change": (
        sum(
            v.get("erase", [None, None])[1] is not None and v["erase"][1] < 0.999999
            for v in domestic
        ),
        len(domestic),
    ),
}
print(
    json.dumps(
        {
            "paired_bootstrap": diff,
            "wilson": {k: [a, b, wilson(a, b)] for k, (a, b) in events.items()},
        },
        indent=1,
    )
)
