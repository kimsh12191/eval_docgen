> Current skill: M2 Local. The M4/M6 identifiers in this engine specification are legacy engine IDs, not current metric numbers. Commands are repository-root relative. For standalone use, follow the command in the skill SKILL.md.

# M4 experimental grid topology (GriTS-Top)

Agreed purpose: local physical table topology, not cell meaning, field/value correctness, pixel style, or global document layout. See [design decision](../history/2026-12-02-structure-metrics-decision.md). The U2 M4 is not validated; this implementation is a separate experimental replacement path, not proof of improved VLM reading.

## Input / operation
- Use original and generated page images, already rendered. HTML is optional diagnostic evidence after independent reads. No Chromium, API, numpy or external model dependency in calculator.
- Read each image independently with [m4_reader_prompt.md](reader_prompt.md). Save raw JSON. Map table IDs separately using section identity and evidence, not grid similarity. Local cell labels are arbitrary and may differ between the two reads.
- Required JSON: {"complete":true,"unknown_ids":[],"tables":[{"id":"details","grid":[["a","a"],["b","c"]]}]}. The grid is a rectangular atomic lattice; a repeated label must form one rectangle. A merged cell and two blank cells are different. Optional page/region_hint metadata is ignored by scoring.
- Run standalone:
  `python skills/docgen-m2-local/scripts/m4_grid.py --reference work/original_grid.json --candidate work/generated_grid.json --output work/m4.json`
- Or add `--m4-reference work/original_grid.json --m4-candidate work/generated_grid.json` to score7.py. Both are required together. The integrated M4 reports topology and geometry separately; without these reads it is not_run. Use the standalone grid CLI for topology-only output. Legacy U2 is archived under history/legacy_u2/.

## Calculation
The pure-Python port follows Microsoft's [GriTS-Top reference](https://github.com/microsoft/table-transformer/blob/main/src/grits.py), source blob c9d48280e8d19c422ca3f04f77e3b2dc2d7d6bf9, MIT notice in skills/docgen-eval/references/M4_LICENSE.txt. Each slot becomes [left-col, top-row, right-col, bottom-row]. Match reward is intersection area / enclosing-rectangle area (matching upstream Rect.include_rect, not generic set-union IoU). Factored 2D-MSS uses nested dynamic programming over rows and columns, then sums rewards on the shared alignment. Score = 2 * matched reward / (reference slots + candidate slots). This is the upstream heuristic, not exact 2D-MSS. Output includes precision/recall, upper bound, alignment, non-perfect slot count, unmatched slots, physical cell count and exact topology. Slot differences are NOT exact counts of physical edits.

Document aggregate is a provisional unweighted macro mean over known matched/missing/extra table IDs. Missing/extra tables score 0. Unknown table topology or incomplete inventory makes aggregate null; bounds available only for closed inventory. No tables in either document gives not_applicable. No silent truncation: >4000 slots or >4M pair slot comparisons raises an explicit error. Geometry (width/height ratios) is intentionally deferred; M4 here is topology-only. GriTS heuristic can have directional tie effects; do not assume a mathematical metric or use directly for M5 until symmetry and set aggregation are validated.

## Calculator controls
`PYTHONPATH=legacy/code/docgen_eval_scripts python -m unittest discover -s legacy/tests/unit -p 'test_m4_grid.py'`
14 synthetic tests executed locally: all pass. Local Git blob hashes bdbcd10fb44f753ff3a3b55ff45b45c644a0980a (calculator) and 9a6a1cd4ea295c5eaac831bd602839c320341df5 (tests) match the committed files. This verifies the tested examples, not bit-for-bit parity with upstream on arbitrary grids. Reference examples: rename invariance 1; 4x3→3x3 deletion 0.857142857; 2x3→2x2 deletion 0.8; 3x3 top merged 3 slots→split 0.777777778; vertical span split 0.75. Table missing/extra 0; uncertain score null.

## Next validation (not run)
Separate calculator validation from Reader stability: compare against upstream on many grids; independently reread the same crop 5 times per model; test copy, style/value change, weak or absent lines, translation/scaling, merge/split severity and row/column changes. Use original U2 cases and new held-out natural forms. Compare VLM-simple-grid versus OpenCV baseline on the same images and assess missing/extra/unknown and noise versus actual change. Freeze thresholds before held-out data. Do not gate automatic approval or claim KIE benefit from this version.

## Extension
See [Geometry and confirmed structural damage](geometry.md) for the newer experimental scoring path. The raw Topology null policy is retained for diagnosis; the effective score reports a conservative numeric lower bound with damage and uncertainty separately.
