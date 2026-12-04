---
name: docgen-m2-local
description: Evaluate M2 Local semantic spatial layout and fine-grained physical table partition preservation from independently observed rendered documents. Default research workflow v4 A plus v4.2 aligned B; independent measurement reliability pending.
---

# M2 Local — default v4 A / v4.2 aligned B

2026-12-05: default research workflow replaces v1/v2 selection. Read [A protocol](references/local_ab_v4.md) and [aligned B protocol](references/irregular_aligned_v4.md). [Research, actual images, counterexamples and tests](../../experiments/EVALUATION/m2_gpt_v4/README.md). This is a default research implementation, not a production-validated metric or a new scalar.

## 1. Inputs, independent reading, correspondence
Use actual rendered reference/candidate page images, or immutable provenance-linked observations. Do not execute HTML or use DOM as visual ground truth. Inventory all supplied pages and table/KV regions, mark complete/incomplete, missing/extra and unknown. Read each side separately; record actual independence, model/version, image and prompt provenance. Freeze region boundaries and correspondence using visual semantic role evidence; load M1 when needed, reuse its grounded role correspondence only when available. Never optimize mapping by spatial similarity or score. Save raw reads, frozen mapping, scope and evidence. Representative region results are not document-wide results. Unresolved mappings or incomplete/unknown reads are partial; do not invent observations.

## 2. A — semantic layout
Use visible label center anchors in matching local frames, not value centers, unless separately identified as an experimental convention. Use same meaning ID across sides, record all counts, optional grounded M1 edge endpoints. For each region prepare A input per local_ab_v4.md; only include a/a_options (omit b), run Node 18+:
```bash
node <skill-dir>/scripts/m2_local_ab.cjs a_input.json a_raw.json
```
Keep raw A only; placeholder B from this CLI is not the active B. A = minimum of applicable node, pair-vector and grounded semantic-edge means. Report worst displacement, matched counts and coverage. If coverage incomplete or required anchors/edges unresolved, withhold main A, retain conditional raw matched-scope diagnostic and evidence. No complete M1 graph automation or value-slot geometry yet.

## 3. B — aligned physical cells and irregular details
Read actual physical cells including empty cells and rectangular merged spans independently. Record x/y edges, region role, grid, complete/unknown and fixed-vs-repeat scope. Establish common ordered integer axis correspondence from visible row/column roles and separator evidence before scoring. Equal dimensions alone are not evidence. If axes unresolved, do not fall back to overlap, ordinal or legacy score; aligned B is null. For non-grid record kind=non_grid; grid/non-grid is a representation change, not a missing read. Missing observation is unknown/partial. Do not erase fixed blank rows or normalize repeat bands automatically. Only compare explicit instance scope; unresolved template comparison stays null.
```bash
node <skill-dir>/scripts/m2_b_aligned.cjs b_input.json b_raw.json
```
Input {rows:[{id,a,b,alignment}]} as in aligned B reference. Output metric_id M2_B_aligned_detail_v1, exact cell footprint F1, directed adjacency F1, structure=min(applicable F1s), geometry on matched cells in original coordinates with coverage, split/merge/repartition, partial separator runs and T-junction F1/recall/counts/coordinates. Feature sets empty => N/A; no detail naive_min aggregation. Do not apply M1 edit cap. If required observations/axis map invalid, report error or null, not zero.

## 4. Return
Use metric_schema_version docgen-5-v1, M2_local, retain A engine ID M2_local_ab_v1 and B engine ID M2_B_aligned_detail_v1, region-level A and B components, status, scope, denominators, coverage, unknown/missing/extra, raw outputs and evidence. A/B and B details remain separate; no document scalar or automatic approval. Complete evaluated region inventory is distinct from complete document coverage. Do not average unlike components. Use Node runtime; if unavailable report not_run, never fabricate calculation.

## 5. Historical comparisons and M4 boundary
Only for explicit comparison: initial overlap B (m2_local_ab.cjs), physical-cell v2 (references/physical_v2.md, scripts/m2_physical.py), GriTS v1 (references/topology.md, references/geometry.md, references/reader_prompt.md, scripts/m4_grid.py and m4_geometry.py). Preserve versions/raw scores; no silent fallback. M4 remains design_pending, latest raw A/B may be explored as candidate distances only under frozen eligibility and explicit version; no automatic migration. Independent VLM reads, automated axes, value-slot grounding, repeat/template policy, full-document/multipage aggregation and KIE utility remain unvalidated.
