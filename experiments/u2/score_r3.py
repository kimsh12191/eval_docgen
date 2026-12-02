"""Round 3: M4 with catalog-free table reads + deterministic cell IDs. Also the same pipeline on DOM (oracle)."""
import json, sys
from pathlib import Path
from bs4 import BeautifulSoup
sys.path.insert(0, "skills/docgen-eval/scripts"); sys.path.insert(0, "experiments/u2")
import metrics7 as M
sys.path.insert(0, "history/legacy_u2")
import legacy_u2_metrics as Legacy
from table_ids import to_tables, match, as_doc
B = Path("experiments/u2")

def dom_read(f, v):
    s = BeautifulSoup((B / f"forms/{f}/{v}.html").read_text(encoding="utf-8"), "html.parser")
    tabs = []
    for t in (x for x in s.find_all("table") if x.find_parent("table") is None):
        occ, cells = set(), []
        for r, tr in enumerate(x for x in t.find_all("tr") if x.find_parent("table") is t):
            c = 0
            for td in tr.find_all(["td", "th"], recursive=False):
                while (r, c) in occ: c += 1
                rs, cs = int(td.get("rowspan", 1) or 1), int(td.get("colspan", 1) or 1)
                cells.append({"row": r, "col": c, "rowspan": rs, "colspan": cs, "header": td.name == "th", "text": td.get_text(" ", strip=True)[:30]})
                occ |= {(i, j) for i in range(r, r + rs) for j in range(c, c + cs)}
                c += cs
        tabs.append({"cells": cells})
    return {"tables": tabs}

def score(get):
    out = {}
    S = {"pay": ["copy", "split", "addcol"], "ovs": ["copy", "split", "addcol", "format", "hide"], "wth": ["copy", "split"]}
    for f, vs in S.items():
        r = get(f, "I")
        if r is None: continue
        ref = to_tables(r); out[f] = {}
        for v in vs:
            c = get(f, v)
            if c is None: continue
            cand = match(ref, to_tables(c))
            t = Legacy.table_structure(as_doc(ref), as_doc(cand))
            out[f][v] = {"score": round(t["score"], 3) if t["score"] is not None else None, "edits": t["edits"]}
    return out

key = json.load(open(B / "reads/table_key.json")); inv = {(x["form"], x["variant"]): n for n, x in key.items()}
def vlm(f, v):
    p = B / f"reads/tables/{inv.get((f, v))}.json"
    return json.load(open(p)) if p.exists() else None
res = {"oracle_dom": score(dom_read), "skill_tables": score(vlm)}
json.dump(res, open(B / "results_r3_tables.json", "w"), indent=1)
for k, x in res.items(): print(k, json.dumps(x))
