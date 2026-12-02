"""Oracle reads from DOM (perfect reader): fields from the render manifest (hidden -> empty), tables from HTML,
regions from top-level page blocks. ID space is independent of the VLM catalog."""
import json, re
from pathlib import Path
from bs4 import BeautifulSoup
B = Path("experiments/u2")

def txt(e):
    return re.sub(r"\s+", " ", e.get_text(" ", strip=True))

def tables(html, block_of_field):
    s = BeautifulSoup(html, "html.parser")
    out = []
    for k, t in enumerate(x for x in s.find_all("table") if x.find_parent("table") is None):
        occ, cells, seen = {}, [], {}
        for r, tr in enumerate(x for x in t.find_all("tr") if x.find_parent("table") is t):
            c = 0
            for td in tr.find_all(["td", "th"], recursive=False):
                while (r, c) in occ: c += 1
                rs, cs = int(td.get("rowspan", 1) or 1), int(td.get("colspan", 1) or 1)
                f = td.select_one("[data-field]")
                base = "cell:" + f["data-field"] if f else ("t:" + txt(td)[:20] if txt(td) else None)
                cells.append({"_base": base, "_th": td.name == "th", "row": r, "col": c, "rowspan": rs, "colspan": cs, "_fields": [x["data-field"] for x in td.select("[data-field]")]})
                for i in range(r, r + rs):
                    for j in range(c, c + cs): occ[(i, j)] = len(cells) - 1
                c += cs
        # ids: base, blanks named after nearest named cell to the left / above
        for cel in cells:
            if cel["_base"] is None:
                left = next((cells[occ[(cel["row"], j)]]["_base"] for j in range(cel["col"] - 1, -1, -1) if (cel["row"], j) in occ and cells[occ[(cel["row"], j)]]["_base"]), None)
                up = next((cells[occ[(i, cel["col"])]]["_base"] for i in range(cel["row"] - 1, -1, -1) if (i, cel["col"]) in occ and cells[occ[(i, cel["col"])]]["_base"]), None)
                cel["_base"] = f"blank:{left}|{up}"
            n = seen.get(cel["_base"], 0) + 1; seen[cel["_base"]] = n
            cel["id"] = cel["_base"] + (f"#{n}" if n > 1 else "")
        for cel in cells:
            hs = []
            for i in range(cel["row"] - 1, -1, -1):
                h = cells[occ[(i, cel["col"])]] if (i, cel["col"]) in occ else None
                if h and h["_th"]: hs.append(h["id"]); break
            for j in range(cel["col"] - 1, -1, -1):
                h = cells[occ[(cel["row"], j)]] if (cel["row"], j) in occ else None
                if h and h["_th"]: hs.append(h["id"]); break
            cel["headers"] = [h for h in hs if h != cel["id"]]
        fields = [f for c in cells for f in c["_fields"]]
        tid = "tbl:" + (fields[0] if fields else (cells[0]["id"] if cells else str(k)))
        region = next((block_of_field.get(f) for f in fields if block_of_field.get(f)), None)
        out.append({"id": tid, "region": region, "fields": fields,
                    "cells": [{k2: v for k2, v in c.items() if not k2.startswith("_")} for c in cells]})
    return out

def fixbox(b):
    b = [min(1, max(0, v)) for v in b]
    if b[2] - b[0] < .004: b[0], b[2] = min(b[0], .995), min(b[0], .995) + .005
    if b[3] - b[1] < .004: b[1], b[3] = min(b[1], .995), min(b[1], .995) + .005
    return b

def oracle(form, variant):
    m = json.load(open(B / f"forms/{form}/{variant}.manifest.json"))
    html = (B / f"forms/{form}/{variant}.html").read_text(encoding="utf-8")
    regions, block_of = [], {}
    for o, b in enumerate(m["blocks"], 1):
        rid = "blk:" + (b["heading"].split("\n")[0][:20] if b["heading"] else (b["fields"][0] if b["fields"] else b["text"][:16].replace("\n", " ")))
        n = sum(1 for r in regions if r["id"] == rid or r["id"].startswith(rid + "#"))
        rid = rid + (f"#{n+1}" if n else "")
        kind = "title" if b["has_h1"] else "table" if b["has_table"] else "form" if b["fields"] else "text"
        regions.append({"id": rid, "role": rid, "page": b["page"], "order": o, "bbox": fixbox(b["bbox"]),
                        "kind": kind, "parent": None, "continues_from": None})
        for f in b["fields"]: block_of[f] = rid
    ids = [r["id"] for r in regions]; assert len(set(ids)) == len(ids), ids
    fields = []
    for f in m["fields"]:
        v = "" if f["declared_hidden"] else f["value"]
        bb = fixbox(f["bbox"])
        fields.append({"id": f["id"], "label": f["id"], "region": block_of.get(f["id"], ids[0]), "page": f["page"], "bbox": bb,
                       "state": "filled" if v else "empty", "value": v, "required": True})
    tb = tables(html, block_of)
    for t in tb:
        t["region"] = t["region"] or ids[0]; t["page"] = 1; t["bbox"] = [0.05, 0.05, 0.95, 0.95]; del t["fields"]
    return {"schema_version": 1, "complete": {k: True for k in ("fields", "tables", "regions")},
            "unknown_ids": {k: [] for k in ("fields", "tables", "regions")}, "fields": fields, "tables": tb, "regions": regions}

def oracle_boxes(form, variant):
    m = json.load(open(B / f"forms/{form}/{variant}.manifest.json"))
    return {"boxes": [{"id": f["id"], "text": "" if f["declared_hidden"] else f["value"]} for f in m["fields"]]}

if __name__ == "__main__":
    import sys
    sys.path.insert(0, "skills/docgen-eval/scripts"); from schema import validate
    for f in ("pay", "ovs", "emp"):
        for p in sorted((B / f"forms/{f}").glob("*.manifest.json")):
            v = p.name.split(".")[0]
            d = oracle(f, v); validate(d, v == "I")
            print(f, v, len(d["fields"]), [len(t["cells"]) for t in d["tables"]], len(d["regions"]))
