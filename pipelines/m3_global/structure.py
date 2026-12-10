"""M3 Global structure score (metric M3_global_structure_v1). No model calls.

The blocks ("chunks") are fixed by the source reading; the generated reading says where each
source chunk is (or that it is missing or merged into another) and which chunks it has that the
source has not (extra). Exact position does not matter; the arrangement does.

Coordinates: page-normalized 0-1000 per page; pages are stacked vertically (page n adds
(n - 1) * 1000 to y), so the whole document is one plane and a chunk that moved to another page
is far from its source place but keeps its order.

A  position roughly kept: a source chunk passes when its generated box intersects its source box
   (positive area). A = passed / (source chunks + extra chunks); a missing chunk fails, every
   extra chunk counts as one more failure.
B  arrangement kept: for every pair of chunks, the relation on each axis is "before", "overlap"
   or "after". Two intervals overlap when they share at least half of the shorter one; otherwise
   the one with the smaller center comes before. A pair agrees when both axes have the same
   relation in the source and the generated document. B = agreeing pairs / all pairs over
   source + extra chunks; a pair with a missing or extra chunk does not agree.
   With fewer than two chunks B is not applicable (None).
Unknown chunks (their place could not be read) are left out of both and make the status "partial".
"""
from __future__ import annotations

from itertools import combinations

METRIC_ID = "M3_global_structure_v1"
OVERLAP_SHARE = 0.5
AXES = ("x", "y")


def stacked(page: int, bbox: list[float]) -> list[float]:
    off = (page - 1) * 1000
    return [bbox[0], bbox[1] + off, bbox[2], bbox[3] + off]


def intersects(a: list[float], b: list[float]) -> bool:
    return min(a[2], b[2]) > max(a[0], b[0]) and min(a[3], b[3]) > max(a[1], b[1])


def _axis(a0, a1, b0, b1) -> str:
    shared = min(a1, b1) - max(a0, b0)
    if shared >= OVERLAP_SHARE * min(a1 - a0, b1 - b0):
        return "overlap"
    return "before" if a0 + a1 < b0 + b1 else "after"


def relation(a: list[float], b: list[float]) -> dict:
    """Where a is relative to b: {"x": before|overlap|after, "y": ...} (before = left of / above)."""
    return {"x": _axis(a[0], a[2], b[0], b[2]), "y": _axis(a[1], a[3], b[1], b[3])}


def score(src: dict, gen: dict, extra: list, unknown: set) -> dict:
    """src: chunk id -> stacked source box; gen: chunk id -> stacked generated box (found or merged);
    extra: [{"id", "box"}] generated chunks the source does not have; unknown: chunk ids not judged."""
    ids = [c for c in src if c not in unknown]
    nodes = []
    for c in ids:
        found = c in gen
        nodes.append({"id": c, "found": found, "overlap": found and intersects(src[c], gen[c])})
    n_total = len(ids) + len(extra)
    passed = sum(n["overlap"] for n in nodes)
    pairs, agree = [], 0
    for a, b in combinations(ids, 2):
        if a in gen and b in gen:
            rs, rg = relation(src[a], src[b]), relation(gen[a], gen[b])
            same = rs == rg
            agree += same
            if not same:
                pairs.append({"pair": [a, b], "source": rs, "generated": rg})
        else:
            pairs.append({"pair": [a, b], "source": relation(src[a], src[b]), "generated": None})
    n_pairs = n_total * (n_total - 1) // 2
    return {
        "metric": METRIC_ID,
        "A": {"score": passed / n_total if n_total else None, "passed": passed, "total": n_total,
              "failed": [n["id"] for n in nodes if not n["overlap"]], "nodes": nodes},
        "B": {"score": agree / n_pairs if n_pairs else None, "agreeing_pairs": agree, "pairs": n_pairs,
              "pairs_with_extra": n_pairs - len(ids) * (len(ids) - 1) // 2,
              "disagreeing": pairs},
    }
