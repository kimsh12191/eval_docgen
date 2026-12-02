"""Exploratory annotation-level KIE: train a question selector from entity geometry."""

import json, sys
from pathlib import Path
from collections import defaultdict
import numpy as np
from numpy.random import default_rng
from sklearn.linear_model import LogisticRegression
from fidelity_current import score
from layout_v5 import anchors, layout_distance
from score_template import ident


def read(split):
    out = []
    for path in sorted(split.glob("annotations/*.json")):
        data = json.loads(path.read_text())["form"]
        qs = [x for x in data if x["label"] == "question" and x["text"].strip()]
        qid = {q["id"]: i for i, q in enumerate(qs)}
        links = defaultdict(set)
        for x in data:
            for i, j in x["linking"]:
                if i in qid:
                    links[j].add(qid[i])
                if j in qid:
                    links[i].add(qid[j])
        ans = [
            x
            for x in data
            if x["label"] == "answer" and x["text"].strip() and len(links[x["id"]]) == 1
        ]
        if len(qs) < 2 or not ans:
            continue
        xy = lambda r: np.array(
            [(r["box"][0] + r["box"][2]) / 2, (r["box"][1] + r["box"][3]) / 2]
        )
        scale = np.maximum(
            [max(r["box"][2] for r in data), max(r["box"][3] for r in data)], 1
        )
        out.append(
            (
                path.stem,
                qs,
                ans,
                np.array([xy(q) / scale for q in qs]),
                np.array([xy(a) / scale for a in ans]),
                np.array([next(iter(links[a["id"]])) for a in ans]),
            )
        )
    return out


def features(q, a, move):
    if move:
        # Swap upper/lower page halves in annotation space.
        q = q.copy()
        a = a.copy()
        q[:, 1] = (q[:, 1] + 0.5) % 1
        a[:, 1] = (a[:, 1] + 0.5) % 1
    dx, dy = np.moveaxis(a[:, None, :] - q[None, :, :], 2, 0)
    return np.stack(
        [
            dx,
            dy,
            abs(dx),
            abs(dy),
            dx * dx,
            dy * dy,
            np.hypot(dx, dy),
            dx < 0,
            dy < 0,
            abs(dx) < 0.04,
            abs(dy) < 0.025,
        ],
        axis=-1,
    )


def rec(qs, ans, y):
    return {
        "complete": True,
        "fields": [
            dict(
                label=qs[j]["text"],
                section="",
                headers=[],
                state="filled",
                value=a["text"],
            )
            for a, j in zip(ans, y)
        ],
    }


def distance(ans, a):
    def snap(shift):
        return {
            "fields": [
                dict(
                    id=str(v["id"]),
                    slot=True,
                    page=0,
                    box=[x, (y + shift) % 1, x, (y + shift) % 1],
                )
                for v, (x, y) in zip(ans, a.tolist())
            ],
            "pages": [{"box": [0, 0, 1, 1.414]}],
        }

    l, r = snap(0), snap(0.5)
    return layout_distance(anchors(l, ident(l)), anchors(r, ident(r)))["score"]


def arrays(X, y):
    return X.reshape(-1, X.shape[-1]), (
        np.arange(X.shape[1])[None, :] == y[:, None]
    ).astype(int).ravel()


def fit(cases):
    X, y = zip(*(arrays(*c) for c in cases))
    return LogisticRegression(class_weight="balanced", max_iter=300).fit(
        np.concatenate(X), np.concatenate(y)
    )


root = Path(sys.argv[1])
train = read(root / "training_data")
test = read(root / "testing_data")
base = []
pools = []
for _, qs, ans, q, a, y in train:
    raw = features(q, a, False)
    base.append((raw, y))
    pair = next(
        (
            (i, j)
            for i in range(len(y))
            for j in range(i + 1, len(y))
            if y[i] != y[j]
            and qs[y[i]]["text"] != qs[y[j]]["text"]
            and ans[i]["text"] != ans[j]["text"]
        ),
        None,
    )
    if pair is None or len(y) < 4:
        continue
    z = y.copy()
    i, j = pair
    z[i], z[j] = y[j], y[i]
    reference = rec(qs, ans, y)
    pool = []
    for moved in [False, True]:
        for bad, target in [(False, y), (True, z)]:
            result = score(reference, rec(qs, ans, target))
            gate = result["relation_counts"].get("correct", 0) == len(y)
            pool.append(
                (
                    features(q, a, moved),
                    target,
                    gate,
                    distance(ans, a) if moved else 0,
                    bad,
                )
            )
    pools.append(pool)
tests = [(features(q, a, False), y) for _, qs, ans, q, a, y in test]


def evaluate(model):
    ok = 0
    total = 0
    docs = []
    for x, y in tests:
        pred = (
            model.decision_function(x.reshape(-1, x.shape[-1]))
            .reshape(x.shape[:2])
            .argmax(1)
        )
        k = int(sum(pred == y))
        ok += k
        total += len(y)
        docs.append([k, len(y)])
    return {"correct": ok, "total": total, "doc": docs}


res = {
    "base_docs": len(base),
    "aug_docs": len(pools),
    "test_docs": len(tests),
    "base": evaluate(fit(base)),
    "runs": [],
}
for seed in range(5):
    for arm in ["random", "quality", "quality_diverse"]:
        rng = default_rng(seed)
        selected = []
        for pool in pools:
            options = pool if arm == "random" else [v for v in pool if v[2]]
            if arm == "quality_diverse":
                options = [v for v in options if v[3] == max(c[3] for c in options)]
            selected.append(options[rng.integers(len(options))])
        r = evaluate(fit(base + [v[:2] for v in selected]))
        r.update(arm=arm, seed=seed, bad=sum(v[4] for v in selected))
        res["runs"].append(r)
print(json.dumps(res, indent=1))
