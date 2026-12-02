"""Evaluate pre-registered hypotheses (docs/u2_design.md §4) on results_u2.json + reads."""
import json, statistics, sys
from pathlib import Path
sys.path.insert(0, "skills/docgen-eval/scripts"); sys.path.insert(0, "experiments/u2")
import metrics7 as M
from schema import index
B = Path("experiments/u2"); ROUND = int(sys.argv[1]) if len(sys.argv) > 1 else 1
R = json.load(open(B / ("results_u2.json" if ROUND == 1 else f"results_u2_r{ROUND}.json")))
key = json.load(open(B / "reads/key.json")); bkey = json.load(open(B / "reads/box_key.json"))
V = json.load  # noqa
EXP = {"copy": {}, "I": {}, "restyle": {}, "lightlines": {}, "format": {}, "shiftscale": {"M5": "same"},
       "swap": {"M2": "down", "M1": "same", "M7": "same"}, "slotdrop": {"M1": "down"},
       "hide": {"M2": "down", "M7": "down"}, "mislabel": {"M7": "down"}, "addcol": {"M4": "down"}, "split": {"M4": "down"},
       "reorder": {"M6": "down", "M5": "up"}, "gen_opus": {"M5": "up"}, "gen_sonnet": {"M5": "up"}}
NEUTRAL_ALL = {"copy", "I", "restyle", "lightlines", "format", "shiftscale", "mislabel"}
MET = ["M1", "M2", "M4", "M6", "M7", "M5"]

def expected(v, m):
    e = EXP.get(v, {})
    if m in e: return e[m]
    if v in NEUTRAL_ALL and not (v == "mislabel" and m == "M7"): return "same"
    if v in ("swap", "hide") and m in ("M4", "M6"): return "same"
    if v in ("addcol", "split") and m in ("M1", "M2", "M6", "M7"): return "same"
    if v == "reorder" and m in ("M1", "M2", "M4", "M7"): return "same"
    return None

def val(r, m):
    return r.get("M5_manifest") if m == "M5" else r.get(m)

def noise(mode, f):
    """skill noise floor per metric: 1 - mean over identical-image reads (I, copy, mislabel for M1-M6)."""
    rows = R[mode][f]; out = {}
    for m in MET:
        xs = [val(rows[v], m) for v in ("I", "copy", "mislabel") if v in rows and val(rows[v], m) is not None
              and not (v == "mislabel" and (m == "M7" or (m == "M5" and ROUND >= 2)))]
        if m == "M5": out[m] = max(xs) if xs else 0.0
        else: out[m] = 1 - min(xs) if xs else None
    return out

def judge(mode):
    cells = []
    for f, rows in R[mode].items():
        nz = noise(mode, f) if mode == "skill" else {m: 0.0 for m in MET}
        base = rows.get("copy", {})
        for v, r in rows.items():
            for m in MET:
                e = expected(v, m); x = val(r, m)
                if e is None: continue
                b = 0.0 if m == "M5" else val(base, m)
                if x is None or b is None:
                    cells.append((f, v, m, e, x, "na")); continue
                tol = 0.02 if mode == "oracle" else max(0.02, 2 * (nz[m] or 0))
                if e == "same": ok = abs(x - b) <= tol
                elif e == "down": ok = x < b - tol
                else: ok = x > b + max(tol, 0.05)
                cells.append((f, v, m, e, round(x, 3), ok))
    judged = [c for c in cells if c[5] != "na"]
    return {"n": len(judged), "correct": sum(c[5] is True for c in judged),
            "rate": sum(c[5] is True for c in judged) / len(judged),
            "na": len(cells) - len(judged), "wrong": [c for c in judged if c[5] is False],
            "by_metric": {m: f"{sum(c[5] is True for c in judged if c[2]==m)}/{sum(1 for c in judged if c[2]==m)}" for m in MET}}

out = {"H1_oracle": judge("oracle"), "S2_skill": judge("skill")}
def m4_edits(mode):
    res = {}
    for f, rows in R[mode].items():
        if rows.get("copy", {}).get("M4_edits") is None: continue
        nz = max(rows[v].get("M4_edits") or 0 for v in ("I", "copy", "mislabel") if v in rows)
        res[f] = {v: {"edits": rows[v]["M4_edits"], "flag": (rows[v]["M4_edits"] or 0) > 2 * nz + 1} for v in rows}
    return res
out["M4_edits_posthoc"] = {"oracle": m4_edits("oracle"), "skill": m4_edits("skill")}
out["S1_noise"] = {f: noise("skill", f) for f in R["skill"]}

# S3 priming: removed / hidden fields reported present with filled value
var = {f: json.load(open(B / f"forms/{f}/variants.json")) for f in ("pay", "ovs", "emp", "wth")}
pr = {}
for n, x in key.items():
    if x["variant"] not in ("slotdrop", "hide") or (ROUND == 1 and x.get("set") == "confirm"): continue
    d = json.load(open(B / f"reads/cand/{n}.json"))
    sref = json.load(open(B / f"reads/reference_{x['form']}.json"))
    if x["mode"] == "free":
        d = M.align_free(sref, d)
    if ROUND >= 2:
        d, _ = M.reconcile(sref, d)
    fs = index(d["fields"])
    gone = var[x["form"]][x["variant"]].get("removed") or var[x["form"]][x["variant"]].get("hidden")
    if x["variant"] == "slotdrop":
        false_present = [g for g in gone if g in fs]
    else:
        false_present = [g for g in gone if g in fs and fs[g]["state"] == "filled"]
    pr[f"{x['form']}/{x['variant']}/{x['mode']}"] = {"removed": len(gone), "reported_present": len(false_present), "ids": false_present}
out["S3_priming"] = pr

# S4 bbox error of VLM field boxes vs manifest
errs = {}
for n, x in key.items():
    if x["mode"] != "catalog" or (ROUND == 1 and x.get("set") == "confirm"): continue
    d = json.load(open(B / f"reads/cand/{n}.json"))
    man = {g["id"]: g for g in json.load(open(B / f"forms/{x['form']}/{x['variant']}.manifest.json"))["fields"]}
    e = [((M.center(f["bbox"])[0] - M.center(man[f["id"]]["bbox"])[0]) ** 2 + (M.center(f["bbox"])[1] - M.center(man[f["id"]]["bbox"])[1]) ** 2) ** .5
         for f in d["fields"] if f["id"] in man]
    errs.setdefault(x["form"], []).extend(e)
out["S4_bbox_center_error"] = {f: {"median": statistics.median(e), "p90": sorted(e)[int(.9 * len(e))], "n": len(e)} for f, e in errs.items()}

# S5 M7 per-field detection
s5 = {}
for f in tuple(R["skill"]):
    r = R["skill"][f]
    mis = {i for p in var[f]["mislabel"]["swapped_annotations"] for i in p}
    hid = set(var[f]["hide"]["hidden"])
    def failed(v):
        sb = [s for s, x in bkey.items() if x["form"] == f and x["variant"] == v][0]
        d = json.load(open(B / f"reads/box/{sb}.json")); d = d[0] if isinstance(d, list) else d
        boxes = {"boxes": [{"id": bkey[sb]["boxes"][str(b["n"])], "text": b.get("text", "")} for b in d["boxes"] if str(b["n"]) in bkey[sb]["boxes"]]}
        cand = [n for n, x in key.items() if x["form"] == f and x["variant"] == v and x["mode"] == "catalog"]
        rd = json.load(open(B / f"reads/cand/{cand[0]}.json")) if cand else None
        if rd is not None and ROUND >= 2:
            rd, _ = M.reconcile(json.load(open(B / f"reads/reference_{f}.json")), rd)
        return M.annotation(json.load(open(B / f"forms/{f}/{v}.manifest.json")), boxes, rd)["failed"]
    fm, fh = failed("mislabel"), failed("hide")
    fa = {v: failed(v) for v in ("copy", "swap", "format", "restyle", "I") if any(x["form"] == f and x["variant"] == v for x in bkey.values())}
    n_ann = sum(len([g for g in json.load(open(B / f"forms/{f}/{v}.manifest.json"))["fields"] if g["value"]]) for v in fa)
    s5[f] = {"mislabel_recall": f"{len(mis & set(fm))}/{len(mis)}", "mislabel_other_flags": sorted(set(fm) - mis),
             "hide_recall": f"{len(hid & set(fh))}/{len(hid)}", "hide_other_flags": sorted(set(fh) - hid),
             "false_alarms": f"{sum(len(x) for x in fa.values())}/{n_ann}", "fa_detail": {v: x for v, x in fa.items() if x}}
out["S5_M7"] = s5

# M3 per-field vs DOM clip truth
ct = json.load(open(B / "clip_truth.json")); m3 = {}
for f in ("pay", "ovs", "emp"):
    rb = R["robustness"][f]["skill"]
    m3[f] = {"truth_clipped_stress_clip": len(ct[f"{f}/stress_clip"]), "skill": rb, "oracle": R["robustness"][f]["oracle"]}
out["M3"] = m3
json.dump(out, open(B / ("analysis_u2.json" if ROUND == 1 else f"analysis_u2_r{ROUND}.json"), "w"), ensure_ascii=False, indent=1, default=str)
for k in ("H1_oracle", "S2_skill"):
    o = out[k]; print(k, f"{o['correct']}/{o['n']} = {o['rate']:.2f}", "na", o["na"], o["by_metric"])
    for w in o["wrong"]: print("   wrong", w)
print("S1", json.dumps(out["S1_noise"]))
print("S3", json.dumps(out["S3_priming"], ensure_ascii=False))
print("S4", json.dumps(out["S4_bbox_center_error"]))
print("S5", json.dumps(out["S5_M7"], ensure_ascii=False))
print("M3", json.dumps(out["M3"]))
for mode in ("oracle", "skill"):
    print("M4 edits", mode, {f: {v: x["edits"] for v, x in r.items() if x["flag"]} for f, r in out["M4_edits_posthoc"][mode].items()})
