---
name: docgen-m2-local
description: Measure M2 Local table structure reproduction for document generation using independently observed physical grids, GriTS Topology and Geometry. Use for local structure evaluation or when docgen-eval or docgen-m4-diversity delegates Local comparison.
---

# M2 Local

2026-12-04 revision: for the requested revised metric use [physical-cell v2](references/physical_v2.md) and `scripts/m2_physical.py`. Report `structure_score`, event counts, affected cell fractions, and conditional `geometry_score` with coverage. This new experimental definition addresses slot-refinement artifacts; keep v1 below as an explicit historical comparison. Do not silently mix versions or reuse v2 for Diversity before revalidation.

Read references/topology.md, references/geometry.md and references/reader_prompt.md. These preserve the previously validated engine definitions. Their old M4 IDs are engine version identifiers, not current metric numbers.

## Inputs and read
Two rendered document images/page sequences (reference and candidate), or corresponding independently observed and provenance-linked grid JSON. Read each independently with the bundled prompt. Map table IDs by visual/semantic evidence, never choose the mapping that maximizes score. Grid cells are anonymous physical rectangles, repeated labels only for merged cells. Preserve complete, unknown_ids, grid, x_edges and y_edges; do not reconstruct missing observations from HTML or the other document. Store both reads. If table damage has actually been audited, supply explicit evidence keyed by table ID; {} is an affirmative audit, not a default. No HTML execution.

## Calculate
Replace <skill-dir> with this skill's actual directory. Python 3.10+ stdlib.
 
    python <skill-dir>/scripts/m4_geometry.py --reference reference_grid.json --candidate candidate_grid.json --output local.json

Optional --damage-evidence damage.json after visual audit. For topology-only diagnosis:
 
    python <skill-dir>/scripts/m4_grid.py --reference reference_grid.json --candidate candidate_grid.json --output topology.json

## Return
Return local.json and report M2 Local, raw topology and geometry separately, status, coverage, unknown and missing/extra tables, and optional effective damage-adjusted results. Do not average. Both no tables => not_applicable. Incomplete observations => partial; missing axes do not imply damaged structure. Retain legacy engine metric IDs in raw results. Report them as M2 in the new report envelope (metric_schema_version docgen-5-v1, M2_local). Actual KIE utility and independent reader accuracy remain unvalidated. Do not approve a sample using Local alone.

For M4 Diversity only use raw symmetric pair similarities from the same frozen-input eligible candidates; never invert damage-adjusted scores. Do not compute the set-level metric in this skill. The code and MIT license are bundled; no dependency on docgen-eval or M1 for direct Local calculation. Host skill discovery is optional; follow this file directly if needed.

## Experimental M2 v4 A/B (explicit opt-in)
For the new M2-A Semantic Layout and M2-B Cell Structure research candidate, read [local_ab_v4.md](references/local_ab_v4.md) and use `scripts/m2_local_ab.cjs`. Follow the scoped image-based input protocol; return A and B separately with B conditional geometry and coverage. This is not the default legacy calculation and must not be passed to M4 as a validated distance. Full validation is pending. [Research artifacts](../../experiments/EVALUATION/m2_gpt_v4/README.md).

## Experimental M2-B v4.2 aligned fine-grained structure (explicit opt-in)
Read [irregular_aligned_v4.md](references/irregular_aligned_v4.md) and use `scripts/m2_b_aligned.cjs` only with evidence-backed frozen axis correspondence. Output structure, geometry, partial separator runs and T-junction diagnostics separately; ambiguous axes => null. This is not a legacy default or M4 change. [Research](../../experiments/EVALUATION/m2_gpt_v4/README.md).
