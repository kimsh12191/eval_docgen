"""Diversity based on positions of stable field IDs, and local table diagnostics."""
from __future__ import annotations

from itertools import combinations
from pathlib import Path
from statistics import median

import cv2
import numpy as np
from PIL import Image

import grid2d
import structure


def anchors(snapshot, id_map):
    by_id = {}
    for field in snapshot["fields"]:
        semantic_id = id_map.get(field["id"])
        if not semantic_id or not field["slot"] or field["page"] < 0:
            continue
        page = field["page"]
        l, t, r, b = snapshot["pages"][page]["box"]
        x0, y0, x1, y1 = field["box"]
        rec = (page, ((x0 + x1)/2-l)/max(1, r-l), ((y0+y1)/2-t)/max(1, (r-l)*1.414))
        by_id.setdefault(semantic_id, []).append(rec)
    return {k: v[0] for k, v in by_id.items() if len(v) == 1}


def layout_distance(a, b, min_anchors=4, tolerance=0.025, *, remove_translation=False):
    """Page movement and relative reordering; ignore text and small nudges."""
    shared = sorted(set(a).intersection(b))
    if len(shared) < min_anchors:
        return {"anchors": len(shared), "score": None}

    def sign(delta):
        return int(delta > tolerance) - int(delta < -tolerance)

    def relation(x, y):
        if x[0] != y[0]:
            return (x[0] > y[0]) - (x[0] < y[0]), 0, 0
        return 0, sign(x[1]-y[1]), sign(x[2]-y[2])

    def positions_changed(offsets):
        return sum(
            a[k][0] != b[k][0] or max(
                abs(b[k][axis] - a[k][axis] - offsets.get(a[k][0], (0, 0))[axis - 1])
                for axis in (1, 2)
            ) > 0.075 for k in shared
        ) / len(shared)

    absolute = positions_changed({})
    page_offsets = {}
    if remove_translation:
        by_page = {}
        for k in shared:
            if a[k][0] == b[k][0]:
                by_page.setdefault(a[k][0], []).append(k)
        # A common page shift is a nuisance for structure comparison. Estimate it
        # from the median displacement, independently for each unchanged page.
        page_offsets = {
            page: tuple(median(b[k][axis] - a[k][axis] for k in keys) for axis in (1, 2))
            for page, keys in by_page.items() if len(keys) >= min_anchors
        }
    moved = positions_changed(page_offsets)
    pairs = list(combinations(shared, 2))
    reordered = sum(relation(a[x], a[y]) != relation(b[x], b[y]) for x, y in pairs) / len(pairs)
    return {"anchors": len(shared), "position_change": moved, "relative_order_change": reordered,
            "absolute_position_change": absolute, "legacy_score": (absolute + reordered) / 2,
            "score": (moved + reordered) / 2}


def table_blocks(a, b, *, table_rules=False):
    score, _, _, info = grid2d.score(a, b, table_rules=table_rules)
    old_s, _, _ = structure.score(a, b)
    result = {"G": score, "S": old_s, "blocks": [], "extra_blocks": []}
    if info is None:
        return result
    ga, gb, pairs, cache = info
    pa = [i for i, path in enumerate(a, 1) for _ in grid2d.grids(path, table_rules=table_rules)]
    pb = [i for i, path in enumerate(b, 1) for _ in grid2d.grids(path, table_rules=table_rules)]

    def errors(grids, pages, groups, data):
        out = []
        for i, (ys, xs, grid) in enumerate(grids):
            R, C = grid.shape[:2]
            mat = np.zeros((R, C))
            if i in groups:
                rows, cols, F = data(i, groups[i])
                for ra, rb in rows:
                    for ca, cb in cols:
                        mat[ra, ca] = F[ra, ca, rb, cb]
            diff = [([round(xs[c]), round(ys[r]), round(xs[c+1]), round(ys[r+1])],
                     round(float(mat[r,c]), 4))
                    for r, c in zip(*np.where(mat < 0.999))]
            out.append({"block": i, "page":pages[i], "bounds": [round(xs[0]), round(ys[0]), round(xs[-1]), round(ys[-1])],
                        "matched_block": groups.get(i), "cells": R*C, "different": len(diff),
                        "cell_regions": diff})
        return out

    result["blocks"] = errors(ga, pa, dict(pairs), lambda i,j: cache[i,j][1:])
    def side_b(i,j):
        _, rows, cols, F = cache[j,i]
        return [(b,a) for a,b in rows], [(b,a) for a,b in cols], F.transpose(2,3,0,1)
    result["candidate_blocks"] = errors(gb, pb, {j:i for i,j in pairs}, side_b)
    result["extra_blocks"] = [v["block"] for v in result["candidate_blocks"] if v["matched_block"] is None]
    return result


def structure_summary(details):
    """Preserve any detected local topology discrepancy, on either side."""
    reference = [b for b in details["blocks"] if b["different"]]
    candidate = [b for b in details.get("candidate_blocks", []) if b["different"]]
    score = details["G"]
    if score is None:
        status = "insufficient_grid"
    elif not details.get("candidate_blocks"):
        status = "candidate_grid_unavailable"
    else:
        status = "local_changes" if reference or candidate else "no_detected_change"
    return {"status": status,
            "local_change": bool(reference or candidate) if status in {"local_changes", "no_detected_change"} else None,
            "source_changed_blocks": len(reference) if score is not None else None,
            "candidate_changed_blocks": len(candidate) if score is not None else None,
            "source_changed_grid_positions": sum(b["different"] for b in reference) if score is not None else None,
            "candidate_changed_grid_positions": sum(b["different"] for b in candidate) if score is not None else None,
            "candidate_changes": [{k: v for k, v in b.items() if k != "cell_regions"}
                                  for b in candidate]}


def removed_vertical_rules(a: Path, b: Path):
    """Supplement for registered images: locate short removed rules missed by G."""
    ia = np.asarray(Image.open(a).convert("L"))
    ib = np.asarray(Image.open(b).convert("L"))
    if ia.shape != ib.shape:
        return None
    src, dst = [(im < 160).astype(np.uint8) for im in (ia, ib)]
    k = cv2.getStructuringElement(cv2.MORPH_RECT, (1, 12))
    src = cv2.morphologyEx(src, cv2.MORPH_OPEN, k)
    dst = cv2.morphologyEx(dst, cv2.MORPH_OPEN, k)
    match = cv2.dilate(dst, np.ones((3, 3), np.uint8))
    missing = cv2.morphologyEx(src & (1-match), cv2.MORPH_OPEN, k)
    _, _, stats, _ = cv2.connectedComponentsWithStats(missing, 8)
    return [[int(x),int(y),int(x+w),int(y+h)] for x,y,w,h,n in stats[1:]
            if h >= 12 and h >= 4*w]
