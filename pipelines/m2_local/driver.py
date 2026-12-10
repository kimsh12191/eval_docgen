"""Stages for ONE pair (resumable): layout -> crops -> region reads -> pairing -> alignment
-> calculation -> verification -> document score.

run_dir/run.json holds {"src_images", "cand_images", "seed"} (written by the runner).
Call folders under run_dir:
  L_src, L_gen                  layout of each document
  R_src_<id>, R_gen_<id>        region reading of each crop (crops in crops/src, crops/gen)
  P_pair                        region correspondence
  A_<src id>__<gen id>          within-region labels and boundary pairs
  V_verify                      confirmation of structural events
Independent calls of one stage are all requested before stopping, so the
subagent relay stops once per stage. An answer that fails its check is asked
again up to m2_local.format_retries times (rejected answers are kept as
response.rejected<N>.txt). Output: run_dir/m2.json and run_dir/trace.json.
"""
from __future__ import annotations

import json
from pathlib import Path

from ..common.adapter import PendingCall, call, parse_json
from ..common.config import ensure
from . import calc, checks, crops
from . import prompts as pr
from . import score as S


def _answer(d: Path, prompt: str, images: list[str], cfg: dict, check, retries: int):
    last = None
    while True:
        text = call(prompt, images, d, cfg)                   # may raise PendingCall
        try:
            return check(parse_json(text))
        except (checks.CheckError, ValueError, TypeError, KeyError) as e:
            last = e
            used = len(list(d.glob("response.rejected*.txt")))
            if used >= retries:
                raise checks.CheckError(f"{d.name}: {last}") from None
            (d / "response.txt").rename(d / f"response.rejected{used + 1}.txt")


def _answer_many(jobs: dict, cfg: dict, retries: int):
    """jobs: name -> (dir, prompt, images, check). Returns (answers, errors); raises one
    PendingCall after requesting every job that is still waiting."""
    got, errors, pending = {}, {}, None
    for name, (d, prompt, images, check) in jobs.items():
        try:
            got[name] = _answer(d, prompt, images, cfg, check, retries)
        except PendingCall as p:
            pending = pending or p
        except checks.CheckError as e:
            errors[name] = str(e)
    if pending:
        raise pending
    return got, errors


def run(run_dir: Path, cfg) -> dict:
    cfg = ensure(cfg)
    opt = cfg["m2_local"]
    retries = opt["format_retries"]
    inputs = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    pages = {"src": inputs["src_images"], "gen": inputs["cand_images"]}

    # 1. layout of each document
    layouts, layout_errors = _answer_many(
        {side: (run_dir / f"L_{side}", pr.layout(), pages[side],
                lambda a, n=len(pages[side]): checks.layout(a, n))
         for side in ("src", "gen")}, cfg, retries)
    if layout_errors:
        raise checks.CheckError(f"layout not usable: {layout_errors}")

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
    reads = {"src": {}, "gen": {}}
    for (side, rid), read in reads_flat.items():
        reads[side][rid] = read

    # 3. region correspondence
    src_ids = [r["id"] for r in layouts["src"]["regions"]]
    gen_ids = [r["id"] for r in layouts["gen"]["regions"]]
    if src_ids or gen_ids:
        pairing, _ = _answer_many({"P": (
            run_dir / "P_pair",
            pr.pair_regions(layouts["src"], reads["src"], len(pages["src"]),
                            layouts["gen"], reads["gen"], len(pages["gen"])),
            pages["src"] + pages["gen"], lambda a: checks.pairing(a, src_ids, gen_ids))}, cfg, retries)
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

    # 5. region scores
    tol = opt["label_tolerance"]
    regions, left_out = [], []
    for p in pairing["pairs"]:
        s, g = p["src"], p["gen"]
        sr, gr = reads["src"].get(s), reads["gen"].get(g)
        wA, wB = S.weights(sr)
        row = {"src": s, "gen": g, "role": role[s], "evidence": p["evidence"], "weight_A": wA, "weight_B": wB}
        if sr is None or gr is None or (s, g) not in aligns:
            why = read_errors.get(("src", s)) or read_errors.get(("gen", g)) or align_errors.get((s, g))
            row.update(A={"status": "not_read", "score": None, "reason": why},
                       B={"status": "not_read", "score": None, "reason": why})
        else:
            al = aligns[(s, g)]
            row.update(A=S.region_a(sr, gr, al["labels"], tol),
                       B=S.region_b(sr, gr, al["axes"], al["axes_unresolved"]))
        regions.append(row)
    unmatched = []
    for s in pairing["unmatched_src"]:
        wA, wB = S.weights(reads["src"].get(s))
        if wA is None:
            left_out.append({"src": s, "reason": read_errors.get(("src", s), "not read")})
        else:
            unmatched.append({"src": s, "role": role[s], "weight_A": wA, "weight_B": wB})
    for a in pairing["ambiguous"]:
        for s in a["src"]:
            wA, wB = S.weights(reads["src"].get(s))
            left_out.append({"src": s, "reason": f"ambiguous correspondence: {a['reason']}",
                             "weight_A": wA, "weight_B": wB})

    # 6. confirm structural events (conservative: unconfirmed -> region B null)
    stmts, vlog = [], {}
    if opt["verify_events"]:
        for row in regions:
            if row["B"].get("status") == "aligned_scoped" and row["B"].get("events"):
                stmts += S.statements(row["src"], row["role"], reads["src"][row["src"]], reads["gen"][row["gen"]],
                                      row["B"], len(stmts) + 1)
    if stmts:
        involved = list(dict.fromkeys((s["region"], next(r["gen"] for r in regions if r["src"] == s["region"]))
                                      for s in stmts))
        images, desc = [], []
        for s, g in involved:
            images += [crop_paths["src"][s], crop_paths["gen"][g]]
            desc += [f"SOURCE region {s}", f"GENERATED counterpart of {s}"]
        qids = [s["qid"] for s in stmts]
        got, verr = _answer_many({"V": (run_dir / "V_verify", pr.verify(desc, [(s["qid"], s["text"]) for s in stmts]),
                                        images, lambda a: checks.answers(a, qids))}, cfg, retries)
        vlog = got.get("V", {q: "unknown" for q in qids})
        for row in regions:
            mine = [s["qid"] for s in stmts if s["region"] == row["src"]]
            row["B"] = S.apply_verification(row["B"], vlog, mine)

    # 7. document
    complete = layouts["src"]["complete"] and layouts["gen"]["complete"]
    doc = S.document(regions, unmatched, left_out, complete)
    result = {"metric": "M2_local", "status": doc["status"],
              "document": {"A": doc["A"], "B": doc["B"]},
              "engines": {"A": calc.A_METRIC_ID, "B": calc.B_METRIC_ID},
              "regions": [{k: row[k] for k in ("src", "gen", "role", "weight_A", "weight_B", "A", "B")}
                          for row in regions],
              "unmatched_src": unmatched, "unmatched_gen": pairing["unmatched_gen"], "left_out": left_out,
              "layout_complete": complete, "backend": cfg["backend"], "prompt_version": pr.PROMPT_VERSION}
    trace = {"layouts": layouts, "reads": reads, "read_errors": {f"{k[0]}:{k[1]}": v for k, v in read_errors.items()},
             "pairing": pairing, "alignments": {f"{s}__{g}": v for (s, g), v in aligns.items()},
             "alignment_errors": {f"{s}__{g}": v for (s, g), v in align_errors.items()},
             "statements": [{k: s[k] for k in ("qid", "region", "text")} for s in stmts], "verification": vlog,
             "crops": crop_paths}
    (run_dir / "m2.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    (run_dir / "trace.json").write_text(json.dumps(trace, ensure_ascii=False, indent=2), encoding="utf-8")
    return result
