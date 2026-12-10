"""M3 Global A/B calculator: Python port of skills/docgen-m3-global/scripts/m3_global_ab.cjs.

Same inputs, outputs and values as the research engine (metric M3_global_ab_v4_candidate);
tests/test_m3_calc.py replays the 84 frozen research results.

A page document: {"width", "height", "scope", "complete_scope", "regions": [{"role", "evidence",
"bbox": [x0, y0, x1, y1] in pixels}]}. Both documents of one comparison must have the same scope.

A  mean IoU of page-normalized bboxes over roles present in both; worst IoU; mean 4-edge error.
B  for every unordered pair of matched roles, the center-to-center vector d:
   score = 1 - min(1, L_inf(d_ref - d_cand)); B = mean, worst = min. Order diagnostics use the
   sign of each axis component with a +/- 0.02 tie margin.
A region with no role, no evidence or a repeated role is unknown. Any missing, extra or unknown
role, or a scope not completely read, makes the main A/B null ("partial"); the scores over the
matched roles stay as conditional_score. An invalid bbox or page raises ValueError.
"""
from __future__ import annotations

import math

METRIC_ID = "M3_global_ab_v4_candidate"
MARGIN = 0.02


def _mean(a):
    if not a:
        return None
    s = 0
    for x in a:
        s += x
    return s / len(a)


def _norm(d: dict):
    if not (_pos(d.get("width")) and _pos(d.get("height")) and isinstance(d.get("regions"), list) and d.get("scope")):
        raise ValueError("bad page")
    w, h = d["width"], d["height"]
    m, unknown = {}, []
    for r in d["regions"]:
        b = r.get("bbox")
        if (not isinstance(b, list) or len(b) != 4 or any(not _finite(x) for x in b) or b[0] < 0 or b[1] < 0
                or b[2] > w or b[3] > h or b[0] >= b[2] or b[1] >= b[3]):
            raise ValueError("bad bbox")
        role = r.get("role")
        if not role or not r.get("evidence") or role in m:
            unknown.append(role)
            continue
        m[role] = [b[0] / w, b[1] / h, b[2] / w, b[3] / h]
    return m, unknown


def _pos(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and x > 0


def _finite(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def _area(b):
    return (b[2] - b[0]) * (b[3] - b[1])


def _iou(a, b):
    i = max(0, min(a[2], b[2]) - max(a[0], b[0])) * max(0, min(a[3], b[3]) - max(a[1], b[1]))
    return i / (_area(a) + _area(b) - i)


def _union_iou(a: list, b: list):
    every = a + b
    if not every:
        return None
    xs = sorted({v for r in every for v in (r[0], r[2])})
    ys = sorted({v for r in every for v in (r[1], r[3])})
    u = i = 0
    for x in range(len(xs) - 1):
        for y in range(len(ys) - 1):
            cx, cy = (xs[x] + xs[x + 1]) / 2, (ys[y] + ys[y + 1]) / 2

            def contains(r):
                return r[0] <= cx <= r[2] and r[1] <= cy <= r[3]
            aa, bb = any(contains(r) for r in a), any(contains(r) for r in b)
            s = (xs[x + 1] - xs[x]) * (ys[y + 1] - ys[y])
            if aa or bb:
                u += s
            if aa and bb:
                i += s
    return i / u if u else None


def _center(p):
    return [(p[0] + p[2]) / 2, (p[1] + p[3]) / 2]


def _sign(v, margin):
    return 1 if v > margin else (-1 if v < -margin else 0)


def compare(a: dict, b: dict, margin: float = MARGIN) -> dict:
    if a.get("scope") != b.get("scope"):
        raise ValueError("scope mismatch")
    x, xu = _norm(a)
    y, yu = _norm(b)
    keys = sorted(k for k in x if k in y)
    missing = [k for k in x if k not in y]
    extra = [k for k in y if k not in x]
    complete = (a.get("complete_scope") is True and b.get("complete_scope") is True and not xu and not yu
                and not missing and not extra)
    nodes = []
    for role in keys:
        p, q = x[role], y[role]
        nodes.append({"role": role, "iou": _iou(p, q), "edge_mae": _mean([abs(z - q[i]) for i, z in enumerate(p)]),
                      "reference": p, "candidate": q})
    edges, relations = [], []
    for i in range(len(keys)):
        for j in range(i + 1, len(keys)):
            u, v = keys[i], keys[j]
            p, q, r, s = x[u], x[v], y[u], y[v]
            cp, cq, cr, cs = _center(p), _center(q), _center(r), _center(s)
            d = [cq[k] - cp[k] for k in range(2)]
            e = [cs[k] - cr[k] for k in range(2)]
            delta = max(abs(d[k] - e[k]) for k in range(2))
            edge_delta = max(abs((q[k] - p[k]) - (s[k] - r[k])) for k in range(4))
            edges.append({"roles": [u, v], "reference_vector": d, "candidate_vector": e, "center_delta": delta,
                          "edge_alignment_delta": edge_delta, "score": 1 - min(1, delta)})
            for k in range(2):
                before, after = _sign(d[k], margin), _sign(e[k], margin)
                if before or after:
                    status = ("same" if before == after else "reversed") if before and after else "margin_transition"
                    relations.append({"roles": [u, v], "axis": "y" if k else "x", "before": before, "after": after,
                                      "status": status})
    A = _mean([n["iou"] for n in nodes])
    B = _mean([n["score"] for n in edges])
    strict = [r for r in relations if r["before"] and r["after"]]
    return {
        "metric": METRIC_ID,
        "status": ("compared_scope" if nodes else "not_applicable") if complete else "partial",
        "scope": a["scope"],
        "coverage": {"matched": len(keys), "reference": len(a["regions"]), "candidate": len(b["regions"]),
                     "missing": missing, "extra": extra, "unknown_reference": xu, "unknown_candidate": yu},
        "A": {"score": A if complete else None, "conditional_score": A,
              "worst": min(n["iou"] for n in nodes) if nodes else None,
              "mean_edge_mae": _mean([n["edge_mae"] for n in nodes]), "nodes": nodes},
        "B": {"score": B if complete else None, "conditional_score": B,
              "worst": min(n["score"] for n in edges) if edges else None,
              "edge_alignment_similarity": _mean([1 - min(1, n["edge_alignment_delta"]) for n in edges]),
              "order_agreement": _mean([1 if r["status"] == "same" else 0 for r in strict]),
              "order_comparable": len(strict),
              "order_reversals": sum(1 for r in relations if r["status"] == "reversed"),
              "margin_transitions": sum(1 for r in relations if r["status"] == "margin_transition"),
              "margin": margin, "edges": edges, "relations": relations},
        "untyped_occupancy_iou": _union_iou(list(x.values()), list(y.values())),
        "page_aspect_ratio": {"reference": a["width"] / a["height"], "candidate": b["width"] / b["height"]},
    }
