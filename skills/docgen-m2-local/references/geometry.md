> Current skill: M2 Local. The M4/M6 identifiers in this engine specification are legacy engine IDs, not current metric numbers. Commands are repository-root relative. For standalone use, follow the command in the skill SKILL.md.

# M4 Geometry and confirmed structural damage (experimental)

M4 now has two separate components: GriTS-Top for topology and normalized GriTS-Loc for geometry. The latter normalizes table-local x/y axes independently; absolute position and aspect ratio are outside this component. Geometry also responds to topology changes. Do not average the two by default.

Read original and generated images independently using the existing anonymous rectangular grid. For each table, add strictly increasing x_edges and y_edges arrays of length columns+1 and rows+1 (arbitrary consistent pixel coordinates within each image). Do not invent unclear boundaries. Omit uncertain axes. Map table IDs by section evidence, not by maximizing scores. Freeze original inventory before candidate comparison. HTML may only be used as static diagnostic evidence.

Separately inspect candidate pixels and record a JSON object mapping confirmed structurally damaged table IDs to concise visual evidence. Example: {"details":"rightmost boundary and cells clipped at page edge"}. A table whose physical structure is actually destroyed gets zero credit, even if the remaining grid can be inferred. Missing and extra tables receive zero. Mere text clipping without structural damage belongs to M3/M7. Reader uncertainty is not a confirmed defect; report it separately. Do not label an uncertain table as damaged just to make the score lower. An empty evidence object means the visual audit was performed and found no confirmed structural damage; if not audited, omit the option.

```bash
python skills/docgen-m2-local/scripts/m4_geometry.py --reference work/original_grid.json --candidate work/generated_grid.json --damage-evidence work/damage.json --output work/m4.json
```

Raw topology and geometry diagnostics remain available. The effective result gives a conservative numeric score over the declared table IDs: sum of confirmed usable scores / number of declared tables; damaged/missing=0, unknown contributes no credit but remains unknown. Upper bound allows each unknown 1. Coverage and confirmed-damage count are separate. When inventory is incomplete, only declared scope can be scored, not the whole document. Equal region weights and binary damage penalty are provisional; no calibrated thresholds, no automatic approval.

## Existing v9 image review
[Latest image comparison](../experiments/m4_grid_v9/index.html), [summary](../experiments/m4_grid_v9/summary.json), [initial Topology report (reconstructed archive)](../experiments/m4_grid_v9/old/index.html).

```bash
python experiments/m4_grid_v9/run_review.py
python experiments/m4_grid_v9/run_effective.py
python experiments/m4_grid_v9/jitter_review.py
```

Source: archived commit b5d6314da5629cc3541b989d7cb1b24a2e965a28, six originals and 18 generated x1 images. GPT non-blind single visual transcription, approximate axes and supplemental remittance subregions. No independent reader calibration. Results summary rounded from local execution; experiment runner recreates full JSON. 11 geometry tests and 7 effective policy tests passed locally (local test formatting differs from committed file; full integration was not tested in that initial experiment). Synthetic coordinate jitter on 28 reference regions × 5 trials per amplitude: median 0.957 at ±1px, 0.896 at ±3px, 0.847 at ±5px. This is sensitivity, not actual VLM repeatability.

Next: independently repeat reads, adjudicate structural damage, test robust geometry tolerance, test table segmentation/weights and frozen inventory. Keep M3/M7 separate.
## Current integration

`score7.py` now uses the same `score_bundle` as the standalone CLI. Supply `--m4-reference`, `--m4-candidate` and optional `--damage-evidence`. Topology and Geometry remain separate; missing reads remain not_run. The [18-pair CLI verification](../experiments/structure_integration_20261202/README.md) checks the current integration without changing the formulas.
