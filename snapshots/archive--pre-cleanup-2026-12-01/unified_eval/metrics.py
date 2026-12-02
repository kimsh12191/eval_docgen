"""Deterministic v1 metrics. Python stdlib only; input is adjudicated or independent reader JSON."""
import argparse
import json
import math
import statistics
import unicodedata
from itertools import combinations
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

def ratio(n,d):
    return n/d if d else None

def coverage(ok, bad, unknown):
    n=len(ok)+len(bad)+len(unknown)
    return {"score":ratio(len(ok),n) if not unknown else None,
            "lower":ratio(len(ok),n),"upper":ratio(len(ok)+len(unknown),n),
            "expected":n,"confirmed":len(ok),"failed":bad,"unknown":unknown}

def uncertain(doc,k,id):
    return id in doc["unknown_ids"][k] or not doc["complete"][k]

def norm(v):
    return " ".join(unicodedata.normalize("NFC",v).split())

def fidelity(ref, cand):
    a,b=index(ref["fields"]),index(cand["fields"])
    ok=[];bad=[];unk=[];rok=[];rbad=[];runk=[]
    for id,x in a.items():
        y=b.get(id)
        if id in cand["unknown_ids"]["fields"] or (y is None and uncertain(cand,"fields",id)):
            unk.append(id);runk.append(id)
        elif y is None:
            bad.append(id);rbad.append(id)
        else:
            ok.append(id)
            if y["state"]=="unreadable": runk.append(id)
            elif x["state"]==y["state"] and norm(x["value"])==norm(y["value"]): rok.append(id)
            else: rbad.append(id)
    f=coverage(ok,bad,unk);r=coverage(rok,rbad,runk)
    extra=sorted(b.keys()-a.keys())
    f.update(extra=extra, extra_rate=ratio(len(extra),len(b)), required_missing=[i for i in bad if a[i]["required"]])
    r["conditional_accuracy"]=ratio(len(rok),len(rok)+len([i for i in rbad if i in b]))
    return f,r

def f1(a,b):
    tp=len(a&b); fp=len(b-a); fn=len(a-b)
    return {"score":ratio(2*tp,2*tp+fp+fn),"tp":tp,"fp":fp,"fn":fn,
            "missing":[list(x) for x in sorted(a-b)],"extra":[list(x) for x in sorted(b-a)]}

def table_features(t):
    cells=t["cells"]; out={k:set() for k in ("cell","position","span","header")}
    for c in cells:
        id=c["id"]
        out["cell"].add((id,))
        out["position"].add((id,c["row"],c["col"]))
        out["span"].add((id,c["rowspan"],c["colspan"]))
        out["header"].update((id,h) for h in c["headers"])
    return out

def table_score(ref,cand):
    a,b=index(ref["tables"]),index(cand["tables"])
    if not a and not b and cand["complete"]["tables"]: return {"status":"not_applicable","score":None}
    details={}; known=[]
    for id in sorted(a.keys()|b.keys()):
        if id in cand["unknown_ids"]["tables"] or (id not in b and uncertain(cand,"tables",id)):
            details[id]={"status":"unknown","score":None};continue
        if id not in a or id not in b:
            details[id]={"status":"extra" if id not in a else "missing","score":0.0};known.append(0.0);continue
        x,y=table_features(a[id]),table_features(b[id])
        parts={k:f1(x[k],y[k]) for k in x}
        scores=[z["score"] for z in parts.values() if z["score"] is not None]
        s=statistics.mean(scores) if scores else None
        details[id]={"status":"compared","score":s,"parts":parts,"exact_match":all(x[k]==y[k] for k in x)}
        if s is not None: known.append(s)
    complete=cand["complete"]["tables"] and not cand["unknown_ids"]["tables"]
    return {"status":"compared" if complete else "partial","score":statistics.mean(known) if known and complete else None,
            "worst_table":min(known) if known else None,"tables":details}

def center(x):
    a,b,c,d=x["bbox"];return ((a+c)/2,(b+d)/2)

def rel(a,b):
    if a["page"]!=b["page"]:return "later_page" if a["page"]<b["page"] else "earlier_page"
    x,y=center(a);u,v=center(b)
    dx=u-x;dy=v-y
    if max(abs(dx),abs(dy))<0.025:return "overlap"
    return ("right" if dx>0 else "left") if abs(dx)>abs(dy) else ("below" if dy>0 else "above")

def region_features(doc):
    r=index(doc["regions"])
    edges={k:set() for k in ("adjacent","parent","continuation","spatial","kind")}
    ordered=sorted(r.values(),key=lambda x:(x["page"],x["order"]))
    # Only consecutive reading-order neighbors. No all-pairs constant relations.
    for x,y in zip(ordered,ordered[1:]):
        edges["adjacent"].add((x["id"],y["id"]))
        edges["spatial"].add((x["id"],y["id"],rel(x,y)))
    for id,x in r.items():
        if x.get("parent"):edges["parent"].add((id,x["parent"]))
        if x.get("continues_from"):edges["continuation"].add((id,x["continues_from"]))
        edges["kind"].add((id,x["kind"]))
    return edges

def document_score(ref,cand):
    a,b=index(ref["regions"]),index(cand["regions"])
    unknown=sorted(id for id in a if id in cand["unknown_ids"]["regions"] or (id not in b and uncertain(cand,"regions",id)))
    ok=sorted(a.keys()&b.keys()-set(unknown));bad=sorted(a.keys()-b.keys()-set(unknown))
    cov=coverage(ok,bad,unknown)
    x,y=region_features(ref),region_features(cand)
    parts={k:f1(x[k],y[k]) for k in x}
    vals=[z["score"] for z in parts.values() if z["score"] is not None]
    # Geometric fidelity is separate, not part of logical structure score.
    geom=[]
    for id in ok:
        p,q=a[id],b[id]
        geom.append(1.0 if p["page"]!=q["page"] else sum(abs(i-j) for i,j in zip(p["bbox"],q["bbox"]))/4)
    complete=cand["complete"]["regions"] and not cand["unknown_ids"]["regions"]
    return {"status":"compared" if complete else "partial","region_preservation":cov,
            "extra_regions":sorted(b.keys()-a.keys()),"score":statistics.mean(vals) if complete and vals else None,
            "relations":parts,"mean_bbox_delta":statistics.mean(geom) if geom else None}

def layout_part(a,b):
    a,b=index(a),index(b); shared=sorted(a.keys()&b.keys())
    if not shared:return None
    # Translation invariant per page; continuous movement, plus page changes and shape changes.
    offsets={}
    for page in {a[i]["page"] for i in shared}:
        ids=[i for i in shared if a[i]["page"]==b[i]["page"]==page]
        if ids:offsets[page]=tuple(statistics.median(center(b[i])[j]-center(a[i])[j] for i in ids) for j in (0,1))
    changes=[]
    for i in shared:
        x,y=a[i],b[i]
        if x["page"]!=y["page"]:changes.append(1.0);continue
        u,v=center(x);s,t=center(y);dx,dy=offsets[x["page"]]
        shift=min(1,math.hypot(s-u-dx,t-v-dy)/0.25)
        size=min(1,sum(abs((x["bbox"][j+2]-x["bbox"][j])-(y["bbox"][j+2]-y["bbox"][j])) for j in (0,1))/0.5)
        changes.append(max(shift,size))
    return {"mean":statistics.mean(changes),"max":max(changes),"coverage":len(shared)/max(len(a),len(b)),
            "count":len(shared)}

def diversity(ref,a,b, input_a,input_b):
    if not input_a or input_a!=input_b:return {"status":"different_or_missing_input","score":None}
    fa,ra=fidelity(ref,a);fb,rb=fidelity(ref,b)
    if any(x["score"]!=1 for x in (fa,ra,fb,rb)) or fa["extra"] or fb["extra"]:
        return {"status":"quality_gate_failed","score":None}
    if not all(d["complete"]["regions"] and not d["unknown_ids"]["regions"] for d in (a,b)):
        return {"status":"region_read_incomplete","score":None}
    if set(index(a["regions"])) != set(index(b["regions"])):
        return {"status":"region_identity_mismatch","score":None}
    # Compare per region so a large table does not dilute another small block.
    ids=sorted({x["region"] for x in a["fields"]+b["fields"]})
    blocks={id:layout_part([x for x in a["fields"] if x["region"]==id],[x for x in b["fields"] if x["region"]==id]) for id in ids}
    field=[v["mean"] for v in blocks.values() if v is not None]
    region=layout_part(a["regions"],b["regions"])
    x,y=region_features(a),region_features(b)
    diffs=[1-z["score"] for k in ("adjacent","spatial","kind") if (z:=f1(x[k],y[k]))["score"] is not None]
    components={"field":statistics.mean(field) if field else None,"block":region["mean"] if region else None,
                "document":statistics.mean(diffs) if diffs else None}
    vals=[v for v in components.values() if v is not None]
    return {"status":"compared" if vals else "insufficient","score":statistics.mean(vals) if vals else None,
            "components":components,"block_details":blocks,"region_layout":region,
            "weights":"equal provisional; calibrate on independent judgments"}

def robustness(audit):
    if audit is None:return {"status":"not_run","score":None}
    cases=audit["cases"]
    if not cases or len({x["id"] for x in cases})!=len(cases):raise ValueError("empty or duplicate stress cases")
    out=[];ok=0;unknown=0
    for c in cases:
        state=c["status"]
        if state not in ("pass","fail","unknown"):raise ValueError("invalid stress status")
        if state=="pass" and not c.get("evidence"):raise ValueError("pass requires evidence")
        ok+=state=="pass";unknown+=state=="unknown";out.append(c)
    return {"status":"partial" if unknown else "compared","score":None if unknown else ok/len(cases),
            "lower":ok/len(cases),"upper":(ok+unknown)/len(cases),"cases":out}

def score(ref,cand,audit=None):
    validate(ref,True);validate(cand)
    f,r=fidelity(ref,cand)
    return {"field_preservation":f,"relation_preservation":r,"robustness":robustness(audit),
            "table_structure":table_score(ref,cand),"document_structure":document_score(ref,cand)}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--reference",required=True);p.add_argument("--candidate",required=True)
    p.add_argument("--audit");p.add_argument("--peer");p.add_argument("--input-id");p.add_argument("--peer-input-id")
    p.add_argument("--output",required=True)
    a=p.parse_args();ref=load(a.reference);cand=load(a.candidate)
    result=score(ref,cand,load(a.audit) if a.audit else None)
    result["diversity"]={"status":"no_peer","score":None}
    if a.peer:
        peer=validate(load(a.peer))
        result["diversity"]=diversity(ref,cand,peer,a.input_id,a.peer_input_id)
    dump(result,a.output)

if __name__=="__main__":main()
