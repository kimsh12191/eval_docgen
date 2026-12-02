"""Score a generated document with current M4/M6 and unchanged U2 M1/M2/M3/M5/M7.

    python skills/docgen-eval/scripts/score7.py \
      --reference work/reference.json --candidate work/candidate.json \
      [--m4-reference original_grid.json --m4-candidate generated_grid.json] \
      [--damage-evidence audited_damage.json] \
      [--m6-reference original_layout.json --m6-candidate generated_layout.json] \
      [--manifest render.manifest.json --boxes boxes.json] \
      [--stress NAME BASE_MANIFEST BASE_BOXES STRESS_MANIFEST STRESS_BOXES] ... \
      [--peer peer_candidate.json --peer-manifest peer.manifest.json --peer-boxes peer_boxes.json \
       --input-id run01 --peer-input-id run01] \
      --output work/scores.json

Reads are reconciled first (repeated-row alignment, composite slots). Missing inputs leave the metric as
not_run / no_peer; legacy structure metrics are never substituted for missing reads.
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import metrics7 as M  # noqa: E402
from schema import load, dump, validate  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--reference", required=True)
    ap.add_argument("--candidate", required=True)
    ap.add_argument("--m4-reference", help="Independent mapped original grid JSON (experimental)")
    ap.add_argument("--m4-candidate", help="Independent mapped candidate grid JSON (experimental)")
    ap.add_argument("--damage-evidence", help="Audited table ID to visible structural damage reason JSON")
    ap.add_argument("--m6-reference", help="Independent original typed page layout JSON")
    ap.add_argument("--m6-candidate", help="Independent candidate typed page layout JSON")
    ap.add_argument("--manifest")
    ap.add_argument("--boxes")
    ap.add_argument("--stress", nargs=5, action="append", metavar=("NAME", "BASE_MANIFEST", "BASE_BOXES", "STRESS_MANIFEST", "STRESS_BOXES"))
    ap.add_argument("--peer")
    ap.add_argument("--peer-manifest")
    ap.add_argument("--peer-boxes")
    ap.add_argument("--input-id")
    ap.add_argument("--peer-input-id")
    ap.add_argument("--output", required=True)
    a = ap.parse_args(argv)
    if bool(a.m4_reference) != bool(a.m4_candidate):
        ap.error("--m4-reference and --m4-candidate must be supplied together")
    if bool(a.m6_reference) != bool(a.m6_candidate):
        ap.error("--m6-reference and --m6-candidate must be supplied together")
    if a.damage_evidence and not a.m4_reference:
        ap.error("--damage-evidence requires M4 reference and candidate reads")

    ref = validate(load(a.reference), True)
    cand, log = M.reconcile(ref, validate(load(a.candidate)))
    man = load(a.manifest) if a.manifest else None
    boxes = load(a.boxes) if a.boxes else None
    stress = [{"name": n, "baseline": (load(bm), load(bb)), "stress": (load(sm), load(sb))} for n, bm, bb, sm, sb in (a.stress or [])]

    out = M.score_all(
        ref, cand, man, boxes, stress,
        m4_reference=load(a.m4_reference) if a.m4_reference else None,
        m4_candidate=load(a.m4_candidate) if a.m4_candidate else None,
        damage_evidence=load(a.damage_evidence) if a.damage_evidence else None,
        m6_reference=load(a.m6_reference) if a.m6_reference else None,
        m6_candidate=load(a.m6_candidate) if a.m6_candidate else None)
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
    brief = {k: v.get("score") for k, v in out.items() if k.startswith("M")}
    m4 = out["M4_table_structure"]
    brief["M4_table_structure"] = {"status": m4["status"],
                                   "topology": m4.get("topology", {}).get("score"),
                                   "geometry": m4.get("geometry", {}).get("score")}
    if "effective" in m4:
        brief["M4_table_structure"]["effective"] = {
            key: m4["effective"][key] for key in ("topology", "geometry", "scope")}
    print(json.dumps(brief, ensure_ascii=False))


if __name__ == "__main__":
    main()
