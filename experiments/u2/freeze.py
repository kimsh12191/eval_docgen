"""Adjudicate stage-1 reference reads against the render manifest and freeze reference_<form>.json + catalog_<form>.json."""
import json, sys
from pathlib import Path
sys.path.insert(0, "skills/docgen-eval/scripts")
from schema import validate
from metrics7 import fkey, norm, center
B = Path("experiments/u2")
log = {}
for s in (sys.argv[1:] or ["pay", "ovs", "emp"]):
    r = json.load(open(B / f"reads/stage1/ref_{s}.json"))
    m = json.load(open(B / f"forms/{s}/I.manifest.json"))
    man = {f["id"]: f for f in m["fields"]}
    read = {f["id"]: f for f in r["fields"]}
    diffs = []
    out = []
    def region_of(b):
        c = center(b)
        hits = [g for g in r["regions"] if g["bbox"][0] <= c[0] <= g["bbox"][2] and g["bbox"][1] <= c[1] <= g["bbox"][3]]
        return min(hits, key=lambda g: (g["bbox"][2]-g["bbox"][0])*(g["bbox"][3]-g["bbox"][1]))["id"] if hits else r["regions"][0]["id"]
    for i, f in man.items():
        v = f["value"]
        x = read.get(i)
        if x is None:
            diffs.append((i, "not_read", v)); x = {"id": i, "label": i, "page": 1, "bbox": f["bbox"], "region": region_of(f["bbox"])}
        elif norm(x.get("value") or "") != norm(v):
            diffs.append((i, x.get("value"), v))
        x = dict(x, value=v if v else "", state="filled" if v else "empty", required=True)
        out.append(x)
    extras = [f["id"] for f in r["fields"] if f["id"] not in man]
    r["fields"] = out
    r["complete"] = {k: True for k in r["complete"]}; r["unknown_ids"] = {k: [] for k in r["unknown_ids"]}
    validate(r, True)
    json.dump(r, open(B / f"reads/reference_{s}.json", "w"), ensure_ascii=False, indent=1)
    cat = {"fields": [{"id": f["id"], "label": f["label"], "region": f["region"]} for f in out],
           "regions": [{"id": g["id"], "role": g.get("role"), "kind": g["kind"]} for g in r["regions"]],
           "tables": [{"id": t["id"], "region": t["region"], "cell_ids": [c["id"] for c in t["cells"]]} for t in r["tables"]]}
    json.dump(cat, open(B / f"reads/catalog_{s}.json", "w"), ensure_ascii=False, indent=1)
    exact = sum(1 for d in diffs if d[1] != "not_read" and fkey(d[1] or "") == fkey(d[2]))
    log[s] = {"fields": len(man), "value_diffs": len(diffs), "format_only": exact, "extras_dropped": extras, "diffs": diffs}
    print(s, len(man), "diffs", len(diffs), "format-only", exact, "extras", extras)
    for d in diffs: print("   ", d)
json.dump(log, open(B / ("reads/freeze_log.json" if len(sys.argv) < 2 else "reads/freeze_log_" + "_".join(sys.argv[1:]) + ".json"), "w"), ensure_ascii=False, indent=1)
