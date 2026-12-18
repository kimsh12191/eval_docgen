"""From checked readings to region A/B defects, verification statements and the document score.

No model calls. Coordinates of a region reading are 0-1000 within its crop. Scores come from defect
counts (common/scoring.py: score = 1/(1+alpha*n)); the continuous research scores of calc.py are
kept as "raw" diagnostics. Nothing is left unknown.

Region A defects (labels)
  - a source label with no generated counterpart, and a generated label with no source counterpart;
    each is put to verification ("this label is in one image and not in the other region"), and a
    refuted one (the label is in both images; one reader left it out) is dropped
  - a paired label whose frame-normalized position moved more than label_shift_defect (Chebyshev)
  - a paired label that lies outside its region frame by more than label_tolerance
  - a region cut off at the crop edge cannot be judged: 1 defect
Region B defects (cells)
  - each structural event (split / merge / repartition) of the aligned grids; after verification a
    refuted event ("false") is dropped, a confirmed or unsettled one stays
  - one side a grid and the other not (representation changed): every cell of the grid side
  - grid unreadable, region cut off, or line correspondence unresolved: 1 defect
Document  defects of all paired regions, plus
  - an unmatched source region: all its labels (at least 1) and all its cells
  - an unmatched generated region: likewise
  - a source region whose counterpart is ambiguous: 1 A defect and 1 B defect
  - an unreadable area of a generated page: 1 A defect
  Verdict: pass with no defect, else fail ("no_regions" when neither side has a region).
"""
from __future__ import annotations

from ..common.scoring import DEFAULT_FIRST, defect_score, summary
from . import calc, lattice

ANCHOR = "visible_label_center_approx"
DEFAULT_SHIFT = 0.15


# --- region A --------------------------------------------------------------------------------

def _inside(p, frame, tol):
    x, y = p
    if x < frame[0] - tol or x > frame[2] + tol or y < frame[1] - tol or y > frame[3] + tol:
        return None
    return [min(max(x, frame[0]), frame[2]), min(max(y, frame[1]), frame[3])]


def region_a(src: dict, gen: dict, label_pairs: list[list[str]], tol: float, shift: float = DEFAULT_SHIFT,
             first: float = DEFAULT_FIRST) -> dict:
    if src["truncated"] or gen["truncated"]:
        return {"status": "partial", "raw": None, "defects": 1, "score": defect_score(1, first), "unjudged": True,
                "reason": "region cut off at the crop edge"}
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
    paired_s, paired_g = {s for s, _ in label_pairs}, {g for _, g in label_pairs}
    unpaired_src = [sl[i]["text"] for i in sl if i not in paired_s]
    unpaired_gen = [gl[i]["text"] for i in gl if i not in paired_g]
    shifted = [{"labels": result["labels"][n["id"]], "displacement": n["displacement"]}
               for n in result.get("nodes", []) if n["displacement"] > shift]
    outside = [[sl[s]["text"], gl[g]["text"]] for s, g in dropped]
    defects = len(unpaired_src) + len(unpaired_gen) + len(shifted) + len(outside)
    result.update(raw=result.get("score"), defects=defects, score=defect_score(defects, first),
                  unpaired_src=unpaired_src, unpaired_gen=unpaired_gen, shifted=shifted, outside_frame=outside,
                  shift_threshold=shift)
    return result


# --- region B --------------------------------------------------------------------------------

def _cells(g: dict) -> int:
    return len(calc.validate(g)) if g.get("kind") == "grid" else 0


def region_b(src: dict, gen: dict, axes: dict | None, axes_unresolved: str = "",
             first: float = DEFAULT_FIRST) -> dict:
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
    st = result["status"]
    if st == "aligned_scoped":
        defects = len(result["events"])
    elif st == "representation_changed":
        defects = max(1, _cells(sg), _cells(gg))
    elif st == "not_applicable":
        defects = 0
    else:                                   # partial, axis_correspondence_unresolved: cannot be judged
        defects = 1
        result["unjudged"] = True
        result.setdefault("reason", "grid unreadable or region cut off" if st == "partial" else "")
    result.update(raw=result.get("score"), defects=defects, score=defect_score(defects, first))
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


def label_statements(region_id: str, role: str, a: dict, start: int) -> list[dict]:
    """One true/false statement per unpaired label of a paired region A: the label is in its own
    image and nowhere inside the region of the other image. The two readers sometimes disagree on
    whether a title or caption belongs to the region; a refuted statement shows the label is in both."""
    out, n = [], start
    for side, key in (("src", "unpaired_src"), ("gen", "unpaired_gen")):
        own, other = ("source", "generated") if side == "src" else ("generated", "source")
        for i, t in enumerate(a.get(key, [])):
            text = (f"In region '{role}' (source image {region_id}), the {own} image shows the label text '{t}', "
                    f"and the {other} image does not show this text anywhere inside the region. Text of a "
                    f"neighbouring block cut off at the image edge does not count; differences in spacing or "
                    f"punctuation alone do not make it a different text.")
            out.append({"qid": f"q{n}", "region": region_id, "label": {"side": side, "index": i, "text": t},
                        "text": text})
            n += 1
    return out


def apply_label_verification(a: dict, answers: dict, stmts: list[dict], first: float = DEFAULT_FIRST) -> dict:
    """stmts: label_statements of this region. A refuted statement ("false": the label is in the other
    image too) is no defect and moves to found_other_side; a confirmed or unsettled one stays unpaired."""
    if not stmts:
        return a
    a = dict(a)
    by = {(s["label"]["side"], s["label"]["index"]): s for s in stmts}
    checks, found, keep = [], [], {"src": [], "gen": []}
    for side, key in (("src", "unpaired_src"), ("gen", "unpaired_gen")):
        for i, t in enumerate(a.get(key, [])):
            s = by.get((side, i))
            if s is None:
                keep[side].append(t)
                continue
            got = answers.get(s["qid"], "unknown")
            ans, ev = (got.get("answer", "unknown"), got.get("evidence", "")) if isinstance(got, dict) else (got, "")
            defect = ans != "false"
            checks.append({"qid": s["qid"], "side": side, "text": t, "answer": ans, "evidence": ev, "defect": defect})
            if defect:
                keep[side].append(t)
            else:
                found.append({"side": side, "text": t, "evidence": ev})
    a.update(unpaired_src=keep["src"], unpaired_gen=keep["gen"], found_other_side=found, label_checks=checks)
    a["defects"] = (len(a["unpaired_src"]) + len(a["unpaired_gen"]) + len(a.get("shifted", []))
                    + len(a.get("outside_frame", [])))
    a["score"] = defect_score(a["defects"], first)
    return a


def apply_verification(b: dict, answers: dict, qids: list[str], first: float = DEFAULT_FIRST) -> dict:
    """qids are the statements of b's events, in event order. A refuted event ("false") is not a
    defect; a confirmed or unsettled one ("true" / "unknown") stays. answers: qid -> "true"|"false"|
    "unknown" or {"answer", "evidence"}."""
    if not qids:
        return b
    b = dict(b)
    events, verdicts = [dict(e) for e in b.get("events", [])], {}
    for q, ev in zip(qids, events):
        a = answers.get(q, "unknown")
        ans, evidence = (a.get("answer", "unknown"), a.get("evidence", "")) if isinstance(a, dict) else (a, "")
        ev.update(qid=q, answer=ans, evidence=evidence, defect=ans != "false")
        verdicts[q] = ans
    b["events"], b["verification"] = events, verdicts
    b["defects"] = sum(1 for e in events if e.get("defect", True))
    b["score"] = defect_score(b["defects"], first)
    return b


# --- document --------------------------------------------------------------------------------

def _raw(rows: list[dict], key: str, wkey: str) -> float | None:
    """Weighted mean of the regions' continuous research scores (diagnostic only)."""
    scored = [r for r in rows if r.get(key) is not None and r.get(wkey)]
    sw = sum(r[wkey] for r in scored)
    return sum(r[key] * r[wkey] for r in scored) / sw if sw else None


def document(regions: list[dict], unmatched_src: list[dict], unmatched_gen: list[dict] = (),
             ambiguous_src: list[dict] = (), gen_unreadable: list = (), first: float = DEFAULT_FIRST) -> dict:
    """regions: paired rows {src, A, B, weight_A, weight_B} with A/B defects; unmatched_src /
    unmatched_gen: rows {src|gen, weight_A, weight_B}; ambiguous_src: source regions whose counterpart
    could not be decided; gen_unreadable: unreadable areas of the generated pages."""
    parts_A = [(r["src"], r["A"]["defects"]) for r in regions]
    parts_B = [(r["src"], r["B"]["defects"]) for r in regions]
    parts_A += [(r["src"], max(1, r["weight_A"] or 0)) for r in unmatched_src]
    parts_B += [(r["src"], r["weight_B"] or 0) for r in unmatched_src]
    parts_A += [(r["gen"], max(1, r["weight_A"] or 0)) for r in unmatched_gen]
    parts_B += [(r["gen"], r["weight_B"] or 0) for r in unmatched_gen]
    parts_A += [(r["src"], 1) for r in ambiguous_src]
    parts_B += [(r["src"], 1) for r in ambiguous_src]
    parts_A += [(f"unreadable p{u.get('page', '?')}", 1) for u in gen_unreadable]

    def comp(parts, key, wkey):
        n = sum(d for _, d in parts)
        worst = max(parts, key=lambda x: x[1]) if parts else None
        return {"defects": n, "score": defect_score(n, first),
                "raw": _raw([{"v": r[key].get("raw"), "w": r[wkey]} for r in regions], "v", "w"),
                "by_region": {k: d for k, d in parts if d},
                "worst_region": {"id": worst[0], "defects": worst[1]} if worst and worst[1] else None}

    A, B = comp(parts_A, "A", "weight_A"), comp(parts_B, "B", "weight_B")
    empty = not (regions or unmatched_src or unmatched_gen or ambiguous_src)
    status = "no_regions" if empty else ("fail" if A["defects"] + B["defects"] else "pass")
    return {"status": status, "defects": A["defects"] + B["defects"], "A": A, "B": B,
            "overall": summary({"A": A["defects"], "B": B["defects"]}, first)}


def weights(read: dict | None) -> tuple[int | None, int | None]:
    """(labels, cells) of a source region reading; None when unknown."""
    if read is None:
        return None, None
    g = read["grid"]
    cells = len(calc.validate(g)) if g.get("kind") == "grid" else (0 if g.get("kind") == "non_grid" else None)
    return len(read["labels"]), cells
