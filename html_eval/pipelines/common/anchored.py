"""Source-anchored location: the source fixes a list of blocks; each generated page says where they are.

Used by M1 (source sections) and M3 (source chunks). Each generated page is read once with the
source list (ids and identifying text, never source positions) and answers, per source id:
  found       the block is on this page as its own block (bbox, clipped)
  merged      its content is on this page inside another listed block ("with")
  unresolved  it is on this page but its boundary cannot be seen
  (absent)    not on this page: left out
plus "extra": blocks on this page that match no source id.

check_locate() checks one page answer; collect() gathers the answers of all pages.
"""
from __future__ import annotations

from .stages import CheckError


def _num(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def box(b, what: str) -> list:
    """A page-normalized 0-1000 bbox, clamped to the page; raises CheckError when unusable."""
    if not (isinstance(b, list) and len(b) == 4 and all(_num(v) for v in b)):
        raise CheckError(f"{what}: bbox must be four numbers")
    x0, y0, x1, y1 = (min(1000.0, max(0.0, float(v))) for v in b)
    if x1 <= x0 or y1 <= y0:
        raise CheckError(f"{what}: empty bbox {b}")
    return [x0, y0, x1, y1]


def once(seq, what: str) -> None:
    seen = set()
    for x in seq:
        if x in seen:
            raise CheckError(f"{what}: {x!r} appears more than once")
        seen.add(x)


def as_list(ans: dict, key: str, what: str) -> list:
    v = ans.get(key, [])
    if v is None:
        return []
    if not isinstance(v, list):
        raise CheckError(f"{what}: '{key}' must be a list")
    return v


def check_locate(ans, ids: list[str]) -> dict:
    """One generated page: where the source blocks are on this page, and the extra blocks."""
    if not isinstance(ans, dict):
        raise CheckError("locate: not an object")
    known = set(ids)
    found, merged, unresolved, extra = [], [], [], []
    for f in as_list(ans, "found", "locate"):
        if not (isinstance(f, dict) and f.get("id") in known):
            raise CheckError(f"locate: found entry with unknown id: {f!r}")
        found.append({"id": f["id"], "bbox": box(f.get("bbox"), f"locate {f['id']}"), "clipped": f.get("clipped") is True})
    for m in as_list(ans, "merged", "locate"):
        if not (isinstance(m, dict) and m.get("id") in known and m.get("with") in known and m["id"] != m["with"]):
            raise CheckError(f"locate: bad merged entry: {m!r}")
        merged.append({"id": m["id"], "with": m["with"]})
    for u in as_list(ans, "unresolved", "locate"):
        if not (isinstance(u, dict) and u.get("id") in known):
            raise CheckError(f"locate: unresolved entry with unknown id: {u!r}")
        unresolved.append({"id": u["id"], "reason": str(u.get("reason", ""))})
    once([x["id"] for x in found + merged + unresolved], "locate source block")
    for k, e in enumerate(as_list(ans, "extra", "locate"), 1):
        if not isinstance(e, dict):
            raise CheckError(f"locate: bad extra entry: {e!r}")
        extra.append({"id": f"x{k}", "role": str(e.get("role") or ""), "evidence": str(e.get("evidence") or ""),
                      "bbox": box(e.get("bbox"), f"locate extra {k}")})
    return {"found": found, "merged": merged, "unresolved": unresolved, "extra": extra}


def collect(located: dict[int, dict]) -> dict:
    """located: generated page -> check_locate() answer. Returns
    {"found": id -> [{page, bbox, clipped}, ...] in page order, "merged": id -> {page, with} (first),
     "unresolved": id -> {page, reason} (first), "extra": [{id: "p<page>.x<k>", page, role, evidence, bbox}]}."""
    found, merged, unres, extra = {}, {}, {}, []
    for page in sorted(located):
        ans = located[page]
        for f in ans["found"]:
            found.setdefault(f["id"], []).append({"page": page, "bbox": f["bbox"], "clipped": f["clipped"]})
        for m in ans["merged"]:
            merged.setdefault(m["id"], {"page": page, "with": m["with"]})
        for u in ans["unresolved"]:
            unres.setdefault(u["id"], {"page": page, "reason": u["reason"]})
        extra += [{**e, "id": f"p{page}.{e['id']}", "page": page} for e in ans["extra"]]
    return {"found": found, "merged": merged, "unresolved": unres, "extra": extra}
