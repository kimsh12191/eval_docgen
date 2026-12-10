"""Check each answer of the split M1 stages before it is used.

A malformed answer raises CheckError; the stage helper asks again (format_retries)
and then gives up on that call. Small reference errors inside an otherwise valid
answer (an edge to an id that does not exist) are dropped and logged instead.
"""
from __future__ import annotations

from ..common.stages import CheckError

PREDICATES = ("belongs_to", "qualified_by", "paired_with", "record_schema")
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


def _once(seq, what: str) -> None:
    seen = set()
    for x in seq:
        if x in seen:
            raise CheckError(f"{what}: {x!r} appears more than once")
        seen.add(x)


def _list(ans: dict, key: str, what: str) -> list:
    v = ans.get(key, [])
    if v is None:
        return []
    if not isinstance(v, list):
        raise CheckError(f"{what}: '{key}' must be a list")
    return v


def sections(ans, n_pages: int, need_scope: bool) -> dict:
    if not isinstance(ans, dict) or not isinstance(ans.get("sections"), list):
        raise CheckError("sections: 'sections' list missing")
    out = []
    for s in ans["sections"]:
        sid = s.get("id") if isinstance(s, dict) else None
        if not isinstance(sid, str) or not sid or "." in sid:
            raise CheckError(f"sections: bad section id in {s!r}")
        page = s.get("page")
        if not isinstance(page, int) or isinstance(page, bool) or not 1 <= page <= n_pages:
            raise CheckError(f"sections {sid}: page {page!r} not in 1..{n_pages}")
        out.append({"id": sid, "page": page, "role": str(s.get("role", "")),
                    "bbox": _box(s.get("bbox"), f"sections {sid}")})
    _once([s["id"] for s in out], "section id")
    scope = str(ans.get("scope", "")).strip()
    if need_scope and not scope:
        raise CheckError("sections: 'scope' missing")
    return {"complete": ans.get("complete") is True, "scope": scope,
            "exclusions": [str(x) for x in _list(ans, "exclusions", "sections")],
            "sections": out, "unreadable": _list(ans, "unreadable", "sections")}


def section_read(ans) -> dict:
    """One section's reading: fields, groups, records, edges inside the section, audits."""
    if not isinstance(ans, dict):
        raise CheckError("section read: not an object")
    colls = {}
    for key in ("fields", "groups", "records"):
        items = []
        for x in _list(ans, key, "section read"):
            if not (isinstance(x, dict) and isinstance(x.get("id"), str) and x["id"]):
                raise CheckError(f"section read: {key} item without id: {x!r}")
            items.append(x)
        colls[key] = items
    nodes = [x["id"] for k in ("fields", "groups", "records") for x in colls[k]]
    _once(nodes, "section read node id")
    node_set, unknown = set(nodes), list(_list(ans, "unknown", "section read"))
    edges = []
    for e in _list(ans, "schema_edges", "section read"):
        if not isinstance(e, dict):
            raise CheckError(f"section read: bad edge {e!r}")
        if e.get("source") in node_set and e.get("target") in node_set and e.get("predicate") in PREDICATES:
            edges.append({**e, "id": f"e{len(edges) + 1}"})
        else:
            unknown.append({"dropped_edge": e, "reason": "endpoint not in this section or unknown predicate"})
    audits = [{**a, "id": f"ia{k}"} for k, a in enumerate(_list(ans, "instance_audit", "section read"), 1)
              if isinstance(a, dict)]
    return {"truncated": ans.get("truncated") is True, **colls, "schema_edges": edges,
            "instance_audit": audits, "unknown": unknown}


def cross_edges(ans, node_section: dict) -> dict:
    """Relations between sections; node_section maps every full node id to its section."""
    if not isinstance(ans, dict):
        raise CheckError("cross-section: not an object")
    kept, dropped = [], []
    for e in _list(ans, "schema_edges", "cross-section"):
        if not isinstance(e, dict):
            raise CheckError(f"cross-section: bad edge {e!r}")
        s, t = node_section.get(e.get("source")), node_section.get(e.get("target"))
        if s is None or t is None or e.get("predicate") not in PREDICATES:
            dropped.append({"edge": e, "reason": "unknown id or predicate"})
        elif s == t:
            dropped.append({"edge": e, "reason": "both ends in one section (read there)"})
        else:
            kept.append({**e, "id": f"X{len(kept) + 1}"})
    return {"edges": kept, "dropped": dropped}


def pairing(ans, src_ids: list[str], gen_ids: list[str]) -> dict:
    if not isinstance(ans, dict) or not isinstance(ans.get("groups"), list):
        raise CheckError("pairing: 'groups' list missing")
    groups = []
    for g in ans["groups"]:
        if not (isinstance(g, dict) and isinstance(g.get("src"), list) and isinstance(g.get("gen"), list)
                and g["src"] and g["gen"]):
            raise CheckError(f"pairing: a group needs non-empty 'src' and 'gen' lists: {g!r}")
        groups.append({"src": [str(x) for x in g["src"]], "gen": [str(x) for x in g["gen"]],
                       "evidence": str(g.get("evidence", ""))})
    un_s = [str(x) for x in _list(ans, "unmatched_src", "pairing")]
    un_g = [str(x) for x in _list(ans, "unmatched_gen", "pairing")]
    for used, known, side in (([x for g in groups for x in g["src"]] + un_s, src_ids, "source"),
                              ([x for g in groups for x in g["gen"]] + un_g, gen_ids, "generated")):
        bad = sorted(set(used) - set(known))
        if bad:
            raise CheckError(f"pairing: unknown {side} section ids {bad}")
        _once(used, f"pairing {side} section")
        missing = sorted(set(known) - set(used))
        if missing:
            raise CheckError(f"pairing: {side} sections not placed anywhere {missing}")
    return {"groups": groups, "unmatched_src": un_s, "unmatched_gen": un_g}


def alignment(ans) -> dict:
    if not isinstance(ans, dict):
        raise CheckError("align: not an object")
    out = {k: [x for x in _list(ans, k, "align") if isinstance(x, dict)]
           for k in ("A_matches", "B_node_map", "ambiguous", "instance_checks")}
    for c in out["instance_checks"]:
        if not isinstance(c.get("id"), str):
            raise CheckError(f"align: instance check without id: {c!r}")
    _once([c["id"] for c in out["instance_checks"]], "align instance check id")
    out["notes"] = str(ans.get("notes", ""))
    return out


def answers(ans, qids: list[str]) -> dict:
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
