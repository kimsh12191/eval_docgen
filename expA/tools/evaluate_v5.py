"""Replay v5 field scores, then join independent render and layout diagnostics."""
from __future__ import annotations

import argparse
from itertools import combinations
from pathlib import Path
import json

from fidelity import aggregate, archived, controls, load, norm, ratio
from fidelity_v5 import fidelity, prepare, read_archive
from layout_v5 import anchors, layout_distance, removed_vertical_rules, table_blocks

ROOT = Path(__file__).resolve().parents[1]
PILOT = "overseas_remittance_application"
PILOT_ALIASES = {
    "applicant.name": "remitter.name", "applicant.english_name": "remitter.name_en",
    "applicant.id_no": "remitter.rrn", "applicant.tel_no": "remitter.phone",
    "applicant.address": "remitter.address", "applicant.company": "remitter.company",
    "beneficiary_bank.swift_bic": "beneficiary.swift", "beneficiary_bank.bank_name": "beneficiary.bank_name",
    "beneficiary_bank.branch_address": "beneficiary.bank_address",
    "beneficiary_bank.account_no": "beneficiary.account_no",
    "application.date": "date", "application.applicant_name": "signature",
    "bank_use.reference_no": "bank_use.ref_no", "bank_use.handling_branch": "bank_use.branch",
    "bank_use.exchange_rate": "bank_use.rate", "bank_use.remittance_fee": "bank_use.fee",
    "bank_use.cable_charge": "bank_use.cable_fee", "bank_use.total_krw": "bank_use.total",
    "bank_use.officer": "bank_use.clerk", "bank_use.approver": "bank_use.manager",
}
TABLE_FORMS = ("withholding_receipt", "overseas_remittance_application", "pay_stub")


def compact(r):
    return {k:v for k,v in r.items() if k not in {"details", "unmatched_candidate_indices"}}


def archive():
    natural, same_source, swap = [], [], []
    for d in sorted((ROOT / "data").iterdir()):
        directory = d / "reads_v2"
        if not directory.is_dir():
            continue
        r = read_archive(directory/"I_a.json")
        for p in sorted(directory.glob("gen_*.json")):
            c = read_archive(p)
            natural.append({"form": d.name, "case": p.stem, **compact(fidelity(r,c,d.name))})
            same_source.append(fidelity(archived(directory/"I_a.json"),c,d.name))
        s = fidelity(r, read_archive(directory/"swap.json"), d.name)
        keys = load(d/"truth.json")["keys"]
        changed = {keys[k]["tracer"] for k in load(d/"syn.json")["swap"]["swapped"]}
        bad = {norm(r["fields"][v["ref"]]["value"]) for v in s["details"] if v["relation"] == "wrong_value"}
        swap.append({"form":d.name,"changed":len(changed), "detected":len(changed & bad), **compact(s)})
    return natural, swap, aggregate(same_source)


def robust(r):
    def check(which):
        return [i for i, page in enumerate(r[which]["pages"],1) if page["page_overflow"]]
    defects = [v for v in r["legacy"]["fields"] if v["broken"]]
    bad = [v["key"] for v in defects]
    n = len(r["legacy"]["fields"])
    normal, stress = check("normal"), check("stress")
    return {"worst_normal_a4_ratio":max(p["height_ratio"] for p in r["normal"]["pages"])/1.414,
            "worst_stress_a4_ratio":max(p["height_ratio"] for p in r["stress"]["pages"])/1.414,
            "normal_overflow_pages":normal, "stress_overflow_pages":stress,
            "field_robustness":ratio(n-len(bad),n), "broken_fields":bad,
            "broken_field_count": len(defects),
            "clipped_field_count": sum("clip" in v.get("why", []) for v in defects),
            "field_defects": defects,
            "page_gate_pass":not (normal or stress)}


def pilot_annotations(snapshot, keys, aliases, manual, reference=False):
    observed = []
    seen_bank = False
    for row in sorted(snapshot["fields"],key=lambda x:(x["page"], x["box"][1])):
        name = aliases.get(row["id"],row["id"])
        if reference and name == "bank.name":
            name = "application.addressee_bank" if seen_bank else name
            seen_bank = True
        if name in keys and row["slot"]:
            observed.append({"field_id":name,"label":keys[name]["label"],
                             "state":row["state"],"value":row["value"]})
    app = {v["field_id"]:v for v in observed}
    verified = all(app.get(x["field_id"]) and app[x["field_id"]]["value"] == x["value"]
                   and app[x["field_id"]]["state"] == "filled" for x in manual["verified_tags"])
    return {"complete":True,"fields":observed+manual["additional_fields"]}, verified


def pilot(renders):
    data = renders[PILOT]
    keys = load(ROOT/"data"/PILOT/"truth.json")["keys"]
    keys["application.addressee_bank"] = {"label": "수신처(앞)"}
    manual = load(ROOT/"audits"/"remittance_v5.json")
    ref, verified_ref = pilot_annotations(data["I"]["normal"], keys, {}, manual, True)
    pilot_rows = {}
    layout = {}
    for name in ("opus_t1","opus_t2","opus_t3"):
        snapshot = data[name]["normal"]
        mapping = {row["id"]:PILOT_ALIASES.get(row["id"],row["id"]) for row in snapshot["fields"]}
        cand, verified = pilot_annotations(snapshot,keys,mapping,manual)
        f = fidelity(ref,cand,PILOT)
        scored = compact(f)
        eligible = (verified_ref and verified and f["joint_confirmed_fraction"]["score"] == 1
                    and robust(data[name])["page_gate_pass"]
                    and robust(data[name])["field_robustness"]["score"] == 1)
        pilot_rows[name] = {**scored,"visual_checklist_matches_dom":verified,"pilot_eligible":eligible}
        # The duplicate bank-name occurrence has a distinct verified role here.
        layout[name] = anchors(snapshot, {a:b for a,b in mapping.items() if b in keys})
    # Layout is for diagnosis only: our DOM-based pilot is not an independent image read.
    pairs = [{"pair":[a,b], **layout_distance(layout[a],layout[b])}
             for a,b in combinations(layout,2)]
    anchors_one = layout["opus_t1"]
    check = layout_distance(anchors_one,dict(anchors_one))
    eligible_names = [name for name,r in pilot_rows.items() if r["pilot_eligible"]]
    return {"source":"rendered-image review checklist plus independent semantic IDs and browser geometry",
            "reference_field_universe":"scoped checklist: 31 tagged fields, repeated addressee, 3 empty slots and 3 selectors",
            "fidelity":pilot_rows,"layout_provisional":pairs,"layout_identical":check,
            "layout_eligible_cases":eligible_names,
            "layout_quality_gated":[p for p in pairs if set(p["pair"]) <= set(eligible_names)] or None}


def tables(screens, renders, details=False):
    def imgs(f, key):
        return sorted(screens.glob(f"{f}_{key}_p*.png"))
    natural, control = [], []
    for form, data in renders.items():
        a = imgs(form,"I")
        for name in data:
            if name == "I":
                continue
            b = imgs(form,name)
            if not a or not b:
                continue
            t = table_blocks([str(p) for p in a],[str(p) for p in b])
            if name == "syn_merge1":
                expected = data["I"].get("expected_boundary")
                removed = removed_vertical_rules(a[0],b[0])
                matched = None if expected is None or removed is None else any(
                    abs((x0+x1)/2-expected[0]) <= 2 and
                    min(y1,expected[2])-max(y0,expected[1]) >= 0.5*(expected[2]-expected[1])
                    for x0,y0,x1,y1 in removed)
                control.append({"form":form,"case":name,**t,
                                "expected_vertical_boundary":expected,"removed_boundary_localized":matched,
                                "removed_vertical_rules":removed,
                                "identical_removed_vertical_rules":removed_vertical_rules(a[0],a[0])})
            else:
                # Full cell regions are available from table_blocks(); summarize natural runs here.
                natural.append({"form":form,"case":name,"G":t["G"],"S":t["S"],
                     "ref_blocks":len(t["blocks"]), "extra_blocks":t["extra_blocks"],
                     "changed_blocks":[{k:v for k,v in block.items() if k!="cell_regions"}
                                       for block in t["blocks"] if block["different"]],
                     "candidate_different_cells":sum(b["different"] for b in t.get("candidate_blocks",[]))})
                if details:
                    natural[-1].update(blocks=t["blocks"], candidate_blocks=t.get("candidate_blocks", []))
    return {"natural":natural,"single_merge_control":control}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--renders", type=Path)
    p.add_argument("--screens", type=Path)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--table-details", action="store_true")
    args = p.parse_args()
    natural, swap, same_source = archive()
    report = {"version":"v5","archive_natural_summary":aggregate(natural),
              "archive_swap_detection":ratio(sum(x["detected"] for x in swap),sum(x["changed"] for x in swap)),
              "archive_natural":natural,"archive_swap":swap,
              "same_v4_reference_universe":same_source,
              "truth_id_controls":controls(ROOT/"data")}
    if args.renders:
        r = load(args.renders)
        report["render_robustness"] = [
            {"form":form,"case":name,**robust(v)} for form,data in r.items()
            for name,v in data.items() if name.startswith(("opus_","sonnet_"))]
        report["remittance_pilot"] = pilot(r)
        if args.screens:
            report["table_diagnostics"] = tables(args.screens,r,args.table_details)
    # Keep large case records on one line each while retaining the top-level keys.
    def dump(value):
        return json.dumps(value, ensure_ascii=False, separators=(",",":"))
    def format_section(value, depth=1):
        pad = "  " * depth
        if isinstance(value, list) and value:
            return "[\n" + ",\n".join(pad + dump(v) for v in value) + "\n" + pad[:-2] + "]"
        if isinstance(value, dict) and value:
            return "{\n" + ",\n".join(pad + dump(k) + ": " + format_section(v,depth+1)
                                       for k,v in value.items()) + "\n" + pad[:-2] + "}"
        return dump(value)
    args.output.write_text(format_section(report)+"\n",
                           encoding="utf-8",newline="\n")


if __name__ == "__main__":
    main()
