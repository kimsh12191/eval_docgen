"""Stages for ONE pair (resumable): layout -> crops -> region reads -> pairing -> alignment
-> calculation -> verification -> document score.

run_dir/run.json holds {"src_images", "cand_images", "seed"} (written by the runner).
Call folders under run_dir:
  L_src_p<n>, L_gen_p<n>        layout of each page (one image per call)
  R_src_<id>, R_gen_<id>        region reading of each crop (crops in crops/src, crops/gen)
  P_pair                        region correspondence
  A_<src id>__<gen id>          within-region labels and boundary pairs
  V_<src id>_<k>                confirmation of one region's structural events and unpaired labels
                                (its two crops, at most m2_local.verify_batch statements per call)
  P_pair gets the region list as text only (no page images).
Independent calls of one stage are sent in parallel (common/stages.py) and all
requested before stopping, so the subagent relay stops once per stage. An answer
that fails its check is asked again up to m2_local.format_retries times (rejected
answers are kept as response.rejected<N>.txt). A call whose answer stays unusable (region reading,
alignment, verification) is an evaluation error: the pair gets no score and is run again. What the
model could not settle from the document itself counts as a defect (score.py).
Output: run_dir/m2.json and run_dir/trace.json.
"""
from __future__ import annotations

import json
from pathlib import Path

from ..common import crops
from ..common.config import ensure
from ..common.scoring import POLICY, first_of
from ..common.stages import answer_many as _answer_many
from . import calc, checks
from . import prompts as pr
from . import score as S


def run(run_dir: Path, cfg) -> dict:
    cfg = ensure(cfg)
    opt = cfg["m2_local"]
    retries = opt["format_retries"]
    inputs = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    pages = {"src": inputs["src_images"], "gen": inputs["cand_images"]}

    # 1. layout of each page (region ids are page-qualified: p1-R2)
    got, layout_errors = _answer_many(
        {(side, n): (run_dir / f"L_{side}_p{n}", pr.layout(n, len(pages[side])), [img],
                     lambda a, n=n: checks.layout(a, n))
         for side in ("src", "gen") for n, img in enumerate(pages[side], 1)}, cfg, retries)
    if layout_errors:
        raise checks.CheckError(f"layout not usable: {layout_errors}")
    layouts = {side: {"complete": all(got[(sd, n)]["complete"] for (sd, n) in got if sd == side),
                      "regions": [r for (sd, n) in sorted(got) if sd == side for r in got[(sd, n)]["regions"]],
                      "unreadable": [{**u, "page": n} for (sd, n) in sorted(got) if sd == side
                                     for u in got[(sd, n)]["unreadable"] if isinstance(u, dict)]}
               for side in ("src", "gen")}

    # 2. crops and region readings
    crop_paths: dict[str, dict[str, str]] = {"src": {}, "gen": {}}
    jobs = {}
    for side in ("src", "gen"):
        for r in layouts[side]["regions"]:
            png = run_dir / "crops" / side / f"{r['id']}.png"
            crops.crop(pages[side][r["page"] - 1], r["bbox"], png, opt["crop_margin"], opt["crop_min_width"],
                       opt["crop_max_scale"])
            crop_paths[side][r["id"]] = str(png)
            jobs[(side, r["id"])] = (run_dir / f"R_{side}_{r['id']}", pr.region(r["role"], r["kind"]), [str(png)],
                                     checks.region)
    reads_flat, read_errors = _answer_many(jobs, cfg, retries)
    if read_errors:
        raise checks.CheckError("region readings not usable: "
                                + "; ".join(f"{k[0]}:{k[1]}: {v}" for k, v in read_errors.items()))
    reads = {"src": {}, "gen": {}}
    for (side, rid), read in reads_flat.items():
        reads[side][rid] = read

    # 3. region correspondence
    src_ids = [r["id"] for r in layouts["src"]["regions"]]
    gen_ids = [r["id"] for r in layouts["gen"]["regions"]]
    if src_ids or gen_ids:
        pairing, _ = _answer_many({"P": (
            run_dir / "P_pair",
            pr.pair_regions(layouts["src"], reads["src"], layouts["gen"], reads["gen"]),
            [], lambda a: checks.pairing(a, src_ids, gen_ids))}, cfg, retries)          # text only
        if "P" not in pairing:
            raise checks.CheckError("region correspondence not usable")
        pairing = pairing["P"]
    else:
        pairing = {"pairs": [], "unmatched_src": [], "unmatched_gen": [], "ambiguous": []}

    # 4. within-region alignment (only where both readings exist)
    role = {r["id"]: r["role"] for r in layouts["src"]["regions"]}
    jobs = {}
    for p in pairing["pairs"]:
        s, g = p["src"], p["gen"]
        if s in reads["src"] and g in reads["gen"]:
            sr, gr = reads["src"][s], reads["gen"][g]
            jobs[(s, g)] = (run_dir / f"A_{s}__{g}", pr.align_region(role[s], sr, gr),
                            [crop_paths["src"][s], crop_paths["gen"][g]],
                            lambda a, sr=sr, gr=gr: checks.alignment(a, sr, gr))
    aligns, align_errors = _answer_many(jobs, cfg, retries)
    if align_errors:
        raise checks.CheckError("region alignments not usable: "
                                + "; ".join(f"{s}__{g}: {v}" for (s, g), v in align_errors.items()))

    # 5. region scores
    tol, shift, first = opt["label_tolerance"], opt.get("label_shift_defect", S.DEFAULT_SHIFT), first_of(cfg)
    regions = []
    for p in pairing["pairs"]:
        s, g = p["src"], p["gen"]
        sr, gr = reads["src"].get(s), reads["gen"].get(g)
        wA, wB = S.weights(sr)
        row = {"src": s, "gen": g, "role": role[s], "evidence": p["evidence"], "weight_A": wA, "weight_B": wB}
        al = aligns[(s, g)]
        row.update(A=S.region_a(sr, gr, al["labels"], tol, shift, first),
                   B=S.region_b(sr, gr, al["axes"], al["axes_unresolved"], first))
        regions.append(row)
    unmatched = []
    for s in pairing["unmatched_src"]:
        wA, wB = S.weights(reads["src"].get(s))
        unmatched.append({"src": s, "role": role[s], "weight_A": wA, "weight_B": wB})
    gen_role = {r["id"]: r["role"] for r in layouts["gen"]["regions"]}
    unmatched_gen = []
    for g in pairing["unmatched_gen"]:
        wA, wB = S.weights(reads["gen"].get(g))
        unmatched_gen.append({"gen": g, "role": gen_role.get(g, ""), "weight_A": wA, "weight_B": wB})
    ambiguous = [{"src": s, "role": role.get(s, ""), "reason": a["reason"], "gen": a.get("gen", [])}
                 for a in pairing["ambiguous"] for s in a["src"]]

    # 6. confirm structural events and unpaired labels (a refuted one is not a defect; a call that
    #    fails is an evaluation error). Both kinds of statement of one region go in the same calls.
    stmts, vlog = [], {}
    for row in regions:
        if opt["verify_events"] and row["B"].get("status") == "aligned_scoped" and row["B"].get("events"):
            stmts += S.statements(row["src"], row["role"], reads["src"][row["src"]], reads["gen"][row["gen"]],
                                  row["B"], len(stmts) + 1)
        if opt.get("verify_labels", True):
            stmts += S.label_statements(row["src"], row["role"], row["A"], len(stmts) + 1)
    vcalls = []
    if stmts:
        # one region per call (its two crops only), at most verify_batch statements per call
        n = max(1, opt["verify_batch"])
        gen_of = {r["src"]: r["gen"] for r in regions}
        jobs = {}
        for rid in dict.fromkeys(s["region"] for s in stmts):
            mine = [s for s in stmts if s["region"] == rid]
            for k in range(0, len(mine), n):
                chunk = mine[k:k + n]
                name = f"V_{rid}_{k // n + 1}"
                qids = [s["qid"] for s in chunk]
                jobs[name] = (run_dir / name,
                              pr.verify([f"SOURCE region {rid}", f"GENERATED counterpart of {rid}"],
                                        [(s["qid"], s["text"]) for s in chunk]),
                              [crop_paths["src"][rid], crop_paths["gen"][gen_of[rid]]],
                              lambda a, q=qids: checks.answers(a, q))
                vcalls.append({"call": name, "qids": qids})
        got, verr = _answer_many(jobs, cfg, retries)
        if verr:
            raise checks.CheckError("verification not usable: " + "; ".join(f"{k}: {v}" for k, v in verr.items()))
        for c in vcalls:
            vlog.update(got[c["call"]])
        for row in regions:
            mine = [s for s in stmts if s["region"] == row["src"]]
            row["B"] = S.apply_verification(row["B"], vlog, [s["qid"] for s in mine if "event" in s], first)
            row["A"] = S.apply_label_verification(row["A"], vlog, [s for s in mine if "label" in s], first)

    # 7. document
    doc = S.document(regions, unmatched, unmatched_gen, ambiguous, layouts["gen"]["unreadable"], first)
    result = {"metric": "M2_local", "status": doc["status"], "defects": doc["defects"], "overall": doc["overall"],
              "scoring_policy": POLICY, "first_defect_score": first, "label_shift_defect": shift,
              "document": {"A": doc["A"], "B": doc["B"]},
              "engines": {"A": calc.A_METRIC_ID, "B": calc.B_METRIC_ID},
              "regions": [{k: row[k] for k in ("src", "gen", "role", "evidence", "weight_A", "weight_B", "A", "B")}
                          for row in regions],
              "unmatched_src": unmatched, "unmatched_gen": unmatched_gen, "ambiguous": ambiguous,
              "source_unreadable": layouts["src"]["unreadable"], "generated_unreadable": layouts["gen"]["unreadable"],
              "layout_complete": layouts["src"]["complete"] and layouts["gen"]["complete"],
              "backend": cfg["backend"], "prompt_version": pr.PROMPT_VERSION}
    trace = {"layouts": layouts, "reads": reads,
             "pairing": pairing, "alignments": {f"{s}__{g}": v for (s, g), v in aligns.items()},
             "statements": [{k: s[k] for k in ("qid", "region", "text")} | {"kind": "label" if "label" in s else "event"}
                            for s in stmts], "verification": vlog,
             "verification_calls": vcalls,
             "crops": crop_paths}
    (run_dir / "m2.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    (run_dir / "trace.json").write_text(json.dumps(trace, ensure_ascii=False, indent=2), encoding="utf-8")
    return result
