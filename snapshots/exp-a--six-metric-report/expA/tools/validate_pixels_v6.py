"""Audit raster text at independently identified source-field slots; never match using values."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from itertools import combinations
import json
from pathlib import Path
import re

from PIL import Image, ImageDraw

from evaluate_v5 import PILOT, pilot, robust
from fidelity import load
from audit_aliases_v6 import named_aliases
from layout_v5 import anchors, layout_distance

ROOT = Path(__file__).resolve().parents[1]
TRACER = re.compile(r"Q\s*([0-9])\s*([0-9])\s*([0-9])(?!\d)", re.IGNORECASE)


def trace(text):
    return {"Q"+"".join(v) for v in TRACER.findall(text)}


def grouped(snapshot, aliases=None):
    result = defaultdict(list)
    for f in snapshot["fields"]:
        if f["slot"] and f["page"] >= 0:
            result[(aliases or {}).get(f["id"], f["id"])].append(f)
    return result


def page_box(snapshot, field, box):
    x,y,_,_ = snapshot["pages"][field["page"]]["box"]
    return [box[0]-round(x),box[1]-round(y),box[2]-round(x),box[3]-round(y)]


def read_field(book, form, case, snapshot, field):
    # Only the geometry of the normal render is used. stored DOM value/state
    # are deliberately not consulted; an unrecognized crop is unresolved.
    raw_boxes = field["text_boxes"]
    if not raw_boxes:
        return set()
    boxes = [page_box(snapshot,field,b) for b in raw_boxes]
    lines = book.get(f"{form}_{case}_p{field['page']+1}", [])
    seen = set()
    for line in lines:
        chosen = []
        for word in line:
            x0,y0,x1,y1 = word["box"]; area = max(1,(x1-x0)*(y1-y0))
            if any(max(0,min(x1,b[2]+2)-max(x0,b[0]-2))*max(0,min(y1,b[3]+2)-max(y0,b[1]-2))
                   >= 0.40*area for b in boxes):
                chosen.append(word["text"])
        seen.update(trace(" ".join(chosen)))
    crop_lines = book.get(f"atlas_{form}_{case}", [])
    if crop_lines:
        i = next(i for i,x in enumerate(snapshot["fields"]) if x is field)
        x,y = (i % 6)*220, (i // 6)*90
        for line in crop_lines:
            selected = [w["text"] for w in line if x <= (w["box"][0]+w["box"][2])/2 < x+220
                        and y <= (w["box"][1]+w["box"][3])/2 < y+90]
            seen.update(trace(" ".join(selected)))
    return seen


def classify(book, form, case, snapshot, fields, expected):
    if not fields:
        return "unmapped", []
    tokens = [read_field(book,form,case,snapshot,f) for f in fields]
    # Multiple visual occurrences of one semantic key are allowed only if
    # every readable occurrence agrees. Silent/invisible occurrences remain unverified.
    known = set().union(*tokens)
    if any(not t for t in tokens):
        return "unreadable", sorted(known)
    if known == {expected}:
        return "correct", sorted(known)
    if expected not in known and len(known) == 1:
        return "different", sorted(known)
    return "ambiguous", sorted(known)


def combine(states):
    tokens = sorted(set(v for _,ts in states for v in ts))
    outcomes = {x for x,_ in states}
    if len(tokens) > 1 or "ambiguous" in outcomes:
        return "ambiguous", tokens
    if "correct" in outcomes:
        return "correct", tokens
    if "different" in outcomes:
        return "different", tokens
    return states[0][0], tokens


def compare_natural(renders, books):
    rows = []
    for form, cases in renders.items():
        keys = load(ROOT/"data"/form/"truth.json")["keys"]
        for case, result in cases.items():
            if not case.startswith(("opus_","sonnet_")):
                continue
            pixels = result["normal"]
            candidates = grouped(pixels,named_aliases(form,case,[v["id"] for v in pixels["fields"]]))
            det = []
            for field,sp in keys.items():
                want=sp["tracer"]; states = [classify(book,form,case,pixels,candidates.get(field),want) for book in books]
                status,tokens=combine(states)
                det.append({"id":field,"expected":want,"observed":tokens,"status":status})
            globally = set()
            for book in books:
                for page in range(len(pixels["pages"])):
                    for line in book.get(f"{form}_{case}_p{page+1}",[]):
                        globally.update(trace(" ".join(w["text"] for w in line)))
            n = Counter(x["status"] for x in det)
            rows.append({"form":form,"case":case,"reference_traced_fields":len(keys),
                         "trace_tokens_seen_anywhere":len({x["tracer"] for x in keys.values()} & globally),
                         "confirmed_slot_traces":dict(n),"fields":det})
    return rows


def swap_cases(renders):
    out = []
    for form, cases in renders.items():
        if "syn_swap" not in cases:
            continue
        folder = ROOT/"data"/form
        keys = load(folder/"truth.json")["keys"]
        expected = {}
        for a,b in load(folder/"syn.json")["swap"]["pairs"]:
            expected[a] = keys[b]["tracer"]
            expected[b] = keys[a]["tracer"]
        out.extend({"form":form,"id":k,"reference":keys[k]["tracer"],"swap_truth":v} for k,v in sorted(expected.items()))
    return out


def crops(renders, screens, output):
    # Random-looking stable IDs; no expected value or field key is drawn.
    cases=swap_cases(renders)
    image=Image.new("RGB",(1000,1050),"white")
    draw=ImageDraw.Draw(image)
    for idx,c in enumerate(cases,1):
        x=((idx-1)%2)*500;y=((idx-1)//2)*105
        draw.text((x+6,y+4),f"{idx:02d}   SOURCE                         SWAP",fill="black")
        for col,case in enumerate(("I","syn_swap")):
            snap=renders[c["form"]][case]["normal"]
            fields=grouped(snap)[c["id"]]
            field=fields[0]
            png=screens/f"{c['form']}_{case}_p{field['page']+1}.png"
            boxes=[page_box(snap,field,b) for b in field["text_boxes"]]
            if not boxes:
                continue
            bounds=[min(b[0] for b in boxes)-10,min(b[1] for b in boxes)-8,
                    max(b[2] for b in boxes)+10,max(b[3] for b in boxes)+8]
            with Image.open(png) as page:
                im=page.crop(tuple(round(v) for v in bounds)).convert("RGB")
            im=im.resize((im.width*3,im.height*3),Image.Resampling.LANCZOS)
            im.thumbnail((228,77))
            image.paste(im,(x+6+col*240,y+23))
    image.save(output)


def field_atlas(renders, screens):
    for form, cases in renders.items():
        for case, run in cases.items():
            if not case.startswith(("opus_","sonnet_","syn_swap")) and case != "I":
                continue
            snap=run["normal"]
            height=90*((len(snap["fields"])+5)//6)
            if not height:
                continue
            atlas=Image.new("RGB",(1320,height),"white")
            by_page={}
            for i, field in enumerate(snap["fields"]):
                if not field["slot"] or field["page"]<0 or not field["text_boxes"]:
                    continue
                page_idx=field["page"]
                if page_idx not in by_page:
                    with Image.open(screens/f"{form}_{case}_p{page_idx+1}.png") as p:
                        by_page[page_idx]=p.convert("RGB")
                page=by_page[page_idx]
                boxes=[page_box(snap,field,b) for b in field["text_boxes"]]
                box=(min(b[0] for b in boxes)-1,min(b[1] for b in boxes)-1,
                     max(b[2] for b in boxes)+1,max(b[3] for b in boxes)+1)
                piece=page.crop(tuple(round(v) for v in box))
                piece=piece.resize((piece.width*4,piece.height*4),Image.Resampling.LANCZOS)
                piece.thumbnail((204,74))
                atlas.paste(piece,((i%6)*220+8,(i//6)*90+8))
            atlas.save(screens/f"atlas_{form}_{case}.png")


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--renders",type=Path,required=True)
    p.add_argument("--ocr",type=Path,nargs="*",default=[])
    p.add_argument("--screens",type=Path)
    p.add_argument("--swap-sheet",type=Path)
    p.add_argument("--field-atlas",action="store_true")
    p.add_argument("--output",type=Path)
    args=p.parse_args()
    renders=load(args.renders)
    if args.swap_sheet:
        crops(renders,args.screens,args.swap_sheet)
    if args.field_atlas:
        field_atlas(renders,args.screens)
    if not args.output:
        return
    books=[load(x) for x in args.ocr]
    if not books:
        p.error("--ocr is required with --output")
    natural=compare_natural(renders,books)
    review_data=load(ROOT/"audits"/"raster_adjudication_v6.json")
    manual={(f,c,k):f"Q{q:03d}" for f,c,k,q in review_data["unresolved_crop_readings"]}
    for case, readings in review_data["pay_atlas"].items():
        fields=renders["pay_stub"][case]["normal"]["fields"]
        if len(fields)!=len(readings):
            raise ValueError(f"Manual crop count does not match {case}")
        aliases=named_aliases("pay_stub",case,[a["id"] for a in fields])
        for a,q in zip(fields,readings):
            manual["pay_stub",case,aliases.get(a["id"],a["id"])]=f"Q{q:03d}"
    ref_defects={(x["form"],x["id"]) for x in review_data["reference_label_defects"]}
    scope27=Counter()
    for r in natural:
        post=Counter()
        for d in r["fields"]:
            f,c,k=r["form"],r["case"],d["id"]
            if (f,k) in ref_defects:
                state="reference_label_defect"
            elif (f,c,k) in manual:
                state="correct" if manual[f,c,k]==d["expected"] else "different"
            elif f==PILOT and c.startswith("sonnet") and k in {"bank_use.clerk","bank_use.manager"}:
                state="visually_missing_value" if c!="sonnet_t3" else "visually_missing_slot"
            else:
                state=d["status"]
            post[state]+=1
        r["after_visual_review"]=dict(post)
        if not (r["form"]==PILOT and r["case"].startswith("opus")):
            scope27.update(post)
        # Keep unexpected OCR readings and diagnostics; detailed unrecognized
        # fields are reproducible and need not be repeated in the Git report.
        r["different_or_ambiguous"]=[d for d in r.pop("fields") if d["status"] in {"different","ambiguous"}]
    swap=swap_cases(renders)
    manual_path=ROOT/"audits"/"swap_pixels_v6.json"
    manual=load(manual_path) if manual_path.exists() else {}
    for i,d in enumerate(swap,1):
        readings={}
        for case,expect in (("I",d["reference"]),("syn_swap",d["swap_truth"])):
            snap=renders[d["form"]][case]["normal"]
            rows=grouped(snap).get(d["id"])
            readings[case]=[classify(book,d["form"],case,snap,rows,expect) for book in books]
        d.update(crop=i,ocr=readings,manual_pixels=manual.get(str(i)))
        d["ocr_unambiguous_pair"] = all(combine(readings[k])[0]=="correct" for k in ("I","syn_swap"))
    changed={(x["form"],x["id"]) for x in swap}
    negatives=Counter()
    different_negatives=[]
    for form,cases in renders.items():
        if "syn_swap" not in cases:
            continue
        fields=load(ROOT/"data"/form/"truth.json")["keys"]
        snap=cases["syn_swap"]["normal"]
        by_id=grouped(snap)
        for k,spec in fields.items():
            if (form,k) in changed:
                continue
            status,tokens=combine([classify(book,form,"syn_swap",snap,by_id.get(k),spec["tracer"]) for book in books])
            negatives[status]+=1
            if status=="different":
                different_negatives.append({"form":form,"id":k,"expected":spec["tracer"],"observed":tokens})
    review=load(ROOT/"audits"/"remittance_sonnet_v6.json")
    n=len(load(ROOT/"audits"/"remittance_v5.json")["verified_tags"])+len(
          load(ROOT/"audits"/"remittance_v5.json")["additional_fields"])
    for row in review["cases"].values():
        found=n-len(row["missing_slots"])
        row["field_preservation"]=[found,n]
        row["relation_preservation"]=[found-len(row["wrong_state"]),found]
    gated=defaultdict(dict)
    prior=pilot(renders)["fidelity"]
    for r in natural:
        f,c=r["form"],r["case"]
        remittance_prior_visual = f==PILOT and prior.get(c,{}).get("pilot_eligible",False)
        if not remittance_prior_visual and r["after_visual_review"].get("correct") != r["reference_traced_fields"]:
            continue
        a=renders[f][c]
        rb=robust(a)
        if not rb["page_gate_pass"] or rb["field_robustness"]["score"] != 1:
            continue
        snap=a["normal"]
        ids=[v["id"] for v in snap["fields"]]
        aliases=named_aliases(f,c,ids)
        keys=load(ROOT/"data"/f/"truth.json")["keys"]
        mapping={k:aliases.get(k,k) for k in ids if aliases.get(k,k) in keys}
        gated[f][c]=anchors(snap,mapping)
    by_form={}
    for form in renders:
        group=gated[form]
        pairs=[{"pair":[a,b],**layout_distance(group[a],group[b])} for a,b in combinations(group,2)]
        scores=[p["score"] for p in pairs if p["score"] is not None]
        by_form[form]={"eligible":list(group),"pairs":pairs,
                      "mean":sum(scores)/len(scores) if scores else None}
    report={"scope":"Traced values only; blank fields and unrecognized/unaligned fields require manual review.",
            "natural":natural,"swaps":swap,
            "swap_unchanged_ocr":dict(negatives),"swap_unchanged_different":different_negatives,
            "remittance_visual_review":review,"remaining_27_after_visual_review":dict(scope27),
            "other_visual_evidence":review_data,
            "tracer_scoped_diversity":{"note":"Requires traced values and both robustness gates, but not all visual blank slots.",
                                       "forms":by_form}}
    args.output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")


if __name__=="__main__":
    main()
