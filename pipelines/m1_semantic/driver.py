"""Stages for ONE pair: R1 -> R2 -> L -> V -> G (resumable).

run_dir/run.json holds {"src_images": [...], "cand_images": [...], "seed": int}
(written by runner.py). Each stage lives in run_dir/<stage>/. With
subagent_relay, run() raises PendingCall at the first stage without
response.txt. Output: run_dir/m1.json and run_dir/trace.json.
Use the CLI (python -m pipelines.m1_semantic) rather than calling this directly.
"""
from __future__ import annotations

import json
from pathlib import Path

from . import aggregate as ag
from . import prompts as pr
from ..common.adapter import PendingCall, call, parse_json
from ..common.config import ensure


def _stage(run_dir, name, prompt, images, cfg):
    text = call(prompt, images, run_dir / name, cfg)
    return parse_json(text)


def run(run_dir: Path, cfg) -> dict:
    """cfg: the pipeline config (or, for older callers, a backend name)."""
    cfg = ensure(cfg)
    backend = cfg["backend"]
    inputs = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    src_imgs, cand_imgs, seed = inputs["src_images"], inputs["cand_images"], inputs["seed"]
    src = _stage(run_dir, "R1_source", pr.reader_source(), src_imgs, cfg)
    cand = _stage(run_dir, "R2_candidate",
                  pr.reader_candidate(src.get("scope", ""), src.get("exclusions", [])),
                  cand_imgs, cfg)
    al = _stage(run_dir, "L_align", pr.align(src, cand), src_imgs + cand_imgs, cfg)

    a = ag.score_A(src, cand, al.get("A_matches", []))
    b = ag.score_B_schema(src, cand, al.get("B_node_map", []))
    checks = al.get("instance_checks", [])
    inst = ag.score_instance(checks)
    pre = {"A": {k: len(v) for k, v in a.items() if isinstance(v, list)},
           "B_schema": {k: len(v) for k, v in b.items() if isinstance(v, list)},
           "B_instance": {k: len(v) for k, v in inst.items()}}

    props = ag.select_propositions(a, b, inst, seed, cfg["m1_semantic"]["verify_controls"])
    answers, vlog = {}, []
    if props:
        texts = [(p["qid"], pr.proposition_text(p, src, cand, checks)) for p in props]
        v = _stage(run_dir, "V_verify", pr.verify(texts), src_imgs + cand_imgs, cfg)
        answers = {q: (x.get("answer") if isinstance(x, dict) else x)
                   for q, x in v.get("answers", {}).items()}
    vlog = ag.apply_verification(a, b, inst, props, answers)
    amb = {x.get("component") for x in al.get("ambiguous", []) if x.get("items")}
    result = ag.finalize(a, b, inst, amb)
    result.update({"method": "P", "backend": backend, "prompt_version": pr.PROMPT_VERSION,
                   "context_independence": "separate call per stage"})
    trace = {"pre_verification_counts": pre, "verification_log": vlog,
             "A_detail": a, "B_schema_detail": b, "B_instance_detail": inst,
             "ambiguous": al.get("ambiguous", []),
             "reader_sizes": {k: {c: len(o.get(c, [])) for c in
                                  ("fields", "groups", "schema_edges", "records")}
                              for k, o in (("source", src), ("candidate", cand))}}
    (run_dir / "m1.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    (run_dir / "trace.json").write_text(json.dumps(trace, ensure_ascii=False, indent=2, default=list),
                                        encoding="utf-8")
    return result
