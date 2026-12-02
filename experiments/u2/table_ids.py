"""Assign deterministic cell IDs to catalog-free table reads (u2 round 3) and convert to reader schema tables."""
import re, sys
sys.path.insert(0, "skills/docgen-eval/scripts")
from metrics7 import fkey

def to_tables(read):
    out = []
    for k, t in enumerate(read["tables"]):
        cells = [dict(c) for c in t["cells"]]
        occ = {}
        for i, c in enumerate(cells):
            for r in range(c["row"], c["row"] + c.get("rowspan", 1)):
                for j in range(c["col"], c["col"] + c.get("colspan", 1)):
                    occ.setdefault((r, j), i)
        base = [("t:" + fkey(c.get("text", ""))[:24]) if fkey(c.get("text", "")) else None for c in cells]
        for i, c in enumerate(cells):
            if base[i] is None:
                left = next((base[occ[(c["row"], j)]] for j in range(c["col"] - 1, -1, -1) if (c["row"], j) in occ and base[occ[(c["row"], j)]]), None)
                up = next((base[occ[(r, c["col"])]] for r in range(c["row"] - 1, -1, -1) if (r, c["col"]) in occ and base[occ[(r, c["col"])]]), None)
                base[i] = f"blank:{left}|{up}"
        seen, ids = {}, []
        for b in base:
            seen[b] = seen.get(b, 0) + 1; ids.append(b + (f"#{seen[b]}" if seen[b] > 1 else ""))
        res = []
        for i, c in enumerate(cells):
            hs = []
            for r in range(c["row"] - 1, -1, -1):
                h = occ.get((r, c["col"]))
                if h is not None and cells[h].get("header"): hs.append(ids[h]); break
            for j in range(c["col"] - 1, -1, -1):
                h = occ.get((c["row"], j))
                if h is not None and cells[h].get("header"): hs.append(ids[h]); break
            res.append({"id": ids[i], "row": c["row"], "col": c["col"], "rowspan": c.get("rowspan", 1), "colspan": c.get("colspan", 1),
                        "headers": [h for h in hs if h != ids[i]]})
        out.append({"id": f"T{k}", "cells": res, "keys": {x["id"] for x in res}})
    return out

def match(ref_tables, cand_tables):
    """Rename candidate tables to the reference table with the largest cell-key Jaccard (greedy)."""
    pairs = sorted(((len(a["keys"] & b["keys"]) / max(1, len(a["keys"] | b["keys"])), i, j)
                    for i, a in enumerate(ref_tables) for j, b in enumerate(cand_tables)), reverse=True)
    used_i, used_j, ren = set(), set(), {}
    for s, i, j in pairs:
        if i in used_i or j in used_j or s < 0.2: continue
        ren[j] = ref_tables[i]["id"]; used_i.add(i); used_j.add(j)
    for j, b in enumerate(cand_tables):
        b["id"] = ren.get(j, f"extra:T{j}")
    return cand_tables

def as_doc(tables):
    return {"schema_version": 1, "complete": {"fields": True, "tables": True, "regions": True},
            "unknown_ids": {"fields": [], "tables": [], "regions": []}, "fields": [], "regions": [],
            "tables": [{"id": t["id"], "region": None, "page": 1, "bbox": [0, 0, 1, 1], "cells": t["cells"]} for t in tables]}
