---
name: docgen-eval
description: Orchestrate five metric skills for document generation and KIE training-data evaluation: M1 Semantic, M2 Local, M3 Global, M4 Diversity, M5 Robustness. Select requested metrics, dispatch their workflows and collect evidence-backed JSON results. Do not substitute legacy seven-metric outputs.
---

# Document generation evaluation — orchestrator

Read repository-root legacy/docs/metrics.md (five-metric skill reference) and history/HANDOFF.md. This skill owns routing, common provenance and reporting only; each metric's dedicated skill owns its reader, inputs and calculation. Do not duplicate their calculation logic.

## Routing
| Metric | Skill (load sibling SKILL.md) | Status |
|---|---|---|
| M1 Semantic | docgen-m1-semantic | v4.1 default, raw + edit-adjusted field/relations, independent validation pending |
| M2 Local | docgen-m2-local | default research v4 A / v4.2 aligned B; historical v1/v2 explicit comparison |
| M3 Global | docgen-m3-global | default research v4 role-anchored A/B; historical v1/v2 explicit comparison |
| M4 Diversity | docgen-m4-diversity | default research v4.2 integrated calculator; independent eligibility / near threshold pending |
| M5 Robustness | docgen-m5-robustness | workflow/spec; official calculator pending |

Locate skills/<name>/SKILL.md at repository root, or use a host's skill discovery by exact name. If no explicit skill loader exists, open the file and follow it directly. A skill is a reusable workflow, not a guaranteed programmatic subagent API. Load only requested workflows and necessary dependencies. M4 depends on M1/M2/M3, M5 on M1. Follow their current execution boundaries; do not improvise a pending metric.

## Shared inputs and provenance
For M1, route all source and candidate page images (HTML/assets if rendering needed) to the dedicated v4.1 skill. No contract or annotation is required. Keep neutral scope, render provenance, frozen observations, alignment evidence and source/candidate-local relation audits. M1-A field F1 and M1-B schema + instance relations are distinct; retain raw_score, edit_ops and adjusted score under edit_cap_p05_v1. unknown evidence is not a pass. Do not run legacy contract/annotation scripts by default. Record actual context independence, missing pages, model/version, prompt and artifact paths.
For M2/M3 route actual renders and independent frozen observations to their default v4 skills; reuse evidence-backed M1 correspondence only where grounded. Report per-region/page scope A/B separately, raw engine IDs, coverage, conditional and null states; no full-document aggregate or silent fallback to v1/v2. M4/M5 additionally require frozen input values, counts and rendering evidence; v4 alone cannot validate these gates. Route M4 to its v4.2 default research calculator after independent/evidence-backed gate and frozen observation preparation; M5 remains design_pending. Do not claim production validation.
## Collect and report
Collect M1_A and M1_B and both B subcomponents with raw/adjusted scores, edit counts, status, unknowns and evidence. No M1-C and no combined M1 scalar; top score null is intentional. Do not reinterpret legacy label scores or raw-only v4 results as v4.1. No automatic approval.

Use metric_schema_version: "docgen-5-v1". Collect each requested skill's actual JSON as M1_semantic, M2_local, M3_global, M4_diversity, M5_robustness. Keep raw engine result/IDs and score scope; the outer key is the current metric name. Do not rename historical results. For pending official calculations record design_pending and score null; for unrequested metrics omit or explicitly mark not_run. For measured results report status, denominators, scope, coverage, failure reasons and artifact references. Do not average metrics. Do not claim KIE training benefit.

Existing score7.py and metrics7.py are historical compatibility and now live in legacy/code/docgen_eval_scripts; the old m1_semantic.py/m4_*.py/m6_layout.py paths forward to current engines. Do not run score7 as the new evaluator. Old references and research experiments remain for reproduction. No new score5 CLI in this migration. After changes append a history record and update HANDOFF. Tests must actually run before claiming validation.

## M3 expanded-v4 reporting
Delegate to M3's mandatory reporting contract (section 6). Preserve per-page/scope A/B, worst node/edge, edge MAE/alignment, order comparable/reversals/margin transitions, occupancy, aspect ratio, unresolved role/page evidence and complete versus conditional status. Name affected roles and pairs even when mean B is high. No document-level multipage aggregate, no partial scores for M4 eligibility, M3 itself does not calculate M4/M5. Active M3 engine remains unchanged; 84/84 frozen pair replays match, not fresh independent reading.

## M4 v4.2 reporting
Load the current M4 skill and invoke its integrated calculator, not v4/v4.1 separately. Retain raw metric_id M4_diversity_v4_2, status default_research, production_status design_pending, score null; all per-axis pair/set evidence, profile scope, coverage, eligibility and duplicate bounds. Do not infer near-duplicate thresholds from prior pilots or missing data. Record independent gate evidence and actual execution.
