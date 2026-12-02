"""Compare source and candidate document regions using independent image readings."""

from __future__ import annotations

from collections import defaultdict
from itertools import combinations
from math import isfinite


def key(role):
    return " ".join(role.casefold().split())


def regions(read):
    if not isinstance(read.get("complete"), bool):
        raise ValueError("complete must be true or false")
    result = {}
    orders = set()
    for region in read["regions"]:
        rid, role = region["id"], region["role"]
        if not rid or not role.strip() or rid in result:
            raise ValueError("region IDs must be unique and roles nonempty")
        page, order = region["page"], region["order"]
        if type(page) is not int or page < 1 or type(order) is not int or order < 1:
            raise ValueError("page and order must be positive integers")
        if (page, order) in orders:
            raise ValueError("reading order must be unique within each page")
        orders.add((page, order))
        x0, y0, x1, y1 = region["box"]
        if not all(isfinite(x) for x in region["box"]) or not (
            0 <= x0 < x1 <= 1 and 0 <= y0 < y1 <= 1
        ):
            raise ValueError("region boxes must be normalized page rectangles")
        result[rid] = region
    for rid, r in result.items():
        seen = {rid}
        parent = r.get("parent")
        while parent is not None:
            if parent in seen or parent not in result:
                raise ValueError("parent must reference a valid acyclic hierarchy")
            seen.add(parent)
            parent = result[parent].get("parent")
        previous = r.get("continues_from")
        if previous is not None and (
            previous not in result or result[previous]["page"] >= r["page"]
        ):
            raise ValueError("continuation must reference a region on an earlier page")
    return result


def ancestor_roles(region, data):
    roles = []
    while region.get("parent") is not None:
        region = data[region["parent"]]
        roles.append(key(region["role"]))
    return tuple(reversed(roles))


def match_regions(source, candidate):
    grouped = [defaultdict(list), defaultdict(list)]
    for group, doc in zip(grouped, (source, candidate)):
        for rid, region in doc.items():
            group[key(region["role"])].append(rid)
    left, right = grouped
    pairs = {}
    for role in left.keys() & right.keys():
        a, b = left[role], right[role]
        if len(a) == len(b) == 1:
            pairs[a[0]] = b[0]
            continue
        occurrences = []
        for ids, doc in ((a, source), (b, candidate)):
            by_name = defaultdict(list)
            for rid in ids:
                name = key(doc[rid].get("occurrence", ""))
                if name:
                    by_name[name].append(rid)
            occurrences.append(by_name)
        ma, mb = occurrences
        for name in ma.keys() & mb.keys():
            if len(ma[name]) == len(mb[name]) == 1:
                pairs[ma[name][0]] = mb[name][0]
        a = [rid for rid in a if rid not in pairs]
        used = set(pairs.values())
        b = [rid for rid in b if rid not in used]
        signatures = []
        for ids, doc in ((a, source), (b, candidate)):
            group = defaultdict(list)
            for rid in ids:
                region = doc[rid]
                # Explicit occurrence names describe the section's role, not its position.
                occurrence = key(region.get("occurrence", ""))
                group[(ancestor_roles(region, doc), occurrence)].append(rid)
            signatures.append(group)
        ga, gb = signatures
        for sig in ga.keys() & gb.keys():
            if len(ga[sig]) == len(gb[sig]) == 1:
                pairs[ga[sig][0]] = gb[sig][0]
    return pairs


def signed(a, b):
    return int(a > b) - int(a < b)


def axis(a0, a1, b0, b1, gap=0.015):
    # Touching or nearly touching regions still form distinct rows/columns.
    if a1 <= b0 + gap and a0 + a1 < b0 + b1:
        return -1
    if b1 <= a0 + gap and b0 + b1 < a0 + a1:
        return 1
    return 0


def pair_relation(a, b):
    page = signed(a["page"], b["page"])
    reading = signed((a["page"], a["order"]), (b["page"], b["order"]))
    if page:
        return {"page": page, "reading_order": reading}
    ax, ay, ar, ab = a["box"]
    bx, by, br, bb = b["box"]
    return {
        "page": page,
        "reading_order": reading,
        "horizontal": axis(ax, ar, bx, br),
        "vertical": axis(ay, ab, by, bb),
    }


def ratio(correct, n):
    return {"correct": correct, "total": n, "score": correct / n if n else None}


def score_document_structure(source_read, candidate_read):
    source, candidate = regions(source_read), regions(candidate_read)
    pairs = match_regions(source, candidate)
    inverse = {v: k for k, v in pairs.items()}
    unmatched = sorted(source.keys() - pairs.keys())
    extra = sorted(candidate.keys() - inverse.keys())
    changes = []
    counts = defaultdict(lambda: [0, 0])

    def check(kind, a, b, ids):
        counts[kind][0] += a == b
        counts[kind][1] += 1
        if a != b:
            changes.append(
                {"kind": kind, "source_regions": list(ids), "source": a, "candidate": b}
            )

    unknown_links = 0
    for rid in sorted(pairs):
        left, right = source[rid], candidate[pairs[rid]]
        for kind, field in (("group", "parent"), ("continuation", "continues_from")):
            before, after = left.get(field), right.get(field)
            if before is None and after is None:
                continue
            if (before is not None and before not in pairs) or (
                after is not None and after not in inverse
            ):
                unknown_links += 1
                continue
            check(kind, before, inverse.get(after), (rid,))

    for i, j in combinations(sorted(pairs), 2):
        before = pair_relation(source[i], source[j])
        after = pair_relation(candidate[pairs[i]], candidate[pairs[j]])
        for attribute in before.keys() | after.keys():
            check(attribute, before.get(attribute), after.get(attribute), (i, j))

    pair_count = len(pairs) * (len(pairs) - 1) // 2
    complete = source_read["complete"] and candidate_read["complete"]
    coverage = ratio(len(pairs), len(source))
    agreement = ratio(
        sum(v[0] for v in counts.values()), sum(v[1] for v in counts.values())
    )
    status = (
        "insufficient_matches"
        if pair_count == 0
        else "partial"
        if not complete or unmatched or extra or unknown_links
        else "compared"
    )
    return {
        "status": status,
        "region_preservation": coverage,
        "candidate_region_coverage": ratio(len(pairs), len(candidate)),
        "relation_agreement": agreement,
        "relations": {k: ratio(*v) for k, v in sorted(counts.items())},
        "pair_coverage": ratio(pair_count, len(source) * (len(source) - 1) // 2),
        "unknown_links": unknown_links,
        "matches": dict(sorted(pairs.items())),
        "unmatched_source": unmatched,
        "unmatched_candidate": extra,
        "changes": sorted(changes, key=lambda r: (r["source_regions"], r["kind"])),
    }
