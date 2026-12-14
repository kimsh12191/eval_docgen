"""Check each answer of the anchored M1 stages before it is used.

A malformed answer raises CheckError; the stage helper asks again (format_retries) and then gives
up on that call. Small reference errors inside an otherwise valid answer (an edge to an id that does
not exist, an answer about an unknown id) are dropped and logged instead.
"""
from __future__ import annotations

from ..common.anchored import as_list, box, once
from ..common.stages import CheckError

PREDICATES = ("belongs_to", "qualified_by", "paired_with", "record_schema")
ANSWERS = ("true", "false", "unknown")
FIELD_STATUS = ("present", "absent", "unsure")
HOLDS = ("yes", "no", "unsure")
RECORD_STATUS = ("valid", "invalid", "absent", "unknown")


def source_sections(ans) -> dict:
    """One source page divided into sections."""
    if not isinstance(ans, dict) or not isinstance(ans.get("sections"), list):
        raise CheckError("sections: 'sections' list missing")
    out = []
    for s in ans["sections"]:
        sid = s.get("id") if isinstance(s, dict) else None
        if not isinstance(sid, str) or not sid or "." in sid or "-" in sid:
            raise CheckError(f"sections: bad section id in {s!r}")
        out.append({"id": sid, "role": str(s.get("role") or ""), "evidence": str(s.get("evidence") or ""),
                    "bbox": box(s.get("bbox"), f"sections {sid}"), "continues": s.get("continues")})
    once([s["id"] for s in out], "section id")
    earlier = set()
    for s in out:                         # "continues" must name an earlier part on this page
        if s["continues"] not in earlier:
            s["continues"] = None
        earlier.add(s["id"])
    unreadable = as_list(ans, "unreadable", "sections")
    return {"complete": ans.get("complete") is True and not unreadable, "sections": out, "unreadable": unreadable}


def section_read(ans, external: set = frozenset()) -> dict:
    """One source section's reading: fields, groups, records, edges inside the section.
    external: ids of an earlier part of the same table that edges and records may point to."""
    if not isinstance(ans, dict):
        raise CheckError("section read: not an object")
    colls = {}
    for key in ("fields", "groups", "records"):
        items = []
        for x in as_list(ans, key, "section read"):
            if not (isinstance(x, dict) and isinstance(x.get("id"), str) and x["id"]):
                raise CheckError(f"section read: {key} item without id: {x!r}")
            items.append(x)
        colls[key] = items
    nodes = [x["id"] for k in ("fields", "groups", "records") for x in colls[k]]
    once(nodes, "section read node id")
    node_set, unknown = set(nodes) | set(external), list(as_list(ans, "unknown", "section read"))
    edges = []
    for e in as_list(ans, "schema_edges", "section read"):
        if not isinstance(e, dict):
            raise CheckError(f"section read: bad edge {e!r}")
        if e.get("source") in node_set and e.get("target") in node_set and e.get("predicate") in PREDICATES:
            edges.append({**e, "id": f"e{len(edges) + 1}"})
        else:
            unknown.append({"dropped_edge": e, "reason": "endpoint not in this section or unknown predicate"})
    audits = [{**a, "id": f"ia{k}"} for k, a in enumerate(as_list(ans, "instance_audit", "section read"), 1)
              if isinstance(a, dict)]
    return {"truncated": ans.get("truncated") is True, **colls, "schema_edges": edges,
            "instance_audit": audits, "unknown": unknown}


def cross_edges(ans, node_section: dict) -> dict:
    """Source relations between sections; node_section maps every full node id to its section."""
    if not isinstance(ans, dict):
        raise CheckError("cross-section: not an object")
    kept, dropped = [], []
    for e in as_list(ans, "schema_edges", "cross-section"):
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


def _status(x, allowed, default):
    v = str(x).strip().lower() if x is not None else default
    return v if v in allowed else default


def compare(ans, reading: dict, other_ids: set, other_records: set = frozenset()) -> dict:
    """One source section checked against its generated crop(s). Items the answer leaves out count
    as unsure (fields, relations) or unknown (records); never as present or absent."""
    if not isinstance(ans, dict):
        raise CheckError("compare: not an object")
    field_ids = {f["id"] for f in reading["fields"]}
    edge_ids = {e["id"] for e in reading["schema_edges"]}
    record_ids = {r["id"] for r in reading["records"]}
    listed = field_ids | {g["id"] for g in reading["groups"]} | record_ids
    dropped = []
    fields = {}
    for f in as_list(ans, "fields", "compare"):
        if not (isinstance(f, dict) and f.get("id") in field_ids):
            dropped.append({"field": f, "reason": "unknown id"})
            continue
        st = _status(f.get("status"), FIELD_STATUS, "unsure")
        seen = str(f.get("seen_label") or "").strip()
        if st == "present" and not seen:
            st = "unsure"                                   # "present" must name what it saw
        fields[f["id"]] = {"status": st, "seen_label": seen}
    for fid in field_ids - set(fields):
        fields[fid] = {"status": "unsure", "seen_label": "", "note": "not answered"}
    relations = {}
    for r in as_list(ans, "relations", "compare"):
        if isinstance(r, dict) and r.get("id") in edge_ids:
            relations[r["id"]] = _status(r.get("holds"), HOLDS, "unsure")
    for eid in edge_ids - set(relations):
        relations[eid] = "unsure"
    records = {}
    for r in as_list(ans, "records", "compare"):
        if isinstance(r, dict) and r.get("id") in record_ids:
            records[r["id"]] = {"status": _status(r.get("status"), RECORD_STATUS, "unknown"),
                                "constraint": str(r.get("constraint") or "")}
    for rid in record_ids - set(records):
        records[rid] = {"status": "unknown", "constraint": "not answered"}
    extra_fields = []
    for x in as_list(ans, "extra_fields", "compare"):
        if isinstance(x, dict) and str(x.get("label") or "").strip():
            same = x.get("same_as")
            extra_fields.append({"label": str(x["label"]).strip(), "type": str(x.get("type") or ""),
                                 "same_as": same if same in other_ids else None})
    extra_records = []
    for x in as_list(ans, "extra_records", "compare"):
        if not isinstance(x, dict):
            continue
        same = x.get("same_as") if x.get("same_as") in other_records else None
        extra_records.append({"content": str(x.get("content") or ""), "same_as": same,
                              # a moved row must be judged; a new row without a status is a normal addition
                              "status": _status(x.get("status"), ("valid", "invalid", "unknown"),
                                                "unknown" if same else "valid"),
                              "constraint": str(x.get("constraint") or "")})
    extra_relations = []
    for e in as_list(ans, "extra_relations", "compare"):
        if (isinstance(e, dict) and e.get("source") in listed and e.get("target") in listed
                and e.get("predicate") in PREDICATES):
            extra_relations.append({"source": e["source"], "predicate": e["predicate"], "target": e["target"]})
        else:
            dropped.append({"relation": e, "reason": "unknown id or predicate"})
    return {"fields": fields, "relations": relations, "records": records, "extra_records": extra_records,
            "extra_fields": extra_fields,
            "extra_relations": extra_relations, "dropped": dropped}


def extra_block(ans, source_ids: set) -> dict:
    if not isinstance(ans, dict):
        raise CheckError("extra block: not an object")
    out = []
    for x in as_list(ans, "fields", "extra block"):
        if isinstance(x, dict) and str(x.get("label") or "").strip():
            same = x.get("same_as")
            out.append({"label": str(x["label"]).strip(), "type": str(x.get("type") or ""),
                        "same_as": same if same in source_ids else None})
    return {"fields": out}


def cross_check(ans, ids: list[str]) -> dict:
    """Generated-document answers for source cross-section relations; missing ids are unsure."""
    if not isinstance(ans, dict):
        raise CheckError("cross check: not an object")
    got = {}
    for r in as_list(ans, "relations", "cross check"):
        if isinstance(r, dict) and r.get("id") in ids:
            got[r["id"]] = _status(r.get("holds"), HOLDS, "unsure")
    return {i: got.get(i, "unsure") for i in ids}


def _place(x) -> dict | None:
    """{"page": n >= 1, "bbox": 0-1000 box} or None; a malformed place is dropped, never an error."""
    if not isinstance(x, dict):
        return None
    page, b = x.get("page"), x.get("bbox")
    if not (isinstance(page, int) and not isinstance(page, bool) and page >= 1):
        return None
    if not (isinstance(b, list) and len(b) == 4 and all(isinstance(v, (int, float)) and not isinstance(v, bool)
                                                         for v in b)):
        return None
    x0, y0, x1, y1 = (min(1000.0, max(0.0, float(v))) for v in b)
    if x1 <= x0 or y1 <= y0:
        return None
    return {"page": page, "bbox": [x0, y0, x1, y1]}


def _where(a) -> dict | None:
    """The optional place of a verification answer: {"src": place|None, "gen": place|None} or None."""
    w = a.get("where") if isinstance(a, dict) else None
    if not isinstance(w, dict):
        return None
    got = {"src": _place(w.get("src")), "gen": _place(w.get("gen"))}
    return got if got["src"] or got["gen"] else None


def answers(ans, qids: list[str]) -> dict:
    """Verification answers: qid -> {"answer": true|false|unknown, "evidence": text, "where": place of
    the item in each document or None (optional; a malformed place is dropped, not an error)}. A proposition
    left unanswered, or answered with anything else, is a malformed answer (asked again, then an
    evaluation error); an explicit "unknown" is a valid answer and keeps the proposed defect."""
    got = ans.get("answers") if isinstance(ans, dict) else None
    if not isinstance(got, dict):
        raise CheckError("verification: 'answers' object missing")
    out, bad = {}, []
    for q in qids:
        a = got.get(q)
        ev = a.get("evidence") if isinstance(a, dict) else ""
        a = a.get("answer") if isinstance(a, dict) else a
        a = str(a).strip().lower() if a is not None else ""
        if a not in ANSWERS:
            bad.append(q)
            continue
        out[q] = {"answer": a, "evidence": str(ev or ""), "where": _where(got.get(q))}
    if bad:
        raise CheckError(f"verification: no true/false/unknown answer for {', '.join(bad[:5])}"
                         + (f" (+{len(bad) - 5})" if len(bad) > 5 else ""))
    return out
