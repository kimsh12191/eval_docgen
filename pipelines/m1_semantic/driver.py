"""Stages for ONE pair (resumable). Two modes (m1_semantic.mode):

split (default)  every call sees a small part of the pair:
  S_src, S_gen            sections of each document (+ the task scope, from the source)
  R_src_<S>, R_gen_<S>    one call per section crop (crops/src, crops/gen)
  X_src, X_gen            relations between sections, from the list of node labels
  P_pair                  groups of corresponding sections (text only)
  L_<S..>__<S..>          alignment inside one group of sections
  V_verify_<k>            verification, verify_batch propositions per call
  Section readings are merged with section-qualified ids (S2.f3), so aggregation (G)
  is the same as in whole mode.
whole            R1_source -> R2_candidate -> L_align -> V_verify, each over whole documents
                 (prompt version p1, the mode of the first comparison experiment).

run_dir/run.json holds {"src_images": [...], "cand_images": [...], "seed": int}
(written by runner.py). Independent calls of one stage are sent in parallel and the
subagent relay stops once per stage. Output: run_dir/m1.json, trace.json and the
merged inputs of aggregation (obs_src.json, obs_cand.json, align.json).
Use the CLI (python -m pipelines.m1_semantic) rather than calling this directly.
"""
from __future__ import annotations

import json
from pathlib import Path

from ..common import crops
from ..common.adapter import call, parse_json
from ..common.config import ensure
from ..common.stages import CheckError, answer_many
from . import aggregate as ag
from . import checks as ck
from . import prompts as pr


def run(run_dir: Path, cfg) -> dict:
    """cfg: the pipeline config (or, for older callers, a backend name)."""
    cfg = ensure(cfg)
    inputs = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    if cfg["m1_semantic"]["mode"] == "whole":
        return _run_whole(run_dir, cfg, inputs)
    if cfg["m1_semantic"]["mode"] != "split":
        raise ValueError(f"m1_semantic.mode must be 'split' or 'whole', got {cfg['m1_semantic']['mode']!r}")
    return _run_split(run_dir, cfg, inputs)


# ---------------------------------------------------------------- shared tail: G
def _score(run_dir, cfg, inputs, src, cand, al, verify_fn, extra_result, extra_trace) -> dict:
    a = ag.score_A(src, cand, al.get("A_matches", []))
    b = ag.score_B_schema(src, cand, al.get("B_node_map", []))
    checks = al.get("instance_checks", [])
    inst = ag.score_instance(checks)
    pre = {"A": {k: len(v) for k, v in a.items() if isinstance(v, list)},
           "B_schema": {k: len(v) for k, v in b.items() if isinstance(v, list)},
           "B_instance": {k: len(v) for k, v in inst.items()}}
    props = ag.select_propositions(a, b, inst, inputs["seed"], cfg["m1_semantic"]["verify_controls"])
    answers = verify_fn(props, checks) if props else {}
    vlog = ag.apply_verification(a, b, inst, props, answers)
    amb = {x.get("component") for x in al.get("ambiguous", []) if x.get("items")}
    result = ag.finalize(a, b, inst, amb)
    result.update({"backend": cfg["backend"], **extra_result})
    trace = {"pre_verification_counts": pre, "verification_log": vlog,
             "A_detail": a, "B_schema_detail": b, "B_instance_detail": inst,
             "ambiguous": al.get("ambiguous", []),
             "reader_sizes": {k: {c: len(o.get(c, [])) for c in
                                  ("fields", "groups", "schema_edges", "records")}
                              for k, o in (("source", src), ("candidate", cand))}, **extra_trace}
    for name, obj in (("obs_src.json", src), ("obs_cand.json", cand), ("align.json", al)):
        (run_dir / name).write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")
    (run_dir / "trace.json").write_text(json.dumps(trace, ensure_ascii=False, indent=2, default=list),
                                        encoding="utf-8")
    (run_dir / "m1.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    return result


# ---------------------------------------------------------------- whole mode
def _stage(run_dir, name, prompt, images, cfg):
    return parse_json(call(prompt, images, run_dir / name, cfg))


def _run_whole(run_dir: Path, cfg: dict, inputs: dict) -> dict:
    src_imgs, cand_imgs = inputs["src_images"], inputs["cand_images"]
    src = _stage(run_dir, "R1_source", pr.reader_source(), src_imgs, cfg)
    cand = _stage(run_dir, "R2_candidate",
                  pr.reader_candidate(src.get("scope", ""), src.get("exclusions", [])), cand_imgs, cfg)
    al = _stage(run_dir, "L_align", pr.align(src, cand), src_imgs + cand_imgs, cfg)

    def verify(props, checks):
        texts = [(p["qid"], pr.proposition_text(p, src, cand, checks)) for p in props]
        v = _stage(run_dir, "V_verify", pr.verify(texts), src_imgs + cand_imgs, cfg)
        return {q: (x.get("answer") if isinstance(x, dict) else x) for q, x in v.get("answers", {}).items()}

    return _score(run_dir, cfg, inputs, src, cand, al, verify,
                  {"method": "P", "mode": "whole", "prompt_version": pr.PROMPT_VERSION,
                   "context_independence": "separate call per stage"}, {})


# ---------------------------------------------------------------- split mode
def _require(errors: dict, what: str) -> None:
    if errors:
        raise CheckError(f"{what} not usable: " + "; ".join(f"{k}: {v}" for k, v in errors.items()))


def _qualify(sid: str, page: int, read: dict) -> dict:
    """Prefix every id of one section reading with the section id."""
    def q(x):
        return f"{sid}.{x}" if isinstance(x, str) and x else x

    def ev(e):
        region = e.get("region", "") if isinstance(e, dict) else (e or "")
        return {"page": page, "section": sid, "region": region}

    out = {"truncated": read["truncated"]}
    for k in ("fields", "groups"):
        out[k] = [{**x, "id": q(x["id"]), "section": sid, "evidence": ev(x.get("evidence"))} for x in read[k]]
    out["records"] = [{**r, "id": q(r["id"]), "section": sid, "group_id": q(r.get("group_id")),
                       "member_ids": [q(m) for m in (r.get("member_ids") or []) if isinstance(m, str)],
                       "evidence": ev(r.get("evidence"))} for r in read["records"]]
    out["schema_edges"] = [{**e, "id": q(e["id"]), "source": q(e["source"]), "target": q(e["target"]),
                            "section": sid} for e in read["schema_edges"]]
    out["instance_audit"] = [{**a, "id": q(a["id"]), "record_id": q(a.get("record_id")), "section": sid}
                             for a in read["instance_audit"]]
    out["unknown"] = [{"section": sid, "item": u} for u in read["unknown"]]
    return out


def _merge(secs: dict, reads: dict, cross: list, scope: str, exclusions: list) -> dict:
    obs = {"scope": scope, "exclusions": exclusions, "sections": secs["sections"],
           "complete": secs["complete"] and not any(r["truncated"] for r in reads.values()),
           "truncated_sections": [sid for sid, r in reads.items() if r["truncated"]],
           "unreadable": secs["unreadable"],
           "fields": [], "groups": [], "records": [], "schema_edges": [], "instance_audit": [], "unknown": []}
    for s in secs["sections"]:
        r = reads[s["id"]]
        for k in ("fields", "groups", "records", "schema_edges", "instance_audit", "unknown"):
            obs[k] += r[k]
    obs["schema_edges"] += cross
    return obs


def _subset(obs: dict, sids: set) -> dict:
    """The part of a merged observation that lies in the given sections."""
    sub = {k: [x for x in obs[k] if x.get("section") in sids]
           for k in ("fields", "groups", "records", "instance_audit")}
    nodes = {x["id"] for k in ("fields", "groups", "records") for x in sub[k]}
    sub["schema_edges"] = [e for e in obs["schema_edges"] if e["source"] in nodes and e["target"] in nodes]
    sub["sections"] = [s for s in obs["sections"] if s["id"] in sids]
    return sub


def _run_split(run_dir: Path, cfg: dict, inputs: dict) -> dict:
    opt = cfg["m1_semantic"]
    retries = opt["format_retries"]
    pages = {"src": inputs["src_images"], "gen": inputs["cand_images"]}
    side_name = {"src": "source", "gen": "candidate"}

    # 1. sections of both documents; the source also fixes the task scope
    secs, err = answer_many({
        "src": (run_dir / "S_src", pr.sections_source(), pages["src"],
                lambda a: ck.sections(a, len(pages["src"]), need_scope=True)),
        "gen": (run_dir / "S_gen", pr.sections_candidate(), pages["gen"],
                lambda a: ck.sections(a, len(pages["gen"]), need_scope=False))}, cfg, retries)
    _require(err, "sections")
    scope, exclusions = secs["src"]["scope"], secs["src"]["exclusions"]

    # 2. one reading per section crop
    crop_paths: dict[str, dict[str, str]] = {"src": {}, "gen": {}}
    jobs = {}
    for side in ("src", "gen"):
        for s in secs[side]["sections"]:
            png = run_dir / "crops" / side / f"{s['id']}.png"
            crops.crop(pages[side][s["page"] - 1], s["bbox"], png, opt["crop_margin"], opt["crop_min_width"],
                       opt["crop_max_scale"])
            crop_paths[side][s["id"]] = str(png)
            jobs[(side, s["id"])] = (run_dir / f"R_{side}_{s['id']}",
                                     pr.section_reader(side_name[side], s["page"], s["role"], scope, exclusions),
                                     [str(png)], ck.section_read)
    got, err = answer_many(jobs, cfg, retries)
    _require({f"{k[0]}:{k[1]}": v for k, v in err.items()}, "section readings")
    page_of = {side: {s["id"]: s["page"] for s in secs[side]["sections"]} for side in ("src", "gen")}
    reads = {"src": {}, "gen": {}}
    for (side, sid), read in got.items():
        reads[side][sid] = _qualify(sid, page_of[side][sid], read)

    # 3. relations between sections (each side) and groups of corresponding sections
    jobs = {}
    node_section = {}
    for side in ("src", "gen"):
        node_section[side] = {x["id"]: sid for sid, r in reads[side].items()
                              for k in ("fields", "groups", "records") for x in r[k]}
        if len(secs[side]["sections"]) > 1:
            jobs[side] = (run_dir / f"X_{side}",
                          pr.cross_sections(side_name[side], pr.node_inventory(secs[side], reads[side])),
                          pages[side], lambda a, ns=node_section[side]: ck.cross_edges(a, ns))
    src_ids = [s["id"] for s in secs["src"]["sections"]]
    gen_ids = [s["id"] for s in secs["gen"]["sections"]]
    if src_ids and gen_ids:
        jobs["P"] = (run_dir / "P_pair", pr.pair_sections(secs["src"], reads["src"], secs["gen"], reads["gen"]),
                     [], lambda a: ck.pairing(a, src_ids, gen_ids))
    got, err = answer_many(jobs, cfg, retries)
    _require(err, "cross-section relations / section groups")
    cross = {side: got.get(side, {"edges": [], "dropped": []}) for side in ("src", "gen")}
    pairing = got.get("P", {"groups": [], "unmatched_src": src_ids, "unmatched_gen": gen_ids})

    src = _merge(secs["src"], reads["src"], cross["src"]["edges"], scope, exclusions)
    cand = _merge(secs["gen"], reads["gen"], cross["gen"]["edges"], scope, exclusions)

    # 4. alignment inside each group of corresponding sections
    jobs = {}
    for g in pairing["groups"]:
        key = f"L_{'+'.join(g['src'])}__{'+'.join(g['gen'])}"
        jobs[key] = (run_dir / key,
                     pr.align_group(_subset(src, set(g["src"])), _subset(cand, set(g["gen"])), g["src"], g["gen"]),
                     [crop_paths["src"][s] for s in g["src"]] + [crop_paths["gen"][s] for s in g["gen"]],
                     ck.alignment)
    got, err = answer_many(jobs, cfg, retries)
    _require(err, "section alignment")
    al = {"A_matches": [], "B_node_map": [], "ambiguous": [], "instance_checks": [], "groups": {}}
    for key in jobs:                                    # job order: stable ids
        part = got[key]
        al["A_matches"] += part["A_matches"]
        al["B_node_map"] += part["B_node_map"]
        al["ambiguous"] += [{**x, "group": key} for x in part["ambiguous"]]
        al["instance_checks"] += [{**c, "id": f"{key[2:]}:{c['id']}", "group": key}
                                  for c in part["instance_checks"]]
        al["groups"][key] = part["notes"]

    # 5. verification in batches over the full pages; unanswered -> unknown
    batches_log = []

    def verify(props, checks):
        n = max(1, opt["verify_batch"])
        vjobs = {}
        for k in range(0, len(props), n):
            chunk = props[k:k + n]
            texts = [(p["qid"], pr.proposition_text(p, src, cand, checks)) for p in chunk]
            qids = [p["qid"] for p in chunk]
            name = f"V_verify_{k // n + 1}"
            vjobs[name] = (run_dir / name, pr.verify_pages(texts, len(pages["src"]), len(pages["gen"])),
                           pages["src"] + pages["gen"], lambda a, q=qids: ck.answers(a, q))
            batches_log.append({"call": name, "qids": qids})
        vgot, verr = answer_many(vjobs, cfg, retries)
        for b in batches_log:
            b["error"] = verr.get(b["call"])
        return {q: a for part in vgot.values() for q, a in part.items()}

    trace_extra = {"sections": {"src": secs["src"], "gen": secs["gen"]}, "pairing": pairing,
                   "cross_dropped": {s: cross[s]["dropped"] for s in cross}, "crops": crop_paths,
                   "verification_batches": batches_log}
    return _score(run_dir, cfg, inputs, src, cand, al, verify,
                  {"method": "P", "mode": "split", "prompt_version": pr.PROMPT_VERSION_SPLIT,
                   "context_independence": "separate call per stage, section and section group",
                   "complete": src["complete"] and cand["complete"]}, trace_extra)
