"""Check each M3 stage answer before it is used. A malformed answer raises CheckError;
the stage helper asks again (m3_global.format_retries) and then gives up on that call."""
from __future__ import annotations

from ..common.stages import CheckError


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


def page(ans) -> dict:
    if not isinstance(ans, dict) or not isinstance(ans.get("regions"), list):
        raise CheckError("page: 'regions' list missing")
    regions = []
    for r in ans["regions"]:
        rid = r.get("id") if isinstance(r, dict) else None
        if not isinstance(rid, str) or not rid or "." in rid:
            raise CheckError(f"page: bad region id in {r!r}")
        parent = r.get("parent")
        regions.append({"id": rid, "role": str(r.get("role") or "").strip(),
                        "evidence": str(r.get("evidence") or "").strip(),
                        "parent": parent if isinstance(parent, str) and parent else None,
                        "bbox": _box(r.get("bbox"), f"page {rid}"),
                        "uncertain": r.get("uncertain") is True, "clipped": r.get("clipped") is True})
    _once([r["id"] for r in regions], "page region id")
    ids = {r["id"] for r in regions}
    for r in regions:
        if r["parent"] not in ids:
            r["parent"] = None
    unresolved = [u for u in _list(ans, "unresolved", "page") if isinstance(u, dict)]
    return {"complete": ans.get("complete") is True and not unresolved, "regions": regions, "unresolved": unresolved}


def _ids(x) -> list[str]:
    return [str(v) for v in x] if isinstance(x, list) else [str(x)]


def correspondence(ans, src_ids: list[str], gen_ids: list[str]) -> dict:
    if not isinstance(ans, dict) or not isinstance(ans.get("matches"), list):
        raise CheckError("correspondence: 'matches' list missing")
    matches = []
    for m in ans["matches"]:
        if not (isinstance(m, dict) and isinstance(m.get("src"), str) and isinstance(m.get("gen"), str)):
            raise CheckError(f"correspondence: a match needs one 'src' and one 'gen' id: {m!r}")
        matches.append({"src": m["src"], "gen": m["gen"], "evidence": str(m.get("evidence", ""))})
    amb = [{"src": _ids(a.get("src", [])), "gen": _ids(a.get("gen", [])), "reason": str(a.get("reason", ""))}
           for a in _list(ans, "ambiguous", "correspondence") if isinstance(a, dict)]
    un_s = _ids(_list(ans, "unmatched_src", "correspondence"))
    un_g = _ids(_list(ans, "unmatched_gen", "correspondence"))
    for used, known, side in (([m["src"] for m in matches] + un_s + [x for a in amb for x in a["src"]], src_ids, "source"),
                              ([m["gen"] for m in matches] + un_g + [x for a in amb for x in a["gen"]], gen_ids, "generated")):
        bad = sorted(set(used) - set(known))
        if bad:
            raise CheckError(f"correspondence: unknown {side} region ids {bad}")
        _once(used, f"correspondence {side} region")
        missing = sorted(set(known) - set(used))
        if missing:
            raise CheckError(f"correspondence: {side} regions not placed anywhere {missing}")
    return {"matches": matches, "unmatched_src": un_s, "unmatched_gen": un_g, "ambiguous": amb}
