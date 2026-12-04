# M1 small-defect atomic verification — Technical note (2026-12-05 KST)

## Research question
Can proposition-level verification inspired by GrAPES (EMNLP 2023) and Davidsonian Scene Graph (ICLR 2024) resolve small field/relationship defects hidden by a high global F1? Distinguish detection, proportional score, and repeatability. A monotone score transform does not improve ranking under noise.

## Method and provenance
Direct image reinspection in the GPT-6.2 conversation. 10 candidate PNGs plus 2 distinct original reference PNGs viewed, using prior-known controls: general building register (0/1/2 removed field labels), collective building register (normal card layout, missing building road-name address, B16 ambiguous relocation), collateral agreement (normal card layout, one role reattachment), payslip (normal, two role swaps). All image paths and blob hashes, English propositions, evidence and answers in pilot.json. Prior paired scores are frozen, not a fresh independent baseline. Questions were authored with prior defect knowledge and answered in the same context, so this is targeted nonblind feasibility, not generalization or reader noise calibration. Two normal cases are self pairs, two are re-rendered controls. Cases share source forms. Only a subset of business fields and relations is checked; no full-document pass. No new trained model or independent endpoint used.

## Question representation
A proposition has stable ID, semantic target, type, dependencies, reference answer, candidate answer and visible evidence. Answers true/false/unknown. Prerequisite false or unknown -> dependent question blocked, not a second independently detected error. Missing node still causes any affected edge to be missing in end-to-end graph metrics. A negative control can legitimately be false (e.g. a blank Building ID value; an identifier under the debtor rather than mortgagor). A visible instance observation is not automatically a normative rule. An observed unexpected classification triggers review; if not supported by explicit trusted rules, abstain. For real generation values and repeated row count may change, therefore never require source-value equality or blindly require every original record to recur.

## Results
| Case | Stored A | Stored B-schema | Stored B-instance (scoped) | Atomic scoped status | Mismatched propositions | Blocked | Review/unknown |
|---|---:|---:|---:|---|---:|---:|---:|
| field0 | 1.0000 | 1.0000 | — | pass | 0 | 0 | 0 |
| field1 | 0.9877 | 0.9877 | — | fail | 1 | 1 | 0 |
| field2 | 0.9750 | 0.9750 | — | fail | 2 | 1 | 0 |
| building_normal | 1.0000 | 1.0000 | — | pass | 0 | 1 | 0 |
| building_missing | 0.9825 | 0.9825 | — | fail | 1 | 2 | 0 |
| mortgage_normal | 1.0000 | 1.0000 | — | pass | 0 | 0 | 0 |
| mortgage_rehome | 1.0000 | 0.9643 | — | fail | 2 | 0 | 0 |
| pay_normal | 1.0000 | 1.0000 | 1.0000 | pass | 0 | 0 | 0 |
| pay_swap | 1.0000 | 1.0000 | 0.8000 | fail | 2 | 0 | 0 |
| building_unknown | 1.0000 | 1.0000 | — | unknown | 0 | 0 | 2 |

72 questions: 55 matches, 8 mismatches, 5 dependency-blocked, 2 ordinary observations, 1 review trigger, 1 unknown. The 8 mismatches are not 8 independent business defects: the mortgage reattachment creates one missing relation and one extra relation; the building address dependency is blocked rather than double-counted. Controls: 4 normal scoped passes, 3/3 one-defect detected, 2/2 two-defect detected, B16 unknown.

| Decision method | One-defect | Two-defect | False alarms on normals | B16 |
|---|---:|---:|---:|---|
| Schema-only threshold 0.98 | 1/3 | 1/2 | 0/4 | pass |
| Schema-only threshold 0.99 | 3/3 | 1/2 | 0/4 | pass |
| Schema-only threshold 0.995 | 3/3 | 1/2 | 0/4 | pass |
| Schema-only threshold 1 | 3/3 | 1/2 | 0/4 | pass |
| Stored v4 scoped decisions | 3/3 | 2/2 | 0/4 | unknown |
| Targeted atomic verification | 3/3 | 2/2 | 0/4 | unknown |

Schema-only threshold is a deliberately incomplete comparator, not the official v4. Even threshold 1 misses payroll instance swaps and B16 ambiguity. The already-existing v4 instance audit also detects the payroll errors and abstains on B16. Thus no measured incremental recall or repeatability improvement over v4 is established. No confidence intervals or population accuracy claims from this small nonblind pilot.

## Cases and findings
1. Blank slots vs field identity: an unlabeled empty cell does not prove Building ID exists. Field-drop 1 still scores 0.987654; the presence proposition is false even though the table geometry survives.
2. Role-specific presence: in the building card without road-name address, the owner address still contains road-form text. That does not recover a distinct building address field. The prerequisite is absent; do not double-count the dependent ownership question.
3. Relation vs values: the collateral agreement contains the same name in both role cards, but the number is now explicitly under debtor. Value equality and generic ID presence cannot certify relation preservation. One schema reattachment, two directional relation findings.
4. Schema vs instance: the payslip headers and item/amount slots are unchanged; base salary is visibly under deductions and national pension under payments. Atomic relation checks confirm both errors, as the existing instance audit already did.
5. Observability: B16 stairs/corridor/elevator row is visibly under exclusive property. A legal correctness claim requires trusted evidence, not merely similarity to a source instance. Keep unknown.

## Decision and next independent test
Adopt the explicit proposition/dependency/evidence format as a targeted verification protocol within M1, not another metric. Keep A/B F1, instance audit, existing fail/unknown semantics; no new threshold, no score amplification. Questions for the full future trial should be generated from frozen source reads, include matched/negative controls, and cover additions via a candidate-derived inventory; source-only questions cannot discover arbitrary extra fields. Freeze scope and dependency graph before candidate evaluation. Compare two arms on identical independent image pairs with randomized IDs and order: v4 direct vs v4 + targeted atomic audit. Use five or more genuinely fresh model calls per arm and pair (not multiple answers from one context), held-out form families, separately adjudicated gold, and report one/two-defect recall, false alarm/unknown/coverage, paired ranking accuracy and repeat score dispersion. Use document-cluster uncertainty; repeats do not increase independent document N. No independent endpoint was available in this session; actual noise floor remains unknown. The 72 questions and 10 candidate cases establish feasibility only.

## References
- GrAPES: https://aclanthology.org/2023.emnlp-main.662/
- DSG: https://arxiv.org/abs/2310.18235
- Better Smatch = Better Parser?: https://aclanthology.org/2022.eval4nlp-1.4/
- BAMBOO: https://aclanthology.org/2021.tacl-1.85/
- Prior analysis: ../graph_matching/small_defect_resolution.md
