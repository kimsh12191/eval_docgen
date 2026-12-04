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
| M2 Local | docgen-m2-local | experimental physical-cell v2; explicit GriTS v1 comparison retained |
| M3 Global | docgen-m3-global | experimental role-anchored v2; explicit occupancy v1 comparison retained |
| M4 Diversity | docgen-m4-diversity | workflow/spec; official calculator pending |
| M5 Robustness | docgen-m5-robustness | workflow/spec; official calculator pending |

Locate skills/<name>/SKILL.md at repository root, or use a host's skill discovery by exact name. If no explicit skill loader exists, open the file and follow it directly. A skill is a reusable workflow, not a guaranteed programmatic subagent API. Load only requested workflows and necessary dependencies. M4 depends on M1/M2/M3, M5 on M1. Follow their current execution boundaries; do not improvise a pending metric.

## Shared inputs and provenance
For M1, pass source page images and generated HTML to the dedicated skill, with optional genuine labels/task instructions. The skill derives its contract internally from source roles and HTML analysis, then renders and reads the candidate. Do not require the user to prepare contract.json. Static HTML cannot substitute for rendered-image evidence. Retain preparation status, scope uncertainties and annotation provenance alongside the score.

The M1 image reader first emits raw source/candidate observations (literal fields, local groups and separately evidenced interpretations), without canonical contract IDs or expected targets. The dedicated skill then aligns these observations and HTML declarations before preparing calculator JSON. Do not skip directly from images to expected-ID facts. Preserve raw evidence, alignment uncertainty and shared-evidence provenance.

Track source ID, frozen input ID, template/candidate/render ID, task intent (reproduce/diversify/stress), reader version, actual rendered pages, independent reads, annotation scope and artifact paths. Preserve original evidence. M1 training-data mode freezes a task contract and compares independent image reads with genuine labels. Freeze expected values only in explicit source-fidelity mode. Do not migrate M4/M5 gates without revalidation. Each metric reads its needed evidence separately. Hide labels and expected values from independent readers; disclose nonblind reading. Generation supplies actual renders. Missing evidence is not a pass. No automatic approval.

## Collect and report
M1 training-data v2 reports semantic_elements, semantic_relations and image_label_agreement separately. Carry all three plus preparation status. Label F1=1 does not override a missing role or wrong ownership relation. Missing relation evaluation is not an overall pass. required_structure is a compatibility alias of semantic_elements, not an additional metric. Do not call image-label F1 an overall Semantic score.

Use metric_schema_version: "docgen-5-v1". Collect each requested skill's actual JSON as M1_semantic, M2_local, M3_global, M4_diversity, M5_robustness. Keep raw engine result/IDs and score scope; the outer key is the current metric name. Do not rename historical results. For pending official calculations record design_pending and score null; for unrequested metrics omit or explicitly mark not_run. For measured results report status, denominators, scope, coverage, failure reasons and artifact references. Do not average metrics. Do not claim KIE training benefit.

Existing scripts/score7.py and metrics7.py are historical compatibility; the old m1_semantic.py/m4_*.py/m6_layout.py paths forward to current engines. Do not run score7 as the new evaluator. Old references and research experiments remain for reproduction. No new score5 CLI in this migration. After changes append a history record and update HANDOFF. Tests must actually run before claiming validation.
