# M1 score sensitivity — technical report (2026-12-05 KST)

## Decision
Adopt a provisional size-independent edit penalty cap alongside raw proportional scores in M1 v4.1 (score policy edit_cap_p05_v1). Keep existing visual reader, semantic equivalence, graph matching, dependency-aware review, instance audit and uncertainty policy. Retain raw scores for comparisons across documents and historical runs. Do not adopt WL propagation as the default. The 5% coefficient is an engineering choice to expose small confirmed defects, not calibrated to business severity or KIE utility.

## Question and method
User's actual issue is insufficient numerical decrement per confirmed missing field, not only reader reliability. We freeze prior scoped image observations and compare score functions; no new VLM reads. 33 existing image-pair probes (24 generations, 9 controls), 4 field-deletion PNG observations and 4 payroll instance PNG observations, 21 constructed graph fixtures, and 105 synthetic size/topology graph settings (see exact rows in results.json). Reused prior normalized field lists and belongs_to projection, not full graphs for every document. Counts, provenance hashes, code and all outputs retained. Partial cases are descriptive probes, not valid official scores.

### Related work and implementation
- Ki, Kim & Gweon, SEMCAT, Language Resources and Evaluation 60:34 (2026), https://doi.org/10.1007/s10579-026-09914-y , §3.3: canonicalization, Smatch-sharp local overlap, WL refined label global overlap and weighted combination. The authors note larger WL depth can cause near-binary scores, and suggest N=3, alpha=0.5 as a baseline. Our document adaptation uses directed typed joint color refinement over canonicalized node types and multiset overlap of colored nodes/edges, no artificial root, mixed with existing B-schema F1. Depth 1/2/3 and alpha .25/.5/1 evaluated. This is SEMCAT-inspired, not original SEMCAT or AMR standardization.
- Neuhaus & Bunke, Edit distance-based kernel functions for structural pattern classification, Pattern Recognition (2006), https://www.sciencedirect.com/science/article/pii/S0031320306001609 : edit-distance-based similarity motivates a cost-based transform. Our D=FP+FN is the cost of unmatched insertions/deletions under the fixed correspondence, NOT an exact graph edit distance or a reproduction of their kernel. One reattached edge counts one deletion and one insertion (D=2). No double counting across A and B by summing them.
- Candidate cap H=min(raw, q^D), q=.98/.95/.90. For B-instance raw=valid/(valid+invalid), D=invalid; each distinct observable audit check counted once. Compared linear cap max(0,1-.05D) and rational cap 1/(1+D/19); both use min(raw,cap). Pure exponential shown in JSON. No arbitrary assignment of importance weights. A and B remain separate. Unknown/not applicable stays null.

## Results
### Real-image scoped field deletion ladder
| Missing | Raw F1 | H2% | H5% | H10% | Rational5% |
|---:|---:|---:|---:|---:|---:|
| 0 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| 1 | 0.9877 | 0.9800 | 0.9500 | 0.9000 | 0.9500 |
| 2 | 0.9750 | 0.9604 | 0.9025 | 0.8100 | 0.9048 |
| 4 | 0.9487 | 0.9224 | 0.8145 | 0.6561 | 0.8261 |

### Selected frozen image observations
| Case | A raw | A D | A H5 | B-schema raw | B-schema WL mix | B-schema D | B-schema H5 | Partial |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| hana_pension/gen_haiku | 0.7500 | 8 | 0.6634 | 0.7500 | 0.6713 | 8 | 0.6634 | yes |
| gov_building/var_slotdrop30 | 0.7188 | 18 | 0.3972 | 0.7188 | 0.6759 | 18 | 0.3972 | no |
| building_register/V4 | 1.0000 | 0 | 1.0000 | 1.0000 | 1.0000 | 0 | 1.0000 | no |
| building_register/V4_A1 | 0.9825 | 1 | 0.9500 | 0.9825 | 0.8960 | 1 | 0.9500 | no |
| building_register/B16 | 1.0000 | 0 | 1.0000 | 1.0000 | 1.0000 | 0 | 1.0000 | yes |
| collateral_agreement/V4_B8 | 1.0000 | 0 | 1.0000 | 0.9643 | 0.8912 | 2 | 0.9025 | no |
| gov_withholding/var_slotdrop30 | 0.9143 | 9 | 0.6302 | 0.9143 | 0.6919 | 9 | 0.6302 | no |
B16 remains unknown in official B. Numeric schema score alone does not establish instance correctness. All old probes remain scoped, not complete v4.1 results.

### Same single omission, different graph group structure (100 fields)
| Groups | F1 | WL mix depth3/alpha.5 | H5 |
|---:|---:|---:|---:|
| 1 | 0.9950 | 0.4975 | 0.9500 |
| 5 | 0.9950 | 0.8994 | 0.9500 |
| 100 | 0.9950 | 0.9941 | 0.9500 |
WL amplifies a deletion across adjacent nodes. With one role hub the whole connected graph's refined labels change, so the mix halves the local score; with 100 groups the single error is heavily diluted. Not a uniform minimum decrement; group representation choices influence score.

### Invariance, monotonicity and failure modes
All 7 constructed known-equivalent cases and 16 stored complete perfect scoped cases retained 1 for all main candidates. No monotonicity violation in 87 successive deletion comparisons for each tested candidate; linear cap ties 12 times due to zero saturation. These are formula checks conditional on fixed counts/graphs, not new independent reader or semantic correctness tests. At N=20 vs 200, one omission raw=.9744 vs .9975; H5=.95 both. At 10% omissions (2/20 vs 20/200), raw=.9474 both but H5=.9025 vs .3585. This is an intentional absolute defect-count policy, and a complexity bias when evaluating proportional preservation across forms. H5 at D=50 is .076945, D=100 .005921; rational cap gives .27536 and .15966 and may preserve large-error discrimination better. Therefore raw F1 is indispensable; do not compare penalty scores across different form families without stratification. Neither nonlinear policy proves a better ranking for training utility. Unknown evidence cannot be penalized as a confirmed defect. Instance ladder raw .8/.6/.4 unchanged by H5 because raw is already lower. A role reattachment with FP=1 FN=1 gets cap .9025, deliberately two graph edits; not two business defects.

## Adoption scope
Default v4.1 provisional policy: A.raw_score=F1, A.edit_ops=FP+FN, A.score=min(raw_score,.95^edit_ops). B-schema same; B-instance raw validity rate, edit_ops=invalid, score=min(raw_score,.95^edit_ops). B.raw_score and B.score separately take min of applicable raw/adjusted subcomponents with the same unknown/N/A policy. Preserve all original counts, explicit evidence, status and atomic verification. No combined M1 scalar. Metric ID M1_semantic_v4_1, scoring_policy edit_cap_p05_v1, penalty_base=.95; do not silently relabel old v4 outputs. 5% is selected provisionally as moderate target: 2% gives a limited separation, 10% compresses tail faster; no calibrated optimum. Do not use new scores as production acceptance thresholds, or automatically migrate M4/M5. Revert to raw scores or tune policy on future independent held-out human/KIE utility evidence; don't use both policy versions as if on identical scale.

## Remaining
Independent VLM repeatability, false positive/negative rates, independently adjudicated graph equivalence, sensitivity coefficient calibration, multi-page generalization and actual KIE training utility remain unverified. Repeated reads are separate from score math; increasing penalty also magnifies false detections. Run independent image trials and document-level human/learning-utility comparisons before declaring validated.

## Reproduction
`node run.cjs` from this folder in repository checkout (Node 18+). It writes recomputed.json. Exact JS experiment was executed in the connected environment; the local Node CLI wrapper was saved but not independently executed. See results.json (all rows/input SHAs), comparison.html (case review) and ../report_v4.html (prior images).
