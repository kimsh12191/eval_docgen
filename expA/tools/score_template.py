"""Score one generated template on the six metrics (no experiment folders needed).

    python expA/tools/score_template.py \
        --template gen/t1.html \
        --source-png example_p1.png [example_p2.png ...] \
        --source-read example_read.json --template-read t1_read.json \
        --peers gen/t2.html gen/t3.html \
        --chromium /opt/pw-browsers/chromium-1243/chrome-linux64/chrome \
        --output t1_scores.json

Inputs
- template: the generated HTML (fields marked with data-field).
- source-png: page images of the example document (the reference).
- source-read / template-read: v4 reader JSON (expA/prompts/reader_fidelity_current.md) for the example image
  and for the rendered template image, from two independent reader calls. Optional: without them the
  fidelity metrics are not computed.
- source-structure / template-structure: independent region reads from the two rendered images.
- peers: other templates generated from the same example (for diversity). Optional.
- peer-input-manifest: JSON object mapping HTML paths (relative to the manifest) to
  upstream input IDs. Use the same ID only for runs with the same source and data.
  When supplied, output values do not decide whether two layouts can be compared.

Definitions and known limits: docs/metrics_spec.md.
"""
from __future__ import annotations

import argparse
import json
import tempfile
from collections import Counter
from pathlib import Path

from document_structure import score_document_structure
from evaluate_v5 import robust
from fidelity_current import score as fidelity
from layout_v5 import anchors, layout_distance, structure_summary, table_blocks
from render_audit_v5 import SCREEN, browser_script, run


def render(exe, html, js, outdir, stem):
    result = run(exe, html, js)
    boxes = [tuple(round(c) for c in p["box"]) for p in result["normal"]["pages"]]
    size = SCREEN[0], max(SCREEN[1], max(b[3] for b in boxes) + 20)
    im = run(exe, html, "", screenshot=True, screen=size)
    pngs = []
    for i, b in enumerate(boxes, 1):
        p = outdir / f"{stem}_p{i}.png"
        im.crop(b).save(p)
        pngs.append(str(p))
    return result, pngs


def same_fill(a, b):
    """Compare every observed slot, preserving multiplicity for repeated fields."""
    def inputs(snapshot):
        return Counter((f["id"], f.get("state"), f["value"]) for f in snapshot["fields"])
    left, right = inputs(a), inputs(b)
    shared = (left & right).total()
    total = max(left.total(), right.total())
    readable = all(state != "unreadable" for _, state, _ in left.keys() | right.keys())
    return bool(total and readable and left == right), shared / total if total else 0.0


def ident(snapshot):
    return {f["id"]: f["id"] for f in snapshot["fields"]}


def compare_peer_layout(left, right, *, inputs=None):
    """Compare peer positions, using provenance when the generation inputs are known."""
    a, b = anchors(left, ident(left)), anchors(right, ident(right))
    compared = len(a.keys() & b.keys())
    total = max(len(a), len(b))
    coverage = compared / total if total else 0.0
    details = {"anchors": compared, "anchor_counts": [len(a), len(b)],
               "anchor_coverage": coverage}
    same_output, output_share = same_fill(left, right)
    details["output_field_value_agreement"] = output_share
    if inputs is None:
        if not same_output:
            return {**details, "score": None, "reason": "same_input_unverified"}
        details["input_basis"] = "matching_output_fields"
    else:
        if not all(inputs):
            return {**details, "score": None, "reason": "missing_input_provenance"}
        if inputs[0] != inputs[1]:
            return {**details, "score": None, "reason": "different_generation_inputs"}
        details["input_basis"] = "generation_input_manifest"
        if compared < 4 or coverage < 0.8:
            return {**details, "score": None, "reason": "insufficient_shared_anchors"}
    distance = layout_distance(a, b, remove_translation=True)
    if distance["score"] is None:
        distance["reason"] = "insufficient_shared_anchors"
    return {**details, **distance}


def load_input_manifest(path):
    entries = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(entries, dict) or any(not isinstance(value, str) or not value.strip()
                                           for value in entries.values()):
        raise ValueError("expected an object mapping HTML paths to nonempty input IDs")
    resolved = {}
    for key, value in entries.items():
        local = (path.parent / key).resolve()
        if local in resolved and resolved[local] != value.strip():
            raise ValueError(f"conflicting input IDs for {local}")
        resolved[local] = value.strip()
    return resolved



def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--template", type=Path, required=True)
    ap.add_argument("--source-png", nargs="+", required=True)
    ap.add_argument("--source-read", type=Path)
    ap.add_argument("--template-read", type=Path)
    ap.add_argument("--source-structure", type=Path)
    ap.add_argument("--template-structure", type=Path)
    ap.add_argument("--peers", nargs="*", type=Path, default=[])
    ap.add_argument("--peer-input-manifest", type=Path)
    ap.add_argument("--chromium", type=Path, required=True)
    ap.add_argument("--form", default="", help="form key for the alias table in fidelity_v5 (optional)")
    ap.add_argument("--keep-png", type=Path, help="directory to keep rendered page images")
    ap.add_argument("--output", type=Path)
    a = ap.parse_args()
    manifest = None
    if a.peer_input_manifest:
        try:
            manifest = load_input_manifest(a.peer_input_manifest)
        except (OSError, ValueError) as error:
            ap.error(f"invalid --peer-input-manifest: {error}")
    js = browser_script(stress_empty=True)
    out = {"template": str(a.template)}
    if bool(a.source_structure) != bool(a.template_structure):
        ap.error("--source-structure and --template-structure must be supplied together")
    if a.source_structure:
        try:
            out["document_structure"] = score_document_structure(
                json.loads(a.source_structure.read_text(encoding="utf-8")),
                json.loads(a.template_structure.read_text(encoding="utf-8")),
            )
        except (OSError, ValueError, KeyError, TypeError) as error:
            ap.error(f"invalid structure read: {error}")
    else:
        out["document_structure"] = {"status": "missing_structure_reads"}
    with tempfile.TemporaryDirectory() as d:
        d = Path(a.keep_png or d)
        d.mkdir(parents=True, exist_ok=True)
        res, pngs = render(a.chromium, a.template, js, d, "template")
        out["rendered_pages"] = pngs if a.keep_png else len(pngs)
        # 1-2. fidelity (needs two independent image reads)
        if a.source_read and a.template_read:
            f = fidelity(json.loads(a.source_read.read_text("utf-8")), json.loads(a.template_read.read_text("utf-8")), a.form)
            out["field_preservation"] = f["confirmed_field_fraction"]
            out["field_preservation_final"] = f["field_preservation"]["score"]
            out["relation_preservation"] = f["relation_preservation_on_judged_matches"]
            out["relation_confirmed_over_source"] = {
                "n": f["relation_counts"].get("correct", 0),
                "d": f["confirmed_field_fraction"]["d"],
                "score": (f["relation_counts"].get("correct", 0) / f["confirmed_field_fraction"]["d"]
                          if f["confirmed_field_fraction"]["d"] else None),
            }
            out["relation_counts"] = f["relation_counts"]
            expected = f["confirmed_field_fraction"]["d"]
            confirmed = f["confirmed_field_fraction"]["n"]
            judged = f["relation_preservation_on_judged_matches"]["d"]
            out["fidelity_coverage"] = {"source_fields": expected,
                                        "unmatched_fields": expected - confirmed,
                                        "unreadable_matches": confirmed - judged,
                                        "judged_relationships": judged}
            out["missing_labels"] = f["missing"]
            out["field_diagnostics"] = [d for d in f["details"] if d["relation"] != "correct"]
        # 3. robustness
        out["robustness"] = robust(res)
        # 4. Diversity against peers with a common generation input.
        if a.peers:
            div = {}
            for peer in a.peers:
                r2 = run(a.chromium, peer, js)
                inputs = (manifest.get(a.template.resolve()), manifest.get(peer.resolve())) if manifest is not None else None
                div[str(peer)] = compare_peer_layout(res["normal"], r2["normal"], inputs=inputs)
            out["diversity_to_peers"] = div
        # 5. table structure against the example image
        t = table_blocks(list(a.source_png), pngs, table_rules=True)
        out["table_structure"] = {**structure_summary(t), "G": t["G"], "S": t["S"],
                                  "different_cells": sum(b["different"] for b in t["blocks"]),
                                  "changed_blocks": [{k: v for k, v in b.items() if k != "cell_regions"}
                                                     for b in t["blocks"] if b["different"]]}
    text = json.dumps(out, ensure_ascii=False, indent=1, default=str)
    if a.output:
        a.output.write_text(text + "\n", encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
