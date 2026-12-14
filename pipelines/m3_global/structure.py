"""M3 Global structure score (metric M3_global_structure_v2). No model calls.

The blocks ("chunks") are fixed by the source reading; the generated reading says where each
source chunk is (or that it is missing or merged into another) and which chunks it has that the
source has not (extra). Exact position does not matter; the arrangement does.

Coordinates: page-normalized 0-1000 per page; pages are stacked vertically (page n adds
(n - 1) * 1000 to y), so the whole document is one plane and a chunk that moved to another page
is far from its source place but keeps its order.

Scores come from defect counts (common/scoring.py: score = 1/(1+alpha*n)).
A  position roughly kept. A source chunk passes when its generated box intersects its source box
   (positive area). Defects: every source chunk that does not pass (moved, missing, or unknown:
   its place could not be read, which counts as not kept) plus every extra or duplicate chunk.
   raw = passed / (source chunks + extra chunks) is kept as a diagnostic.
B  arrangement kept. For a pair of chunks the relation on each axis comes from the share f of the
   shorter interval the two have in common: f >= hi (default 0.6) "overlap"; f <= lo (default 0.4)
   "before" or "after" (smaller center first); in between "near-before" / "near-after", a borderline
   that agrees with "overlap" and with its own direction, so reading noise around one threshold
   (e.g. 0.49 against 0.50) never makes a defect. A pair disagrees when either axis disagrees between
   the source and the generated document (config m3_global.overlap_band = [lo, hi]). Only chunks found in both documents are paired (missing,
   unknown and extra chunks are A defects already). Defects: the fewest chunks whose removal leaves
   no disagreeing pair (a chunk that moved out of order counts once, not once per pair it breaks).
   raw = agreeing pairs / pairs over source + extra chunks (the v1 ratio) is kept as a diagnostic.
"""
from __future__ import annotations

from itertools import combinations

from ..common.scoring import DEFAULT_FIRST, defect_score

METRIC_ID = "M3_global_structure_v2"
OVERLAP_BAND = (0.4, 0.6)
AXES = ("x", "y")


def stacked(page: int, bbox: list[float]) -> list[float]:
    off = (page - 1) * 1000
    return [bbox[0], bbox[1] + off, bbox[2], bbox[3] + off]


def intersects(a: list[float], b: list[float]) -> bool:
    return min(a[2], b[2]) > max(a[0], b[0]) and min(a[3], b[3]) > max(a[1], b[1])


def _axis(a0, a1, b0, b1, band=OVERLAP_BAND) -> str:
    lo, hi = band
    shorter = min(a1 - a0, b1 - b0)
    f = (min(a1, b1) - max(a0, b0)) / shorter if shorter > 0 else 0.0
    if f >= hi:
        return "overlap"
    side = "before" if a0 + a1 < b0 + b1 else "after"
    return side if f <= lo else f"near-{side}"


def relation(a: list[float], b: list[float], band=OVERLAP_BAND) -> dict:
    """Where a is relative to b: {"x": before|near-before|overlap|near-after|after, "y": ...}
    (before = left of / above)."""
    return {"x": _axis(a[0], a[2], b[0], b[2], band), "y": _axis(a[1], a[3], b[1], b[3], band)}


def _axis_agrees(r: str, s: str) -> bool:
    if r == s:
        return True
    for side in ("before", "after"):
        if {r, s} <= {f"near-{side}", side, "overlap"} and (r.startswith("near-") or s.startswith("near-")):
            return True
    return False


def agrees(rs: dict, rg: dict) -> bool:
    return all(_axis_agrees(rs[k], rg[k]) for k in AXES)


def fewest_to_remove(pairs: list[tuple[str, str]], exact_up_to: int = 16) -> list[str]:
    """Smallest set of chunks touching every disagreeing pair (vertex cover): exact when few chunks
    are involved, greedy (most pairs first, then id) otherwise."""
    nodes = sorted({c for p in pairs for c in p})
    if not pairs:
        return []
    if len(nodes) <= exact_up_to:
        for k in range(1, len(nodes) + 1):
            for pick in combinations(nodes, k):
                chosen = set(pick)
                if all(a in chosen or b in chosen for a, b in pairs):
                    return list(pick)
    left, out = list(pairs), []
    while left:
        deg = {}
        for a, b in left:
            deg[a] = deg.get(a, 0) + 1
            deg[b] = deg.get(b, 0) + 1
        c = min(deg, key=lambda x: (-deg[x], x))
        out.append(c)
        left = [p for p in left if c not in p]
    return sorted(out)


def score(src: dict, gen: dict, extra: list, unknown: set, first: float = DEFAULT_FIRST,
          band=OVERLAP_BAND) -> dict:
    """src: chunk id -> stacked source box; gen: chunk id -> stacked generated box (found or merged);
    extra: [{"id", "box"}] generated chunks the source does not have; unknown: chunk ids whose place
    could not be read (counted as not kept)."""
    ids = list(src)
    nodes = []
    for c in ids:
        found = c in gen and c not in unknown
        nodes.append({"id": c, "found": found, "unknown": c in unknown,
                      "overlap": found and intersects(src[c], gen[c])})
    n_total = len(ids) + len(extra)
    passed = sum(n["overlap"] for n in nodes)
    failed = [n["id"] for n in nodes if not n["overlap"]]
    a_defects = len(failed) + len(extra)
    both = [c for c in ids if c in gen and c not in unknown]
    disagreeing, agree = [], 0
    for a, b in combinations(both, 2):
        rs, rg = relation(src[a], src[b], band), relation(gen[a], gen[b], band)
        if agrees(rs, rg):
            agree += 1
        else:
            disagreeing.append({"pair": [a, b], "source": rs, "generated": rg})
    out_of_order = fewest_to_remove([tuple(d["pair"]) for d in disagreeing])
    n_pairs = n_total * (n_total - 1) // 2
    return {
        "metric": METRIC_ID,
        "A": {"score": defect_score(a_defects, first), "defects": a_defects,
              "raw": passed / n_total if n_total else None, "passed": passed, "total": n_total,
              "failed": failed, "unknown": sorted(unknown & set(ids)), "extra": [e["id"] for e in extra],
              "nodes": nodes},
        "B": {"score": defect_score(len(out_of_order), first), "defects": len(out_of_order),
              "out_of_order": out_of_order, "raw": agree / n_pairs if n_pairs else None,
              "agreeing_pairs": agree, "pairs": n_pairs, "paired_chunks": len(both),
              "disagreeing": disagreeing},
    }
