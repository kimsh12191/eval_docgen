---
name: docgen-eval
description: Orchestrate five metric skills for document generation and KIE training-data evaluation: M1 Semantic, M2 Local, M3 Global, M4 Diversity, M5 Robustness. Select requested metrics, dispatch their workflows and collect evidence-backed JSON results. Do not substitute legacy seven-metric outputs.
---

# Document generation evaluation — orchestrator

Read repository-root docs/metrics.md and history/HANDOFF.md. This skill owns routing, common provenance and reporting only; each metric's dedicated skill owns its reader, inputs and calculation. Do not duplicate their calculation logic.

## Routing
| Metric | Skill (load sibling SKILL.md) | Status |
|---|---|---|
| M1 Semantic | docgen-m1-semantic | standalone calculator, reader validity pending |
| M2 Local | docgen-m2-local | standalone unchanged GriTS engine |
| M3 Global | docgen-m3-global | standalone unchanged Layout IoU engine |
| M4 Diversity | docgen-m4-diversity | workflow/spec; official calculator pending |
| M5 Robustness | docgen-m5-robustness | workflow/spec; official calculator pending |

Locate skills/<name>/SKILL.md at repository root, or use a host's skill discovery by exact name. If no explicit skill loader exists, open the file and follow it directly. A skill is a reusable workflow, not a guaranteed programmatic subagent API. Load only requested workflows and necessary dependencies. M4 depends on M1/M2/M3, M5 on M1. Follow their current execution boundaries; do not improvise a pending metric.

## Shared inputs and provenance
Track source ID, frozen input ID, template/candidate/render ID, task intent (reproduce/diversify/stress), reader version, actual rendered pages, independent reads, annotation scope and artifact paths. Preserve the original evidence. Freeze expected facts once per trusted input; reuse only on identical input and scope. Each metric reads its needed evidence separately. Never expose expected values to a supposedly independent candidate reader. If independent reading is unavailable, disclose. Do not execute generated HTML in evaluator; generation pipeline supplies renders. Missing evidence is not a pass. No automatic approval.

## Collect and report
Use metric_schema_version: "docgen-5-v1". Collect each requested skill's actual JSON as M1_semantic, M2_local, M3_global, M4_diversity, M5_robustness. Keep raw engine result/IDs and score scope; the outer key is the current metric name. Do not rename historical results. For pending official calculations record design_pending and score null; for unrequested metrics omit or explicitly mark not_run. For measured results report status, denominators, scope, coverage, failure reasons and artifact references. Do not average metrics. Do not claim KIE training benefit.

Existing scripts/score7.py and metrics7.py are historical compatibility; the old m1_semantic.py/m4_*.py/m6_layout.py paths forward to current engines. Do not run score7 as the new evaluator. Old references and research experiments remain for reproduction. No new score5 CLI in this migration. After changes append a history record and update HANDOFF. Tests must actually run before claiming validation.
