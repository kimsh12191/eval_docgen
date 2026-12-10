"""From checked readings to region A/B, verification statements and the document score.

No model calls. Coordinates of a region reading are 0-1000 within its crop.

Region A  calc.semantic on paired labels (anchor: visible label center). Label
          points slightly outside the frame (within label_tolerance) are moved onto
          it; farther ones are dropped. Unpaired labels lower coverage only: missing
          fields are M1's concern, not M2's.
Region B  calc.compare on both grids with the lattice built from boundary pairs.
          After verification, a region with any structural event that was not
          confirmed (false or unknown) gets B = null, status "unverified".
Document  per component, the weighted mean over source regions:
            weight A = number of source labels, weight B = number of source cells;
            an unmatched source region scores 0 (it is missing);
            a region whose score is null is left out and lowers coverage
            (scored weight / weight of all regions with a known weight);
          the lowest region score is reported with it. Status is "unknown" when
          anything was left out or could not be read, else "scored".
"""
from __future__ import annotations

from . import calc, lattice

ANCHOR = "visible_label_center_approx"


# --- region A --------------------------------------------------------------------------------

def _inside(p, frame, tol):
    x, y = p
    if x < frame[0] - tol or x > frame[2] + tol or y < frame[1] - tol or y > frame[3] + tol:
        return None
    return [min(max(x, frame[0]), frame[2]), min(max(y, frame[1]), frame[3])]


def region_a(src: dict, gen: dict, label_pairs: list[list[str]], tol: float) -> dict:
    if src["truncated"] or gen["truncated"]:
        return {"status": "partial", "score": None, "reason": "region cut off at the crop edge"}
    sl = {l["id"]: l for l in src["labels"]}
    gl = {l["id"]: l for l in gen["labels"]}
    a_nodes, b_nodes, dropped = [], [], []
    for k, (s, g) in enumerate(label_pairs):
        p, q = _inside(sl[s]["p"], src["frame"], tol), _inside(gl[g]["p"], gen["frame"], tol)
        if p is None or q is None:
            dropped.append([s, g])
            continue
        a_nodes.append({"id": f"n{k}", "p": p})
        b_nodes.append({"id": f"n{k}", "p": q})
    result = calc.semantic({"frame": src["frame"], "anchor_kind": ANCHOR, "nodes": a_nodes},
                           {"frame": gen["frame"], "anchor_kind": ANCHOR, "nodes": b_nodes},
                           source_total=max(len(sl), len(a_nodes)), candidate_total=max(len(gl), len(b_nodes)))
    result["labels"] = {f"n{k}": [sl[s]["text"], gl[g]["text"]] for k, (s, g) in enumerate(label_pairs)
                        if [s, g] not in dropped}
    if dropped:
        result["dropped_label_pairs"] = dropped
    return result


# --- region B --------------------------------------------------------------------------------

def region_b(src: dict, gen: dict, axes: dict | None, axes_unresolved: str = "") -> dict:
    sg, gg = dict(src["grid"]), dict(gen["grid"])
    if src["truncated"]:
        sg["complete"] = False
    if gen["truncated"]:
        gg["complete"] = False
    alignment = None
    if axes is not None and sg.get("kind") == "grid" and gg.get("kind") == "grid":
        try:
            alignment = lattice.alignment(axes, sg, gg)
        except lattice.LatticeError as e:
            axes_unresolved = f"boundary pairs not usable: {e}"
    result = calc.compare(sg, gg, alignment)
    if result["status"] == "axis_correspondence_unresolved" and axes_unresolved:
        result["reason"] = axes_unresolved
    return result


# --- verification statements -----------------------------------------------------------------

def _cell_text(read: dict, cell: str) -> str:
    """Where a cell is (1-based rows/columns of that side's grid) and the labels inside it."""
    g = read["grid"]
    box = calc.validate(g)[cell]
    xe, ye = g["x_edges"], g["y_edges"]
    inside = [l["text"] for l in read["labels"]
              if xe[box[0]] <= l["p"][0] <= xe[box[2]] and ye[box[1]] <= l["p"][1] <= ye[box[3]]]
    rows = f"row {box[1] + 1}" if box[3] - box[1] == 1 else f"rows {box[1] + 1}-{box[3]}"
    cols = f"column {box[0] + 1}" if box[2] - box[0] == 1 else f"columns {box[0] + 1}-{box[2]}"
    return f"the cell at {rows}, {cols}" + (f" (containing '{', '.join(inside[:3])}')" if inside else "")


def statements(region_id: str, role: str, src: dict, gen: dict, b: dict, start: int) -> list[dict]:
    """One true/false statement per structural event of an aligned region B."""
    out = []
    for n, ev in enumerate(b.get("events", []), start):
        ref = "; ".join(_cell_text(src, c) for c in ev["reference"])
        cand = "; ".join(_cell_text(gen, c) for c in ev["candidate"])
        where = f"In region '{role}' (source image {region_id}),"
        if ev["kind"] == "split":
            text = (f"{where} the single source cell {ref} is divided into {len(ev['candidate'])} separate cells "
                    f"in the generated image: {cand}.")
        elif ev["kind"] == "merge":
            text = (f"{where} the {len(ev['reference'])} separate source cells {ref} are one merged cell in the "
                    f"generated image: {cand}.")
        else:
            text = (f"{where} the area covered by the source cells {ref} is divided differently in the generated "
                    f"image ({len(ev['reference'])} cells in the source, {len(ev['candidate'])} in the generated: "
                    f"{cand}).")
        out.append({"qid": f"q{n}", "region": region_id, "event": ev, "text": text})
    return out


def apply_verification(b: dict, answers: dict, qids: list[str]) -> dict:
    """Conservative: any structural event not answered 'true' makes the region B null."""
    if not qids:
        return b
    got = {q: answers.get(q, "unknown") for q in qids}
    b = dict(b)
    b["verification"] = got
    if any(a != "true" for a in got.values()):
        b["raw_score"], b["score"], b["status"] = b.get("score"), None, "unverified"
    return b


# --- document --------------------------------------------------------------------------------

def _component(rows: list[dict], key: str, wkey: str) -> dict:
    known = [r for r in rows if r.get(wkey) is not None]
    scored = [r for r in known if r[key] is not None]
    total = sum(r[wkey] for r in known)
    sw = sum(r[wkey] for r in scored)
    score = sum(r[key] * r[wkey] for r in scored) / sw if sw else None
    worst = min(scored, key=lambda r: r[key]) if scored else None
    return {"score": score, "coverage": sw / total if total else None,
            "scored_regions": len(scored), "regions": len(rows),
            "unknown_weight_regions": len(rows) - len(known),
            "worst_region": {"id": worst["src"], "score": worst[key]} if worst else None}


def document(regions: list[dict], unmatched_src: list[dict], left_out: list[dict], complete: bool) -> dict:
    """regions: paired rows {src, A, B, weight_A, weight_B}; unmatched_src: rows scored 0;
    left_out: source regions that could not be scored at all (ambiguous, unreadable)."""
    rows = []
    for r in regions:
        rows.append({"src": r["src"], "A": r["A"].get("score"), "B": r["B"].get("score"),
                     "wA": r["weight_A"], "wB": r["weight_B"]})
    for r in unmatched_src:
        rows.append({"src": r["src"], "A": 0.0 if r["weight_A"] else None, "B": 0.0 if r["weight_B"] else None,
                     "wA": r["weight_A"], "wB": r["weight_B"]})
    for r in left_out:
        rows.append({"src": r["src"], "A": None, "B": None, "wA": r.get("weight_A"), "wB": r.get("weight_B")})
    A, B = _component(rows, "A", "wA"), _component(rows, "B", "wB")
    full = complete and not left_out and all(c["coverage"] in (None, 1.0) and not c["unknown_weight_regions"]
                                             for c in (A, B))
    status = "no_regions" if not rows else ("scored" if full else "unknown")
    return {"status": status, "A": A, "B": B}


def weights(read: dict | None) -> tuple[int | None, int | None]:
    """(labels, cells) of a source region reading; None when unknown."""
    if read is None:
        return None, None
    g = read["grid"]
    cells = len(calc.validate(g)) if g.get("kind") == "grid" else (0 if g.get("kind") == "non_grid" else None)
    return len(read["labels"]), cells
