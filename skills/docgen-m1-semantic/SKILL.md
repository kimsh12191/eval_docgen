---
name: docgen-m1-semantic
description: Evaluate semantic field and relation preservation between original and generated document images (M1-A and M1-B). Values and layout may vary. VLM reads and aligns grounded semantic schemas and audits candidate-local record relations. No image-label metric.
---

# M1 Semantic v4 (default)
Read [active v4 specification](references/v4_spec.md), [reader](references/v4_reader.md), [alignment](references/v4_alignment.md). The earlier contract/label calculator is legacy, not the default. Research evidence: [m1_gpt_v4](../../experiments/EVALUATION/m1_gpt_v4/README.md).

1. Obtain all original and generated page images; render HTML/assets if necessary using the available generation environment. Static HTML cannot substitute. Freeze task scope/exclusions and record page provenance. No label or contract required.
2. Use v4_reader.md on each image set; freeze source_observation.json and candidate_observation.json independently if possible. Record if paired context. Do not use form metadata, hidden mutation tags or source values as answers.
3. Follow v4_alignment.md: VLM evidence-backed semantic equivalence, one-to-one correspondence with unmatched nodes, a single consistent role-aware B node map for directed edges, and neighborhood-based disambiguation of equivalent duplicate nodes. Reinspect proposed defects and near-perfect outputs under the small-defect verification protocol; record whether rereading was independent. Produce M1-A field inventory F1 and M1-B schema relation F1 plus mandatory instance-level semantic audit. For repeating records, verify visible actual grouping/qualifier compatibility, not matching original values/counts. Never pass schema-only B when material instance relations are unverified. Report unknown separately and null score where required.
4. Report both A and B with evidence, counts, subcomponents, missing/extra/wrong-role lists, unknowns, alignment method/node mapping, small-defect verification log, and provenance in m1.json; no M1-C, no combined score, no legacy Python script invocation. Use only v4_spec.md aggregation. High F1 never overrides a confirmed defect; unresolved material discrepancies remain unknown. Do not use experimental lexical/alias matching as the official semantic judge. Known semantic defects fail; complete no-defect pass is provisional, not validated or automatic approval.
5. Save raw observations, alignment, output JSON and reviewable visual examples as appropriate. See research folder for actual pilot and limitations. Do not claim unexecuted independent tests or KIE training benefit.

Historical reproduction ONLY: [old contract/annotation spec](references/spec.md) and [legacy source fidelity](references/legacy_source_fidelity.md). Use explicit legacy request and retain historical metric IDs. M4/M5 frozen-value gates need additional validation and are not automatically replaced by v4.
