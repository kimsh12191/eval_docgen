"""Resumable pipeline driver for one run: R1 -> R2 -> L -> V -> G.

    python driver.py <run_dir> --backend subagent_relay

run_dir/run.json holds {"src_images": [...], "cand_images": [...], "seed": int}.
Each stage lives in run_dir/<stage>/. With subagent_relay the driver stops at the
first stage without response.txt and prints PENDING <request.md>. Re-run after
the response is written. Output: run_dir/m1.json and run_dir/trace.json.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import aggregate as ag  # noqa: E402
import prompts as pr  # noqa: E402
from adapter import PendingCall, call, parse_json  # noqa: E402


def _stage(run_dir, name, prompt, images, backend):
    text = call(prompt, images, run_dir / name, backend)
    return parse_json(text)


def run(run_dir: Path, backend: str) -> dict:
    cfg = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    src_imgs, cand_imgs, seed = cfg["src_images"], cfg["cand_images"], cfg["seed"]
    src = _stage(run_dir, "R1_source", pr.reader_source(), src_imgs, backend)
    cand = _stage(run_dir, "R2_candidate",
                  pr.reader_candidate(src.get("scope", ""), src.get("exclusions", [])),
                  cand_imgs, backend)
    al = _stage(run_dir, "L_align", pr.align(src, cand), src_imgs + cand_imgs, backend)

    a = ag.score_A(src, cand, al.get("A_matches", []))
    b = ag.score_B_schema(src, cand, al.get("B_node_map", []))
    checks = al.get("instance_checks", [])
    inst = ag.score_instance(checks)
    pre = {"A": {k: len(v) for k, v in a.items() if isinstance(v, list)},
           "B_schema": {k: len(v) for k, v in b.items() if isinstance(v, list)},
           "B_instance": {k: len(v) for k, v in inst.items()}}

    props = ag.select_propositions(a, b, inst, seed)
    answers, vlog = {}, []
    if props:
        texts = [(p["qid"], pr.proposition_text(p, src, cand, checks)) for p in props]
        v = _stage(run_dir, "V_verify", pr.verify(texts), src_imgs + cand_imgs, backend)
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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run_dir", type=Path)
    ap.add_argument("--backend", default="subagent_relay")
    args = ap.parse_args()
    try:
        r = run(args.run_dir, args.backend)
        print("DONE", r["status"])
    except PendingCall as p:
        print("PENDING", p.request_path)


if __name__ == "__main__":
    main()
