"""Check each M3 stage answer before it is used (source page reading, generated page location). A malformed answer raises CheckError;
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


def locate(ans, ids: list[str]) -> dict:
    """Generated page: where the source blocks are on this page, and the extra blocks."""
    if not isinstance(ans, dict):
        raise CheckError("locate: not an object")
    known = set(ids)
    found, merged, unresolved, extra = [], [], [], []
    for f in _list(ans, "found", "locate"):
        if not (isinstance(f, dict) and f.get("id") in known):
            raise CheckError(f"locate: found entry with unknown id: {f!r}")
        found.append({"id": f["id"], "bbox": _box(f.get("bbox"), f"locate {f['id']}"), "clipped": f.get("clipped") is True})
    for m in _list(ans, "merged", "locate"):
        if not (isinstance(m, dict) and m.get("id") in known and m.get("with") in known and m["id"] != m["with"]):
            raise CheckError(f"locate: bad merged entry: {m!r}")
        merged.append({"id": m["id"], "with": m["with"]})
    for u in _list(ans, "unresolved", "locate"):
        if not (isinstance(u, dict) and u.get("id") in known):
            raise CheckError(f"locate: unresolved entry with unknown id: {u!r}")
        unresolved.append({"id": u["id"], "reason": str(u.get("reason", ""))})
    _once([x["id"] for x in found + merged + unresolved], "locate source block")
    for k, e in enumerate(_list(ans, "extra", "locate"), 1):
        if not isinstance(e, dict):
            raise CheckError(f"locate: bad extra entry: {e!r}")
        extra.append({"id": f"x{k}", "role": str(e.get("role") or ""), "evidence": str(e.get("evidence") or ""),
                      "bbox": _box(e.get("bbox"), f"locate extra {k}")})
    return {"found": found, "merged": merged, "unresolved": unresolved, "extra": extra}
