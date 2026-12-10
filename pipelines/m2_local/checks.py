"""Check each M2 stage answer before it is used.

A malformed answer raises CheckError, which the driver turns into an unknown
part of the result (never a guessed value). A malformed grid inside an
otherwise valid region reading only makes that grid unknown.
"""
from __future__ import annotations

from ..common.stages import CheckError  # noqa: F401 - the stage helper catches this
from . import calc

KINDS = ("table", "kv")
ANSWERS = ("true", "false", "unknown")


def _num(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def _box(b, what: str) -> list:
    if not (isinstance(b, list) and len(b) == 4 and all(_num(v) for v in b)):
        raise CheckError(f"{what}: bbox must be four numbers")
    x0, y0, x1, y1 = (min(1000.0, max(0.0, float(v))) for v in b)
    if x1 <= x0 or y1 <= y0:
        raise CheckError(f"{what}: empty bbox {b}")
    return [x0, y0, x1, y1]


def _ids_once(seq, what: str) -> None:
    seen = set()
    for x in seq:
        if x in seen:
            raise CheckError(f"{what}: {x!r} appears more than once")
        seen.add(x)


def layout(ans: dict, n_pages: int) -> dict:
    if not isinstance(ans, dict) or not isinstance(ans.get("regions"), list):
        raise CheckError("layout: 'regions' list missing")
    regions = []
    for r in ans["regions"]:
        rid = r.get("id") if isinstance(r, dict) else None
        if not isinstance(rid, str) or not rid:
            raise CheckError(f"layout: region without id: {r!r}")
        page = r.get("page")
        if not isinstance(page, int) or not 1 <= page <= n_pages:
            raise CheckError(f"layout {rid}: page {page!r} not in 1..{n_pages}")
        kind = r.get("kind")
        if kind not in KINDS:
            raise CheckError(f"layout {rid}: kind {kind!r} not in {KINDS}")
        regions.append({"id": rid, "page": page, "kind": kind, "role": str(r.get("role", "")),
                        "bbox": _box(r.get("bbox"), f"layout {rid}")})
    _ids_once([r["id"] for r in regions], "layout region id")
    return {"complete": ans.get("complete") is True, "regions": regions,
            "unreadable": ans.get("unreadable") if isinstance(ans.get("unreadable"), list) else []}


def region(ans: dict) -> dict:
    if not isinstance(ans, dict):
        raise CheckError("region: not an object")
    if not isinstance(ans.get("truncated"), bool):
        raise CheckError("region: 'truncated' must be true or false")
    frame = _box(ans.get("frame"), "region frame")
    labels = []
    for l in ans.get("labels") or []:
        if not (isinstance(l, dict) and isinstance(l.get("id"), str) and isinstance(l.get("text"), str)
                and isinstance(l.get("p"), list) and len(l["p"]) == 2 and all(_num(v) for v in l["p"])):
            raise CheckError(f"region: bad label {l!r}")
        labels.append({"id": l["id"], "text": l["text"], "p": [float(v) for v in l["p"]]})
    _ids_once([l["id"] for l in labels], "region label id")
    grid = ans.get("grid") if isinstance(ans.get("grid"), dict) else {"kind": "unknown", "reason": "grid missing"}
    if grid.get("kind") == "grid":
        try:
            calc.validate(grid)
            grid = {"kind": "grid", "grid": grid["grid"], "x_edges": grid["x_edges"], "y_edges": grid["y_edges"]}
        except (ValueError, TypeError, KeyError, IndexError) as e:
            grid = {"kind": "unknown", "reason": f"invalid grid reading: {e}"}
    elif grid.get("kind") == "non_grid":
        grid = {"kind": "non_grid"}
    else:
        grid = {"kind": "unknown", "reason": str(grid.get("reason", "not readable"))}
    return {"truncated": ans["truncated"], "frame": frame, "labels": labels, "grid": grid,
            "note": str(ans.get("note", ""))}


def pairing(ans: dict, src_ids: list[str], gen_ids: list[str]) -> dict:
    if not isinstance(ans, dict) or not isinstance(ans.get("pairs"), list):
        raise CheckError("pairing: 'pairs' list missing")
    pairs = [(p.get("src"), p.get("gen"), str(p.get("evidence", ""))) for p in ans["pairs"] if isinstance(p, dict)]
    amb = [a for a in ans.get("ambiguous") or [] if isinstance(a, dict)]
    amb_src = [x for a in amb for x in (a.get("src") if isinstance(a.get("src"), list) else [a.get("src")])]
    amb_gen = [x for a in amb for x in (a.get("gen") if isinstance(a.get("gen"), list) else [a.get("gen")])]
    used_src = [s for s, _, _ in pairs] + list(ans.get("unmatched_src") or []) + amb_src
    used_gen = [g for _, g, _ in pairs] + list(ans.get("unmatched_gen") or []) + amb_gen
    for used, known, side in ((used_src, src_ids, "source"), (used_gen, gen_ids, "generated")):
        unknown = sorted(set(map(str, used)) - set(known))
        if unknown:
            raise CheckError(f"pairing: unknown {side} region ids {unknown}")
        _ids_once(used, f"pairing {side} region")
        missing = sorted(set(known) - set(used))
        if missing:
            raise CheckError(f"pairing: {side} regions not placed anywhere {missing}")
    return {"pairs": [{"src": s, "gen": g, "evidence": e} for s, g, e in pairs],
            "unmatched_src": list(ans.get("unmatched_src") or []),
            "unmatched_gen": list(ans.get("unmatched_gen") or []),
            "ambiguous": [{"src": [x for x in (a.get("src") if isinstance(a.get("src"), list) else [a.get("src")])],
                           "gen": [x for x in (a.get("gen") if isinstance(a.get("gen"), list) else [a.get("gen")])],
                           "reason": str(a.get("reason", ""))} for a in amb]}


def _edge_pairs(pairs, n_ref: int, n_cand: int, axis: str) -> list[list[int]]:
    if not isinstance(pairs, list):
        raise CheckError(f"align: axes.{axis} must be a list of [source, generated] pairs")
    out = []
    for p in pairs:
        if not (isinstance(p, list) and len(p) == 2 and all(isinstance(v, int) and not isinstance(v, bool) for v in p)):
            raise CheckError(f"align: bad {axis} pair {p!r}")
        if not (0 <= p[0] < n_ref and 0 <= p[1] < n_cand):
            raise CheckError(f"align: {axis} pair {p} out of range ({n_ref} / {n_cand} edges)")
        out.append([p[0], p[1]])
    return out


def alignment(ans: dict, src_read: dict, gen_read: dict) -> dict:
    """Label pairs and grid edge pairs; axes become None (with a reason) when not usable."""
    if not isinstance(ans, dict):
        raise CheckError("align: not an object")
    src_labels = {l["id"] for l in src_read["labels"]}
    gen_labels = {l["id"] for l in gen_read["labels"]}
    labels = []
    for p in ans.get("labels") or []:
        if not (isinstance(p, list) and len(p) == 2 and p[0] in src_labels and p[1] in gen_labels):
            raise CheckError(f"align: bad label pair {p!r}")
        labels.append([p[0], p[1]])
    _ids_once([a for a, _ in labels], "align source label")
    _ids_once([b for _, b in labels], "align generated label")
    axes, reason = ans.get("axes"), str(ans.get("axes_unresolved", ""))
    sg, gg = src_read["grid"], gen_read["grid"]
    if axes is not None:
        if sg.get("kind") != "grid" or gg.get("kind") != "grid":
            axes, reason = None, reason or "one side is not a readable grid"
        elif not isinstance(axes, dict) or not str(axes.get("evidence", "")).strip():
            axes, reason = None, reason or "no evidence given for the boundary correspondence"
        else:
            axes = {"x": _edge_pairs(axes.get("x"), len(sg["x_edges"]), len(gg["x_edges"]), "x"),
                    "y": _edge_pairs(axes.get("y"), len(sg["y_edges"]), len(gg["y_edges"]), "y"),
                    "evidence": str(axes["evidence"])}
    return {"labels": labels, "axes": axes, "axes_unresolved": reason if axes is None else ""}


def answers(ans: dict, qids: list[str]) -> dict:
    """Verification answers; anything missing or not true/false/unknown counts as unknown."""
    got = ans.get("answers") if isinstance(ans, dict) else None
    got = got if isinstance(got, dict) else {}
    out = {}
    for q in qids:
        a = got.get(q)
        a = a.get("answer") if isinstance(a, dict) else a
        a = str(a).strip().lower() if a is not None else "unknown"
        out[q] = a if a in ANSWERS else "unknown"
    return out
