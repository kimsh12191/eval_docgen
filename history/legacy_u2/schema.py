"""Shared JSON I/O and frozen reader schema validation. No metric calculations."""
import json
import math
from pathlib import Path

KINDS = ("fields", "tables", "regions")

def load(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))

def dump(obj, p):
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    Path(p).write_text(json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False)+"\n", encoding="utf-8")

def index(items):
    out = {}
    for item in items:
        k = item["id"]
        if not isinstance(k, str) or not k or k in out:
            raise ValueError("missing/duplicate ID: "+str(k))
        out[k] = item
    return out

def box(b):
    return (isinstance(b,list) and len(b)==4 and all(isinstance(x,(int,float)) and math.isfinite(x) for x in b)
            and 0<=b[0]<b[2]<=1 and 0<=b[1]<b[3]<=1)

def validate(d, reference=False):
    if d.get("schema_version") != 1:
        raise ValueError("schema_version must be 1")
    if reference and (not all(d["complete"].get(k) is True for k in KINDS) or any(d["unknown_ids"].get(k) for k in KINDS)):
        raise ValueError("reference must be frozen and complete")
    for k in KINDS:
        if type(d["complete"][k]) is not bool:
            raise ValueError("complete must contain booleans")
        if not isinstance(d["unknown_ids"][k],list) or any(not isinstance(x,str) for x in d["unknown_ids"][k]):
            raise ValueError("invalid unknown_ids")
        items = index(d[k])
        for x in items.values():
            if type(x["page"]) is not int or x["page"]<1 or not box(x["bbox"]):
                raise ValueError("bad page/bbox: "+x["id"])
            if k=="fields":
                s,v=x["state"],x["value"]
                if not ((s=="filled" and isinstance(v,str) and v.strip()) or (s=="empty" and v=="") or (s=="unreadable" and v is None)):
                    raise ValueError("bad field state/value: "+x["id"])
                if reference and s=="unreadable":
                    raise ValueError("reference unreadable: "+x["id"])
                if reference and type(x.get("required")) is not bool:
                    raise ValueError("reference required flag needed")
            if k=="tables":
                cells=index(x["cells"])
                occupied=set()
                for c in cells.values():
                    if any(type(c[z]) is not int or c[z] < (1 if z.endswith("span") else 0) for z in ("row","col","rowspan","colspan")):
                        raise ValueError("invalid cell span")
                    if not isinstance(c["headers"],list) or any(h not in cells or h==c["id"] for h in c["headers"]):
                        raise ValueError("invalid header link")
                    if c["rowspan"]*c["colspan"]>100000:
                        raise ValueError("excessive span")
                    positions={(r,j) for r in range(c["row"],c["row"]+c["rowspan"]) for j in range(c["col"],c["col"]+c["colspan"])}
                    if positions & occupied: raise ValueError("overlapping logical cells")
                    occupied |= positions
            if k=="regions":
                if type(x["order"]) is not int or x["order"]<1:
                    raise ValueError("invalid reading order")
                seen={x["id"]}; parent=x.get("parent")
                while parent is not None:
                    if parent not in items or parent in seen: raise ValueError("invalid parent chain")
                    seen.add(parent); parent=items[parent].get("parent")
                prev=x.get("continues_from")
                if prev is not None and (prev not in items or items[prev]["page"]>=x["page"]):
                    raise ValueError("invalid continuation")
        if k=="regions" and len({(x["page"],x["order"]) for x in items.values()})!=len(items):
            raise ValueError("duplicate page/order")
    region_ids=set(index(d["regions"]))
    if d["complete"]["regions"]:
        for k in ("fields","tables"):
            if any(x.get("region") not in region_ids for x in d[k]):
                raise ValueError("field/table has no valid region")
    return d
