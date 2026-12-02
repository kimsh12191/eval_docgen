"""Post-hoc diagnostic (not a verdict): how much of the v7 field-preservation failure comes from
free-form section/header strings? M0 = current matcher; M1 = ignore section; M2 = ignore section and
headers, pair repeated labels by reading order. No values are used for matching in any variant."""
import json, re, sys
from collections import defaultdict
from fidelity import key, norm
from fidelity_v5 import fidelity, prepare
from evaluate_v7 import labelled, load, TRACER
from known_groups_v7 import FORMS, ROOT

def strip(doc, section=True, headers=False):
    return {**doc, "fields": [{**r, **({"section": ""} if section else {}), **({"headers": []} if headers else {})}
                              for r in doc["fields"]]}

def m2(ref, cand, form):
    a, b = prepare(ref, form)["fields"], prepare(cand, form)["fields"]
    qa, qb = defaultdict(list), defaultdict(list)
    for i, r in enumerate(a): qa[key(r["label"])].append(i)
    for j, r in enumerate(b): qb[key(r["label"])].append(j)
    pairs = {i: j for k in qa for i, j in zip(qa[k], qb.get(k, []))}
    rel = {}
    for i, j in pairs.items():
        x, y = a[i], b[j]
        rel[i] = "unreadable" if "unreadable" in (x["state"], y["state"]) else (
            "correct" if x["state"] == y["state"] and norm(x.get("value", "")) == norm(y.get("value", "")) else "bad")
    judged = [v for v in rel.values() if v != "unreadable"]
    return len(pairs) / len(a), (sum(v == "correct" for v in judged) / len(judged) if judged else None), rel, a

reads = ROOT / "reads_v7"; k = load(reads / "key.json")
by = {(v["form"], v["variant"]): labelled(load(reads / f"{d}.json")) for d, v in k.items()}
out = {}
for form in FORMS:
    man = load(ROOT / "data" / form / "v7" / "manifest.json"); truth = load(ROOT / "data" / form / "truth.json")["keys"]
    ref = by[(form, "I_a")]
    for (f, n), c in sorted(by.items()):
        if f != form or n == "I_a": continue
        f0 = fidelity(ref, c, form)["confirmed_field_fraction"]["score"]
        f1 = fidelity(strip(ref), strip(c), form)["confirmed_field_fraction"]["score"]
        fp2, rp2, rel, a = m2(ref, c, form)
        spec = man["variants"].get(n, {}); ch = set(spec.get("blanked", [])) | set(spec.get("swapped", []))
        det = ""
        if ch:
            tr = {truth[x]["tracer"] for x in ch}
            hit = [rel[i] != "correct" for i, r in enumerate(a) if i in rel and set(TRACER.findall(norm(r.get("value", "")))) & tr]
            fa = [rel[i] == "bad" for i, r in enumerate(a) if i in rel and not set(TRACER.findall(norm(r.get("value", "")))) & tr]
            det = f" flagged {sum(hit)}/{len(hit)} fa {sum(fa)}/{len(fa)}"
        out[f"{form}/{n}"] = {"M0": f0, "M1": f1, "M2": fp2, "M2_RP": rp2, "F_true": spec.get("F_true")}
        print(f"{form[:14]:14s} {n:10s} FP M0 {f0:.2f} M1 {f1:.2f} M2 {fp2:.2f} | RP(M2) {rp2:.2f}"
              + (f" | F_true {spec['F_true']:.2f}" if "F_true" in spec else "") + det)
json.dump(out, open(ROOT / "results_v7_matching_diag.json", "w"), ensure_ascii=False, indent=1)
