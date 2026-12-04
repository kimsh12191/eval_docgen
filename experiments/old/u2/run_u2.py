"""Score all u2 controls with metrics7 in two modes: oracle (DOM reads) and skill (blind VLM reads).
    python experiments/u2/run_u2.py   -> experiments/u2/results_u2.json
"""
import copy, json, sys
from pathlib import Path
sys.path.insert(0, "skills/docgen-eval/scripts"); sys.path.insert(0, "experiments/u2")
import metrics7 as M
sys.path.insert(0, "history/legacy_u2")
import legacy_u2_metrics as Legacy
from schema import validate
from oracle import oracle, oracle_boxes
B = Path("experiments/u2")
FORMS = ("pay", "ovs", "emp", "wth")
key = json.load(open(B / "reads/key.json")); bkey = json.load(open(B / "reads/box_key.json"))
man = lambda f, v: json.load(open(B / f"forms/{f}/{v}.manifest.json"))

def skill_reads(f):
    out = {}
    for n, x in key.items():
        if x["form"] != f: continue
        p = B / f"reads/cand/{n}.json"
        if not p.exists(): continue
        d = json.load(open(p))
        try: validate(d)
        except Exception as e: print("invalid", n, e); continue
        out[(x["variant"], x["mode"])] = d
    return out

def skill_boxes(f):
    out = {}
    for s, x in bkey.items():
        if x["form"] != f: continue
        p = B / f"reads/box/{s}.json"
        if not p.exists(): continue
        d = json.load(open(p)); d = d[0] if isinstance(d, list) else d
        out[x["variant"]] = {"boxes": [{"id": x["boxes"][str(b["n"])], "text": b.get("text", "")} for b in d["boxes"] if str(b["n"]) in x["boxes"]]}
    return out

ROUND = 1

def main_scores(ref, cand, f, v, boxes, mode, peer=None, peer_v="copy"):
    r = {}
    if ROUND >= 2:
        cand, log = M.reconcile(ref, cand); r["reconcile"] = log
        if peer is not None: peer, _ = M.reconcile(ref, peer)
    fp = M.field_preservation(ref, cand); rel = M.relation(ref, cand)
    r["M1"] = fp["score"]; r["M1_precision"] = fp["precision"]; r["M1_missing"] = len(fp["missing"])
    r["M2"] = rel.get("score"); r["M2_binding"] = len(rel.get("binding_errors") or []); r["M2_cats"] = rel.get("categories")
    t = Legacy.table_structure(ref, cand); r["M4"] = t["score"]; r["M4_edits"] = t.get("edits"); r["M4_worst"] = t.get("worst_table")
    d = Legacy.document_structure(ref, cand); r["M6"] = d["score"]; r["M6_order"] = d["parts"]["order"]
    r["M6_preserve"] = d["region_preservation"]; r["M6_maxshift"] = d["geometry"]["max_shift"]
    if v in boxes:
        a = M.annotation(man(f, v), boxes[v], cand); r["M7"] = a["score"]; r["M7_fail"] = a["categories"]
    if peer is not None:
        for src in ("manifest", "reader"):
            ma, mb = (man(f, peer_v), man(f, v)) if src == "manifest" else (None, None)
            kw = {}
            if ROUND >= 2 and src == "manifest":
                kw = {"annot_a": M.annotation(man(f, peer_v), boxes[peer_v], peer)["score"] if peer_v in boxes else None,
                      "annot_b": M.annotation(man(f, v), boxes[v], cand)["score"] if v in boxes else None}
            dv = M.diversity(ref, peer, cand, "x", "x", ma, mb, **kw)
            r[f"M5_{src}"] = dv["score"]; r[f"M5_{src}_status"] = dv["status"]
            if dv.get("components"): r[f"M5_{src}_comp"] = {k: round(x, 3) for k, x in dv["components"].items()}
            if src == "manifest" or True:
                ld = M.layout_distance(peer, cand, ma, mb)   # ungated, for diagnosis
                r[f"M5_{src}_ungated"] = ld["score"]
    return r

def robustness(f, boxes):
    conds = []
    for tpl in ("I", "clip"):
        if tpl in boxes and f"stress_{tpl}" in boxes:
            conds.append({"name": tpl, "res": M.robustness([{"name": "long_values", "baseline": (man(f, tpl), boxes[tpl]),
                                                         "stress": (man(f, f"stress_{tpl}"), boxes[f"stress_{tpl}"])}])})
    return {c["name"]: {"score": c["res"]["score"], "status": c["res"]["status"],
                        "baseline": c["res"]["conditions"][0]["baseline_ok_rate"], "broken": len(c["res"]["conditions"][0]["broken"])} for c in conds}

def run():
    res = {"oracle": {}, "skill": {}, "skill_free": {}, "robustness": {}}
    # round 1 = original three forms before the confirmation set existed (docs/u2_confirm_design.md)
    forms = FORMS if ROUND >= 2 else FORMS[:3]
    skip = {"stress_I", "stress_clip"} | (set() if ROUND >= 2 else {"rowinsert", "rowswap", "cellswap"})
    for f in forms:
        variants = sorted({p.name.split(".")[0] for p in (B / f"forms/{f}").glob("*.manifest.json")} - skip)
        # ---- oracle
        ref = oracle(f, "I"); ob = {v: oracle_boxes(f, v) for v in variants}
        reads = {v: oracle(f, "copy" if v == "mislabel" else v) for v in variants}
        res["oracle"][f] = {v: main_scores(ref, reads[v], f, v, ob, "oracle", peer=reads["copy"]) for v in variants}
        # ---- skill (catalog)
        sref = json.load(open(B / f"reads/reference_{f}.json")); sr = skill_reads(f); sb = skill_boxes(f)
        peer = sr.get(("copy", "catalog"))
        res["skill"][f] = {v: main_scores(sref, sr[(v, "catalog")], f, v, sb, "skill", peer=peer)
                           for v in variants if (v, "catalog") in sr}
        # ---- skill, free read + code alignment
        res["skill_free"][f] = {}
        for v in ("copy", "slotdrop", "hide"):
            if (v, "free") in sr:
                al = M.align_free(sref, sr[(v, "free")])
                if ROUND >= 2: al, _ = M.reconcile(sref, al)
                fp = M.field_preservation(sref, al); rel = M.relation(sref, al)
                res["skill_free"][f][v] = {"M1": fp["score"], "M1_missing": len(fp["missing"]), "extra": len(fp["extra"]),
                                           "M2": rel.get("score"), "M2_cats": rel.get("categories")}
        # ---- robustness (M3) from box reads; oracle boxes cannot see clipping
        res["robustness"][f] = {"skill": robustness(f, sb), "oracle": robustness(f, {v: oracle_boxes(f, v) for v in ("I", "clip", "stress_I", "stress_clip") if (B / f"forms/{f}/{v}.manifest.json").exists()})}
    json.dump(res, open(B / ("results_u2.json" if ROUND == 1 else f"results_u2_r{ROUND}.json"), "w"), ensure_ascii=False, indent=1, default=str)
    return res

if __name__ == "__main__":
    if len(sys.argv) > 1: ROUND = int(sys.argv[1])
    res = run()
    for mode in ("oracle", "skill"):
        print("=====", mode)
        for f, rows in res[mode].items():
            print("--", f)
            for v, r in rows.items():
                fmt = lambda x: "  -  " if x is None else f"{x:.3f}"
                print(f"{v:11s} M1 {fmt(r['M1'])} M2 {fmt(r['M2'])} b{r['M2_binding']:<2} M4 {fmt(r['M4'])} e{r['M4_edits']} M6 {fmt(r['M6'])} "
                      f"M7 {fmt(r.get('M7'))} M5m {fmt(r.get('M5_manifest'))}/{fmt(r.get('M5_manifest_ungated'))} M5r {fmt(r.get('M5_reader_ungated'))}")
    print(json.dumps(res["robustness"], indent=0)); print(json.dumps(res["skill_free"], ensure_ascii=False))
