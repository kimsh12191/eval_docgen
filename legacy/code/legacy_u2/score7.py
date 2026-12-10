"""Score one generated document with the seven u2 metrics (docs/metrics.md). Python only; HTML is never executed.

    python skills/docgen-eval/scripts/score7.py \
      --reference work/reference.json --candidate work/candidate.json \
      [--manifest render.manifest.json --boxes boxes.json] \
      [--stress NAME BASE_MANIFEST BASE_BOXES STRESS_MANIFEST STRESS_BOXES] ... \
      [--peer peer_candidate.json --peer-manifest peer.manifest.json --peer-boxes peer_boxes.json \
       --input-id run01 --peer-input-id run01] \
      --output work/scores.json

Reads are reconciled first (repeated-row alignment, composite slots). Missing inputs leave the metric as
not_run / no_peer; nothing is invented. M4 is reported but flagged as not validated (docs/u2_critique.md).
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
sys.path.append(str(Path(__file__).resolve().parents[2] / "skills/docgen-eval/scripts"))
import legacy_u2_metrics as M  # noqa: E402
from schema import load, dump, validate  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--reference", required=True)
    ap.add_argument("--candidate", required=True)
    ap.add_argument("--m4-reference", help="Independent mapped original grid JSON (experimental)")
    ap.add_argument("--m4-candidate", help="Independent mapped candidate grid JSON (experimental)")
    ap.add_argument("--manifest")
    ap.add_argument("--boxes")
    ap.add_argument("--stress", nargs=5, action="append", metavar=("NAME", "BASE_MANIFEST", "BASE_BOXES", "STRESS_MANIFEST", "STRESS_BOXES"))
    ap.add_argument("--peer")
    ap.add_argument("--peer-manifest")
    ap.add_argument("--peer-boxes")
    ap.add_argument("--input-id")
    ap.add_argument("--peer-input-id")
    ap.add_argument("--output", required=True)
    a = ap.parse_args()
    if bool(a.m4_reference) != bool(a.m4_candidate):
        ap.error("--m4-reference and --m4-candidate must be supplied together")

    ref = validate(load(a.reference), True)
    cand, log = M.reconcile(ref, validate(load(a.candidate)))
    man = load(a.manifest) if a.manifest else None
    boxes = load(a.boxes) if a.boxes else None
    stress = [{"name": n, "baseline": (load(bm), load(bb)), "stress": (load(sm), load(sb))} for n, bm, bb, sm, sb in (a.stress or [])]

    out = M.score_all(ref, cand, man, boxes, stress)
    out["M4_table_structure"]["validated"] = False
    out["M4_table_structure"]["note"] = "VLM cell reading noise is as large as real structural edits (u2 round 3); do not gate on M4."
    if a.m4_reference:
        from m4_grid import score_documents
        out["legacy_m4_diagnostic"] = out["M4_table_structure"]
        out["M4_table_structure"] = score_documents(load(a.m4_reference), load(a.m4_candidate))
    if a.peer:
        peer, _ = M.reconcile(ref, validate(load(a.peer)))
        pman = load(a.peer_manifest) if a.peer_manifest else None
        kw = {}
        if man is not None and pman is not None:
            kw["annot_a"] = M.annotation(pman, load(a.peer_boxes), peer)["score"] if a.peer_boxes else None
            kw["annot_b"] = out["M7_annotation"].get("score")
        out["M5_diversity"] = M.diversity(ref, peer, cand, a.peer_input_id, a.input_id, pman, man, **kw)
        if man is None or pman is None:
            out["M5_diversity"]["warning"] = "reader bbox coordinates; noise floor up to 0.2 in u2, use generator manifests"
    out["reconcile"] = log
    out["inputs"] = {k: v for k, v in vars(a).items() if v and k != "output"}
    dump(out, a.output)
    print(json.dumps({k: v.get("score") if isinstance(v, dict) else None for k, v in out.items() if k.startswith("M")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
