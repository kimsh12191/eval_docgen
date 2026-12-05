---
name: docgen-m3-global
description: Evaluate M3 Global role-anchored absolute page geometry and relative region layout using independent rendered-image observations. Default research workflow v4 A/B; independent measurement reliability pending.
---

# M3 Global — default v4 A/B

2026-12-05: use [v4 specification](references/global_ab_v4.md) and [reader and correspondence](references/global_ab_reader_v4.md). [Actual-image pilot, counterexamples and tests](../../experiments/EVALUATION/m3_gpt_v4/README.md). This promotes the existing research calculator, not a claim of validated production measurement.

## 1. Inputs and independent reading
Reference and candidate actual rendered pages in order, or immutable provenance-linked independent observations. Inventory all supplied pages and visible regions; separate full-page inventory from selected business scope. Fix region granularity (captioned sections, parent role, table vs rows). Read each side separately, recording page dimensions and actual pixel xyxy bbox, literal evidence, functional role candidate, parent, uncertainty. No HTML/DOM/expected edit inference. Preserve raw reads and actual independence, model/version, prompt and image provenance. Do not count captions twice or silently assume completeness.

## 2. Freeze correspondence
Load M1 when needed and reuse evidence-backed role matches, not geometry. Assign same role ID only with semantic evidence. Repeated headings need parent context; ambiguous, duplicate, split/merge, missing/extra roles and incomplete inventory remain recorded, no forced match. Fix page and scope before scoring. The calculator accepts matched single-page scopes only; multi-page/reflow correspondence and document aggregation are not implemented. Report unmeasured pages and scope limits, not a whole-document score.

## 3. Calculate
Node 18+, stdlib; input docs/cases contract in v4 specification.
```bash
node <skill-dir>/scripts/m3_global_ab.cjs input.json global_raw.json
```
A: mean role-anchored IoU of page-normalized bboxes; worst IoU and edge MAE. B: mean pairwise relative center-vector similarity, worst edge, edge-alignment diagnostic, order agreement/reversals and margin transitions (provisional .02 margin). Single matched region => B N/A. Missing/extra/unknown/duplicate role or incomplete scope => main A/B null, conditional matched scores separate. Invalid bbox/scope => error. Empty complete scope => N/A. Do not convert uncertain read into 0, invent role or fall back automatically. Untyped occupancy and aspect ratio are diagnostics only.

## 4. Return
metric_schema_version docgen-5-v1, M3_global, raw metric ID M3_global_ab_v4_candidate, per-page/scope A and B, conditional scores, status, full coverage and evidence, raw JSON. Do not average A/B; no full-document scalar, no automatic approval. No Node runtime => not_run. Internal cell structure belongs to M2 and rendering damage to M5.

## 5. Historical comparisons and M4 boundary
Role-anchored v2 (references/identity_v2.md, scripts/m3_identity.py) and typed occupancy v1 (references/spec.md, references/reader_prompt.md, scripts/m6_layout.py) are explicit versioned comparisons, not fallback. M4 stays design_pending; v4 raw A/B may be explored as candidate distances with independently verified eligibility and explicit version. No automatic migration. The eight selected-region pilot pairs and 24 recorded calculator tests do not establish independent reader reliability; 13/17 earlier partial cases remain unresolved. M1 automatic role map, full-page scope, multipage, noise calibration and KIE utility remain open.

## 6. Expanded-v4 mandatory reporting (2026-12-05)
[94-condition evidence](../../experiments/EVALUATION/m3_gpt_v4/expanded_v4/README.md): natural 24 pairs (16 complete selected scopes, 8 partial), 60 raster controls (190/190 checks), 10 multipage sequence conditions (no official document score), 129 PNG paths including historical images. Active engine is identical to experiment engine; 84/84 frozen pair replays match. This is conditional calculation validation, not independent reader validation.

Always expose per scope: A.score, A.conditional_score, A.worst, A.mean_edge_mae, B.score, B.conditional_score, B.worst, B.edge_alignment_similarity, B.order_agreement, B.order_comparable, B.order_reversals, B.margin_transitions, B.margin, coverage, status, occupancy IoU and page aspect ratio. Preserve A.nodes and B.edges/relations in raw JSON. For partial scopes mark all diagnostics as matched-only. Explicitly identify zero-IoU roles, reversed role pairs, and largest alignment/position deviations even when mean B is high. B measures relative centers, not size or edge preservation: centered resizing can leave B=1. Thin or small boxes amplify IoU noise; inspect edge MAE and evidence. No new threshold, weighted sum or auto-pass.

Freeze role granularity and scope before scoring. Keep a sidecar of independently observed inventory, semantic match evidence, unresolved roles and reasons (absent, clipped/unreadable, ambiguous grouping, duplicate or missing read), page identity, completeness and rendering audit. If a required boundary cannot be supported, omit invented bbox and mark complete_scope=false, main scores null. Preserve conditional matched-only outputs. A defensible visible bbox may be measured, with damage separately audited; never extrapolate a clipped true boundary. Do not confuse rendering quality (M5) with M3. For multi-page inputs report missing/extra/reordered/duplicate pages and only evidence-backed page pairs. No document A/B aggregate, no page averaging or oracle-based page IDs in real evaluation. M4/M5 unchanged.

Regression from repository root: `node skills/docgen-m3-global/scripts/replay_expanded_v4.cjs`. Replays frozen annotations, not independent visual extraction. [Record](../../experiments/EVALUATION/m3_gpt_v4/expanded_v4/active_skill_replay.json).
