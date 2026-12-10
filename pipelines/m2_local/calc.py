"""M2 Local calculators: region-pair A (semantic layout) and B (aligned physical cells).

Python ports of the research engines, kept output-compatible with them:
  A  semantic()  <- skills/docgen-m2-local/scripts/m2_local_ab.cjs  `semantic`  (metric M2_local_ab_v1, A only)
  B  compare()   <- skills/docgen-m2-local/scripts/m2_b_aligned.cjs `compare`   (metric M2_B_aligned_detail_v1)
The historical overlap B of m2_local_ab.cjs is not ported. Parity with the saved
research outputs is checked in tests/test_calc.py. No model calls here.

A: label anchors of the same meaning in matching local frames.
  a, b = {"frame": [x0, y0, x1, y1], "anchor_kind": str, "nodes": [{"id", "p": [x, y]}]}
  score = min(mean node score, mean all-pair relative-vector score, mean grounded edge score)
  node score = 1 - Chebyshev distance of frame-normalized positions.
B: observed physical grids lifted onto an evidence-anchored common lattice.
  t = {"grid": [[cell id]], "x_edges": [...], "y_edges": [...]} or {"kind": "non_grid" | "unknown"}
  m = {"x": {"ref": [...], "cand": [...]}, "y": {...}, "evidence": str}
  score = min(cell footprint F1, directed adjacency F1); geometry, events, partial
  separator runs and T junctions are reported separately.
"""
from __future__ import annotations

import json

A_METRIC_ID = "M2_local_ab_v1"
B_METRIC_ID = "M2_B_aligned_detail_v1"


def _avg(xs):
    return sum(xs) / len(xs) if xs else None


def _f1(t, n, m):
    return 2 * t / (n + m) if n + m else None


def _key(x) -> str:
    """Compact JSON key, identical to JavaScript JSON.stringify for these values."""
    return json.dumps(x, separators=(",", ":"), ensure_ascii=False)


def _finite(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and x == x and abs(x) != float("inf")


# --- A: semantic layout ----------------------------------------------------------------------

def _dist(a, b):
    return max(abs(x - b[i]) for i, x in enumerate(a))


def _norm(p, b):
    if (len(b) != 4 or not all(_finite(v) for v in b) or b[2] <= b[0] or b[3] <= b[1] or len(p) != 2
            or not all(_finite(v) for v in p) or p[0] < b[0] or p[0] > b[2] or p[1] < b[1] or p[1] > b[3]):
        raise ValueError("invalid frame/point")
    return [(p[0] - b[0]) / (b[2] - b[0]), (p[1] - b[1]) / (b[3] - b[1])]


def semantic(a: dict, b: dict, complete: bool = True, source_total=None, candidate_total=None,
             edges=None) -> dict:
    edges = edges or []
    if not complete:
        return {"status": "partial", "score": None}
    if a.get("anchor_kind") != b.get("anchor_kind"):
        raise ValueError("inconsistent anchor kind")
    am = {n["id"]: n for n in a["nodes"]}
    bm = {n["id"]: n for n in b["nodes"]}
    if len(am) != len(a["nodes"]) or len(bm) != len(b["nodes"]):
        raise ValueError("duplicate semantic ID")
    ids = sorted(k for k in am if k in bm)
    at = len(am) if source_total is None else source_total
    bt = len(bm) if candidate_total is None else candidate_total
    if at < len(am) or bt < len(bm):
        raise ValueError("invalid coverage denominator")
    coverage = {"matched": len(ids), "source_total": at, "candidate_total": bt,
                "source": len(ids) / at if at else None, "candidate": len(ids) / bt if bt else None}
    if not ids:
        return {"status": "not_comparable", "score": None, "coverage": coverage}
    ps = {i: _norm(am[i]["p"], a["frame"]) for i in ids}
    qs = {i: _norm(bm[i]["p"], b["frame"]) for i in ids}
    nodes = [{"id": i, "reference": ps[i], "candidate": qs[i], "displacement": _dist(ps[i], qs[i]),
              "score": 1 - _dist(ps[i], qs[i])} for i in ids]

    def pair(i, j):
        v = [x - ps[i][k] for k, x in enumerate(ps[j])]
        w = [x - qs[i][k] for k, x in enumerate(qs[j])]
        d = _dist(v, w)
        return {"source": i, "target": j, "reference_vector": v, "candidate_vector": w,
                "displacement": d, "score": 1 - min(1, d)}

    pairs = [pair(ids[i], ids[j]) for i in range(len(ids)) for j in range(i + 1, len(ids))]
    grounded = []
    for e in edges:
        if e.get("source") in ids and e.get("target") in ids and e["source"] != e["target"]:
            g = pair(e["source"], e["target"])
            if "predicate" in e:
                g["predicate"] = e["predicate"]
            grounded.append(g)
    node_score = _avg([x["score"] for x in nodes])
    relation_score = _avg([x["score"] for x in pairs])
    edge_score = _avg([x["score"] for x in grounded])
    return {"status": "compared_scope",
            "score": min(x for x in (node_score, relation_score, edge_score) if x is not None),
            "node_score": node_score, "relation_score": relation_score, "semantic_edge_score": edge_score,
            "coverage": coverage, "grounded_semantic_edges": len(grounded),
            "requested_semantic_edges": len(edges),
            "worst_node_displacement": max(x["displacement"] for x in nodes),
            "worst_pair_displacement": max(x["displacement"] for x in pairs) if pairs else None,
            "nodes": nodes, "pairs": pairs, "edges": grounded}


# --- B: aligned physical cells ---------------------------------------------------------------

def _cmp(a, b) -> dict:
    A, B = list(dict.fromkeys(a)), list(dict.fromkeys(b))
    bs, as_ = set(B), set(A)
    tp = sum(1 for x in A if x in bs)
    return {"score": _f1(tp, len(A), len(B)), "tp": tp, "fn": len(A) - tp, "fp": len(B) - tp,
            "reference": len(A), "candidate": len(B),
            "recall": tp / len(A) if A else None, "precision": tp / len(B) if B else None,
            "missing": [x for x in A if x not in bs], "extra": [x for x in B if x not in as_]}


def validate(t: dict) -> dict:
    """Cell id -> [c0, r0, c1, r1] on the observed lattice, in first-seen (row-major) order."""
    g = t.get("grid")
    if (not g or not g[0] or any(len(r) != len(g[0]) or any(not isinstance(x, str) or not x for x in r)
                                 for r in g)):
        raise ValueError("invalid grid")
    for ax, n in ((t.get("x_edges"), len(g[0])), (t.get("y_edges"), len(g))):
        if (not isinstance(ax, list) or len(ax) != n + 1
                or any(not _finite(x) or (i and x <= ax[i - 1]) for i, x in enumerate(ax))):
            raise ValueError("invalid axis")
    boxes: dict[str, list[int]] = {}
    for r in range(len(g)):
        for c in range(len(g[0])):
            k = g[r][c]
            b = boxes.get(k, [c, r, c + 1, r + 1])
            boxes[k] = [min(b[0], c), min(b[1], r), max(b[2], c + 1), max(b[3], r + 1)]
    for cid, b in boxes.items():
        for r in range(b[1], b[3]):
            for c in range(b[0], b[2]):
                if g[r][c] != cid:
                    raise ValueError("nonrectangular cell")
    return boxes


def _axis(m, n, k) -> int:
    if not m or len(m["ref"]) != n or len(m["cand"]) != k:
        raise ValueError("axis size")
    common = sorted(set(m["ref"]) | set(m["cand"]))
    for a in (m["ref"], m["cand"]):
        if (any(not isinstance(x, int) or isinstance(x, bool) or (i and x <= a[i - 1]) for i, x in enumerate(a))
                or a[0] != 0 or a[-1] != common[-1]):
            raise ValueError("axis order/endpoints")
    if any(x != i for i, x in enumerate(common)):
        raise ValueError("noncontiguous common axis")
    return len(common) - 1


def compare(a: dict, b: dict, m: dict | None) -> dict:
    if a.get("kind") == "unknown" or b.get("kind") == "unknown" or a.get("complete") is False \
            or b.get("complete") is False:
        return {"status": "partial", "score": None}
    if a.get("kind") == "non_grid" and b.get("kind") == "non_grid":
        return {"status": "not_applicable", "score": None}
    if a.get("kind") == "non_grid" or b.get("kind") == "non_grid":
        return {"status": "representation_changed", "score": 0}
    if not (m or {}).get("evidence"):
        return {"status": "axis_correspondence_unresolved", "score": None}
    ab, bb = validate(a), validate(b)
    C = _axis(m["x"], len(a["x_edges"]), len(b["x_edges"]))
    R = _axis(m["y"], len(a["y_edges"]), len(b["y_edges"]))

    def lift(t, boxes, side):
        x, y = m["x"][side], m["y"][side]
        g = [[None] * C for _ in range(R)]
        mapped, geo = {}, {}
        for cid, s in boxes.items():
            q = [x[s[0]], y[s[1]], x[s[2]], y[s[3]]]
            mapped[cid] = q
            geo[cid] = [((t["y_edges"] if i % 2 else t["x_edges"])[v] - (t["y_edges"] if i % 2 else t["x_edges"])[0])
                        / ((t["y_edges"] if i % 2 else t["x_edges"])[-1] - (t["y_edges"] if i % 2 else t["x_edges"])[0])
                        for i, v in enumerate(s)]
            for r in range(q[1], q[3]):
                for c in range(q[0], q[2]):
                    g[r][c] = cid
        v = [[c == 0 or c == C or g[r][c - 1] != g[r][c] for r in range(R)] for c in range(C + 1)]
        h = [[r == 0 or r == R or g[r - 1][c] != g[r][c] for c in range(C)] for r in range(R + 1)]
        edges: dict[str, None] = {}
        for r in range(R):
            for c in range(C):
                if c + 1 < C and v[c + 1][r]:
                    edges[_key([g[r][c], "right", g[r][c + 1]])] = None
                if r + 1 < R and h[r + 1][c]:
                    edges[_key([g[r][c], "below", g[r + 1][c]])] = None
        runs, junctions, separators = [], [], []

        def scan(d, i, line):
            start = None
            for j in range(len(line) + 1):
                on = j < len(line) and line[j]
                if on and start is None:
                    start = j
                if not on and start is not None:
                    key = _key([d, i, start, j])
                    separators.append(key)
                    if start != 0 or j != len(line):
                        runs.append(key)
                    start = None

        for c in range(1, C):
            scan("v", c, v[c])
        for r in range(1, R):
            scan("h", r, h[r])
        for r in range(1, R):
            for c in range(1, C):
                arms = [int(v[c][r - 1]), int(h[r][c]), int(v[c][r]), int(h[r][c - 1])]
                if sum(arms) == 3:
                    junctions.append(_key([c, r, *arms]))
        return {"g": g, "mapped": mapped, "geo": geo, "edges": list(edges), "runs": runs,
                "junctions": junctions, "separators": separators}

    A, B = lift(a, ab, "ref"), lift(b, bb, "cand")
    reverse = {_key(q): cid for cid, q in B["mapped"].items()}
    pairs = [[cid, reverse[_key(q)]] for cid, q in A["mapped"].items() if _key(q) in reverse]
    mp = dict((i, j) for i, j in pairs)
    good = set(B["edges"])
    tp = 0
    for s in A["edges"]:
        i, d, j = json.loads(s)
        if i in mp and j in mp and _key([mp[i], d, mp[j]]) in good:
            tp += 1
    cf = _f1(len(pairs), len(ab), len(bb))
    af = _f1(tp, len(A["edges"]), len(B["edges"]))

    adj: dict[str, dict[str, None]] = {}          # ordered sets, matching JavaScript Map/Set order
    for r in range(R):
        for c in range(C):
            i, j = "a:" + A["g"][r][c], "b:" + B["g"][r][c]
            adj.setdefault(i, {})
            adj.setdefault(j, {})
            adj[i][j] = None
            adj[j][i] = None
    seen, events = set(), []
    for i in adj:
        if i in seen:
            continue
        queue, xs, ys = [i], [], []
        seen.add(i)
        while queue:
            k = queue.pop()
            (xs if k.startswith("a:") else ys).append(k[2:])
            for j in adj[k]:
                if j not in seen:
                    seen.add(j)
                    queue.append(j)
        if len(xs) != 1 or len(ys) != 1:
            events.append({"kind": "split" if len(xs) == 1 else "merge" if len(ys) == 1 else "repartition",
                           "reference": xs, "candidate": ys})
    disp = [sum(abs(v - B["geo"][j][k]) for k, v in enumerate(A["geo"][i])) / 4 for i, j in pairs]
    runs, junctions, separator = _cmp(A["runs"], B["runs"]), _cmp(A["junctions"], B["junctions"]), \
        _cmp(A["separators"], B["separators"])
    score = min(cf, af if af is not None else cf)
    naive = [cf, af if af is not None else cf, runs["score"] if runs["score"] is not None else 1,
             junctions["score"] if junctions["score"] is not None else 1]
    return {"status": "aligned_scoped", "score": score, "cell_f1": cf, "adjacency_f1": af,
            "geometry": 1 - _avg(disp) if disp else None,
            "coverage": [len(pairs) / len(ab), len(pairs) / len(bb)],
            "reference_cells": len(ab), "candidate_cells": len(bb), "matched_cells": len(pairs),
            "events": events, "mapping": pairs,
            "detail": {"partial_runs": runs, "T_junctions": junctions, "all_runs": separator,
                       "naive_min": min(naive)},
            "common_shape": [R, C], "alignment": m}
