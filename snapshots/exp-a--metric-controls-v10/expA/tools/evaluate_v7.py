"""v7 known-groups: score the five metrics on controlled variants and apply the pre-registered checks.

    python expA/tools/evaluate_v7.py --reads <dir with docNN.json> --key <key.json> --output expA/results_v7.json

Criteria: docs/expA_v7_known_groups.md section 2 (fixed before measurement).
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

from evaluate_v5 import robust
from fidelity import norm
from fidelity_v5 import fidelity
from known_groups_v7 import FORMS, ROOT, TABLE_FORMS
from layout_v5 import anchors, layout_distance, table_blocks
import structure

structure.LINES = "v7"   # v7 결과 재현용 (v8 선 검출은 evaluate_v8.py)

TRACER = re.compile(r"Q\d{3}")


def load(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def labelled(doc):
    """Post-run amendment: a read with neither label nor heading cannot be matched by label; drop it on both sides."""
    keep = [r for r in doc["fields"] if (r.get("label") or "").strip() or any(h.strip() for h in r.get("headers", []))]
    return {**doc, "fields": keep, "dropped_unlabelled": len(doc["fields"]) - len(keep)}


def fidelity_part(reads, key):
    by = {(v["form"], v["variant"]): labelled(load(reads / f"{doc}.json")) for doc, v in key.items()}
    out = {}
    for form in FORMS:
        man = load(ROOT / "data" / form / "v7" / "manifest.json")
        truth = load(ROOT / "data" / form / "truth.json")["keys"]
        ref = by[(form, "I_a")]
        rows = {}
        for (f, name), cand in by.items():
            if f != form or name == "I_a":
                continue
            r = fidelity(ref, cand, form)
            row = {"FP": r["confirmed_field_fraction"], "RP": r["relation_preservation_on_judged_matches"],
                   "field_counts": r["field_counts"], "relation_counts": r["relation_counts"],
                   "ref_fields": len(ref["fields"]), "cand_fields": len(cand["fields"])}
            spec = man["variants"].get(name, {})
            changed = set(spec.get("blanked", [])) | set(spec.get("swapped", []))
            if changed:
                tracers = {truth[k]["tracer"] for k in changed}
                hit = miss = fa = clean = 0
                for d in r["details"]:
                    toks = set(TRACER.findall(norm(ref["fields"][d["ref"]].get("value", ""))))
                    bad = d["relation"] != "correct"
                    if toks & tracers:
                        hit += bad; miss += not bad
                    elif d["candidate"] is not None and d["relation"] != "unreadable":
                        clean += 1; fa += bad
                row["manipulated"] = {"tracers": len(tracers), "ref_fields_found": hit + miss,
                                      "flagged": hit, "false_alarm": fa, "clean_pairs": clean}
            if "F_true" in spec:
                row["F_true"] = spec["F_true"]
            rows[name] = row
        out[form] = rows
    return out


def robust_part():
    out = {}
    for form in FORMS:
        r = load(ROOT / "data" / form / "v7" / "render.json")
        out[form] = {name: robust(v) for name, v in r.items()}
    return out


def diversity_part():
    out = {}
    for form in FORMS:
        r = load(ROOT / "data" / form / "v7" / "render.json")
        ident = lambda snap: {f["id"]: f["id"] for f in snap["fields"]}
        a = anchors(r["I"]["normal"], ident(r["I"]["normal"]))
        out[form] = {name: layout_distance(a, anchors(v["normal"], ident(v["normal"])))
                     for name, v in r.items() if name != "I"}
    return out


def table_part():
    out = {}
    for form in TABLE_FORMS:
        img = ROOT / "data" / form / "v7" / "img"
        a = [str(p) for p in sorted(img.glob("I_p*.png"))]
        rows = {}
        for p in sorted(img.glob("*_p1.png")):
            name = p.stem[:-3]
            if name == "I":
                continue
            t = table_blocks(a, [str(x) for x in sorted(img.glob(f"{name}_p*.png"))])
            rows[name] = {"G": t["G"], "S": t["S"],
                          "different_cells": sum(b["different"] for b in t["blocks"]),
                          "extra_blocks": len(t["extra_blocks"])}
        out[form] = rows
    return out


def verdicts(F, R, D, T):
    v = {}
    s = lambda x: x["score"] if isinstance(x, dict) else x
    # Fidelity
    v["F-H1"] = {f: (s(F[f]["I_b"]["FP"]), s(F[f]["I_b"]["RP"])) for f in FORMS}
    v["F-H1"]["pass"] = all(fp >= .90 and rp >= .95 for fp, rp in (v["F-H1"][f] for f in FORMS))
    legit = [(f, n) for f in FORMS for n in ("restyle", "reorder", "kvsplit") if n in F[f]]
    v["F-H2"] = {f"{f}/{n}": (s(F[f][n]["FP"]), s(F[f][n]["RP"])) for f, n in legit}
    v["F-H2"]["pass"] = all(fp >= .90 and rp >= .90 for fp, rp in (v["F-H2"][f"{f}/{n}"] for f, n in legit))
    lower = close = 0
    h3 = {}
    for f in FORMS:
        fp = s(F[f]["slotdrop30"]["FP"]); ft = F[f]["slotdrop30"]["F_true"]
        hi = min(s(F[f][n]["FP"]) for n in ("restyle", "reorder", "kvsplit") if n in F[f])
        lower += fp < hi; close += abs(fp - ft) <= .15
        h3[f] = {"FP": fp, "F_true": ft, "legit_min": hi}
    v["F-H3"] = {**h3, "pass": lower == 4 and close >= 3}
    h4 = {f: s(F[f]["drop30"]["FP"]) for f in FORMS}
    v["F-H4"] = {**h4, "pass": sum(x >= .85 for x in h4.values()) >= 3}
    m = [F[f][n]["manipulated"] for f in FORMS for n in ("drop30", "swap")]
    found = sum(x["ref_fields_found"] for x in m); flagged = sum(x["flagged"] for x in m)
    fa = sum(x["false_alarm"] for x in m); clean = sum(x["clean_pairs"] for x in m)
    v["F-H5"] = {"flagged": f"{flagged}/{found}", "false_alarm": f"{fa}/{clean}",
                 "per_case": {f"{f}/{n}": F[f][n]["manipulated"] for f in FORMS for n in ("drop30", "swap")},
                 "pass": found > 0 and flagged / found >= .75 and fa / max(clean, 1) <= .10}
    h6 = {f: s(F[f]["swap"]["FP"]) for f in FORMS}
    v["F-H6"] = {**h6, "pass": sum(x >= .90 for x in h6.values()) >= 3}
    # Robustness
    fr = lambda f, n: R[f][n]["field_robustness"]["score"]
    h1 = {f"{f}/{n}": (fr(f, n), R[f][n]["page_gate_pass"]) for f in FORMS for n in ("copy", "restyle", "watermark")}
    v["R-H1"] = {**h1, "pass": all(abs(fr(f, n) - fr(f, "I")) <= .02 and R[f][n]["page_gate_pass"] == R[f]["I"]["page_gate_pass"]
                                   for f in FORMS for n in ("copy", "restyle", "watermark"))}
    v["R-H2"] = {**{f: (fr(f, "I"), fr(f, "clip")) for f in FORMS},
                 "pass": all(fr(f, "I") - fr(f, "clip") >= .10 for f in FORMS)}
    v["R-H3"] = {**{f: R[f]["pageover"]["normal_overflow_pages"] for f in FORMS},
                 "pass": all(R[f]["pageover"]["normal_overflow_pages"] for f in FORMS)}
    # Diversity
    low = ("copy", "restyle", "watermark", "drop30", "swap")
    d = lambda f, n: D[f][n]["score"]
    v["D-H1"] = {**{f"{f}/{n}": d(f, n) for f in FORMS for n in low},
                 "pass": all(d(f, n) is not None and d(f, n) <= .10 for f in FORMS for n in low)}
    ks = [f for f in FORMS if "kvsplit" in D[f]]
    v["D-H2"] = {**{f"{f}/reorder": d(f, "reorder") for f in FORMS}, **{f"{f}/kvsplit": d(f, "kvsplit") for f in ks},
                 "pass": all(d(f, "reorder") >= .30 for f in FORMS) and all(d(f, "kvsplit") >= .10 for f in ks)}
    v["D-H3"] = {**{f: (max(d(f, n) for n in low), d(f, "reorder")) for f in FORMS},
                 "pass": all(max(d(f, n) for n in low) < d(f, "reorder") for f in FORMS)}
    # Table structure
    g = lambda f, n: T[f][n]["G"]
    high = ("copy", "restyle", "watermark", "drop30", "swap")
    v["T-H1"] = {**{f"{f}/{n}": g(f, n) for f in TABLE_FORMS for n in high},
                 "pass": all(g(f, n) is not None and g(f, n) >= .95 for f in TABLE_FORMS for n in high)}
    v["T-H2"] = {**{f: g(f, "lightlines") for f in TABLE_FORMS},
                 "pass": all(g(f, "lightlines") is not None and g(f, "lightlines") >= .95 for f in TABLE_FORMS)}
    h3 = {}
    ok = True
    for f in TABLE_FORMS:
        hi = min(g(f, n) for n in high)
        for n in ("addcol", "droptable", "kvsplit", "slotdrop30"):
            if n in T[f]:
                h3[f"{f}/{n}"] = (g(f, n), hi)
                ok &= g(f, n) is not None and g(f, n) < hi
    v["T-H3"] = {**h3, "pass": ok}
    mono = {f: [g(f, f"merge{k}") for k in (1, 3, 6)] for f in TABLE_FORMS}
    v["T-H4"] = {**mono, "pass": sum(a < 1 and a > b > c for a, b, c in mono.values()) >= 2}
    v["T-exploratory-reorder"] = {f: g(f, "reorder") for f in TABLE_FORMS}
    return v


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--reads", type=Path, required=True)
    p.add_argument("--key", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    F = fidelity_part(a.reads, load(a.key))
    R, D, T = robust_part(), diversity_part(), table_part()
    V = verdicts(F, R, D, T)
    for k, x in V.items():
        print(f"{k:22s} {'PASS' if x.get('pass') else ('-' if 'pass' not in x else 'FAIL')}  "
              + json.dumps({i: j for i, j in x.items() if i not in ('pass', 'per_case')}, ensure_ascii=False, default=str)[:600])
    a.output.write_text(json.dumps({"verdicts": V, "fidelity": F, "robustness": R, "diversity": D, "table": T},
                                   ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
