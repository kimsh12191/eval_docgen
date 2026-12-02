---
name: docgen-eval
description: Evaluate document generation for KIE training data using the new five-metric definition: M1 Semantic, M2 Local, M3 Global, M4 Diversity, M5 Robustness. Delegate each requested metric to its dedicated skill when available; read rendered images independently and use verified Python calculators. New unified implementation is pending; do not substitute legacy seven-metric outputs.
---

# Document generation evaluation — five metrics
Read `docs/metrics.md` and `history/HANDOFF.md` first. They define the new numbering. Existing script names and historical seven-metric JSON keys retain their old meanings. Use metric names as well as numbers in reports. Never pretend a legacy score is a new score.

## Input and evidence
Freeze the expected logical information once per source from adjudicated source images or a trusted generation input. Keep source_id, frozen input ID, candidate ID, intent, reader version, rendered pages and annotation provenance. Generated HTML/manifest is not independent truth. Never execute candidate HTML in the evaluator. Read each candidate independently, without expected values or other candidate scores. Mark unknowns; don't reconstruct missing fields using expected values. Missing evidence means not_run or partial, not pass.

## New metric workflow
1. **M1 Semantic:** compare logical content, bindings, and training annotations. Delegate to `docgen-m1-semantic`: load `skills/docgen-m1-semantic/SKILL.md` and follow its inputs, reader, calculator and report contract. It owns the M1 implementation; do not duplicate its workflow here. Use the returned m1.json. If the host lacks a skill loader, open that SKILL.md directly. Old M1/M2/M7 scores are diagnostic only. Do not combine/average them or apply old reconcile for a new Semantic gate.
2. **M2 Local:** use existing grid reader `references/m4_reader_prompt.md`, existing spec `docs/m4_grid.md` and `docs/m4_geometry.md`. Read both images, map tables by independent evidence, and calculate Topology and Geometry separately. Only provide damage evidence after visual audit.
3. **M3 Global:** use existing typed layout reader `references/m6_reader_prompt.md` and `docs/m6_layout.md`. Read all pages independently; use the existing IoU engine.
4. **M4 Diversity:** same-source, same frozen semantic input, multiple valid candidates. Compare raw Local/Global scores between candidates. Do not run new official Diversity until M1 gate and group implementation are verified; old physical/component experiments are historical.
5. **M5 Robustness:** same template, independently specified baseline/stress inputs and renders. Verify each expected semantic input and actual visible defects. New M1-based robustness calculator pending. Old robustness output is diagnostic only.

## Executable current subset
From repository root:

    python skills/docgen-eval/scripts/m4_geometry.py --reference work/original_grid.json --candidate work/generated_grid.json --output work/local.json
    python skills/docgen-eval/scripts/m6_layout.py --reference work/original_layout.json --candidate work/generated_layout.json --output work/global.json

These engines preserve their old IDs in JSON. In new reports call them M2 Local and M3 Global, identify the reused engine version, and keep score subcomponents. If missing required reads, report not_run; never guess. New M1 has a standalone implementation; M4/M5 remain design_pending. M1 reader validity is pending. The new integrated score5 CLI is not implemented. Do not relabel old score7 output as a five-metric result.

## Report and history
Report five named metrics separately, evidence, denominator, coverage, failure reasons and status. No aggregate average or automatic approval. KIE training benefit is unverified. Use `metric_schema_version: "docgen-5-v1"` for new-format output. Keep legacy historical files unchanged. For old tests/experiments use `references/legacy_score7_workflow.md` and `docs/metrics7_legacy.md`. After development append a session record and update HANDOFF. Run actual tests before claiming validation.

## Metric skill routing

| Metric | Skill / current route |
|---|---|
| M1 Semantic | `docgen-m1-semantic` → `skills/docgen-m1-semantic/SKILL.md` (implemented) |
| M2 Local | existing structure calculator workflow above; independent skill not yet extracted |
| M3 Global | existing structure calculator workflow above; independent skill not yet extracted |
| M4 Diversity | design_pending; no official score |
| M5 Robustness | design_pending; no official score |

For a single requested metric, load only its workflow. Reuse M1 results only for the exact same frozen input and candidate render; do not recreate the reference per candidate. Record the M1 score scope and evidence status before using it. Skill loading is host-dependent, not a guaranteed subagent API. Do not invent outputs if delegation is unavailable.
