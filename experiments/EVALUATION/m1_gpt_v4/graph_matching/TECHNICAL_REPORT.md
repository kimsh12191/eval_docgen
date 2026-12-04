# M1 Semantic Graph Matching — Technical Report (2026-12-04)

## Executive summary
We tested the reusable alignment mechanisms of SGA, PSG-Score and SeSS under the existing M1 v4 objective: preserve document field and relation schemas despite permissible changes in values/layout/record count. The main finding is that endpoint-consistent matching plus local neighborhood refinement fixes specific false passes and order sensitivity of independent edge comparison. Lexical/alias matching is insufficient for open-vocabulary independently read document graphs. Keep VLM semantic judgment; do not replace it with the experimental matcher in production.

## 1. Research questions and hypotheses
- RQ1: Can maximum-weight one-to-one matching preserve the existing scoped scores while disallowing duplicate matching and supporting unmatched fields?
- RQ2: Does a single consistent node correspondence detect topology errors hidden by edge-label bags?
- RQ3: Does neighborhood-aware refinement reduce arbitrary node-order dependence?
- RQ4: Can lexical/alias similarity replace VLM semantic alignment on raw reader observations?
H1–H3 in the parent README remain the image-level hypotheses; this report isolates graph matching, not the full visual reader. The development set and hypotheses were authored in the same session; this is not preregistered or independently adjudicated.

## 2. Related work and actual reuse
| Source | Reused mechanism | Not reproduced |
|---|---|---|
| Wu et al. SGA, HI-AI@KDD 2024, §3.3 | weighted bipartite assignment, separate node/edge analysis | GPT-4o graph generation, actual embedding model, global score |
| Deng et al. PSG-Score, ICCV 2025, §4.2 | graph correspondence and TP/FP/FN/F1 | panoptic segmentation and BERT-based scoring, exact GED procedure |
| Fan et al. SeSS, arXiv:2406.03865, §III | surrounding relation information for refinement | CLIP similarity, original iterative algorithm and learned hyperparameters |

The experiment is inspired by these algorithms, not a reproduction of their scores or benchmarks. SGA text was retrieved; PDF screenshot access failed. PSG method was checked through indexed primary-source excerpts because the full PDF endpoint was inaccessible. SeSS HTML primary text was accessible.

## 3. Experimental material and provenance
- 33 frozen normalized comparison pairs (24 model-generated, 9 prior controls); scores and labels already aligned by the original paired visual audit, so this is regression rather than an independent validity test.
- 4 frozen payroll record-ladder observations; A and B-schema should remain 1 despite instance-role errors. The new matcher does not replace B-instance.
- 21 constructed graph fixtures derived from document schema patterns (remittance, mortgage, withholding, multi-axis, qualifier and ownership ambiguities); labels/aliases and expected outcomes authored in the same session. Includes 2 unregistered semantic alias probes. Not additional rendered image pairs.
- 8 historical v2 raw reader source/candidate pairs (4 forms × V1/V4), including multipage corporate forms. Two projections per pair (literal label and semantic_name); explicit role/group information retained, repeated records collapsed by group and label, fields with missing labels excluded/flagged. These old reads were not regenerated. Projection is intentionally diagnostic; no independently adjudicated correspondence gold. A control intended as normal is not necessarily a perfect render or read.
- All exact input blob SHAs and raw paths in results.json and raw_diagnostic.json. No raw field values were exported by the new experiments.

## 4. Methods
V0 is exact string matching and independent edge triple matching, NOT the original VLM direct alignment baseline. V1 is a lexical character unigram/bigram Dice proxy for SGA-style affinity, threshold 0.62, with Hungarian assignment and dummy unmatched nodes. Objective prioritizes cardinality then affinity. V1b substitutes a fixed, manually authored equivalence table, still with independent edge matching. V2 uses the same equivalences but one role-weighted node mapping for all directed edges. V3 locally swaps assignments among semantically compatible nodes only when role agreement is not reduced and the matched edge count increases. It is a bounded local search, not globally optimal GED or SeSS.

M1-A counts field matches only. B-schema counts directed typed edges under each matching policy. Incomplete evidence is flagged partial; scores in this experiment are scoped probes, not official non-null scores. B-instance and overall B remain separate/uncomputed for these graph projections.

## 5. Results
### 5.1 Constructed fixtures (N=21)
| Method | A exact | B-schema exact | Both exact | MAE A | MAE B |
|---|---:|---:|---:|---:|---:|
| V0_exact | 17/21 | 15/21 | 15/21 | 0.190 | 0.238 |
| V1_lexical | 17/21 | 15/21 | 15/21 | 0.190 | 0.238 |
| V1b_alias_bag | 19/21 | 17/21 | 17/21 | 0.095 | 0.143 |
| V2_endpoint | 19/21 | 17/21 | 17/21 | 0.095 | 0.190 |
| V3_neighborhood | 19/21 | 19/21 | 19/21 | 0.095 | 0.095 |

All five methods reproduce the stored 33 scoped normalized pair scores and four payroll schema scores. This is expected on already-normalized labels and does not demonstrate superiority over the earlier VLM alignment.

### 5.2 Failure cases and mechanism
| Fixture | Expected B | Independent alias edges V1b | V2 | V3 |
|---|---:|---:|---:|---:|
| remit_rehome | 0.750 | 0.750 | 0.750 | 0.750 |
| mortgage_role | 0.667 | 0.667 | 0.667 | 0.667 |
| unseen_alias | 1.000 | 0.000 | 0.000 | 0.000 |
| unseen_bilingual | 1.000 | 0.000 | 0.000 | 0.000 |
| edge_bag_false_pass | 0.500 | 1.000 | 0.500 | 0.500 |
| ambiguous_order | 1.000 | 1.000 | 0.000 | 1.000 |
| qualifier_permutation | 1.000 | 1.000 | 0.000 | 1.000 |
| qualifier_collapse | 0.500 | 1.000 | 0.500 | 0.500 |
Independent triple matches can attach two edges to the same candidate node while pretending both source nodes were preserved; enforcing one mapping exposes this error. Conversely, arbitrary assignment between identical node labels can undercount valid edges. Local refinement fixes the two constructed permutations. Unseen aliases still fail (납부기한/납입마감일 and 수취은행/Receiving bank + 은행코드/Bank routing code), so a fixed alias dictionary is not adequate.

### 5.3 Assignment and reproducibility
200 random matrices (1–5 rows/columns, seeded) were compared with exhaustive partial matching: zero objective mismatches. Across 420 randomized node/edge-order trials on the 21 fixtures, V2 changed scores 38 times; V3 changed zero times. The smaller forward/reverse and reversal diagnostic also found V2 changes in 3/54 cases and V3 changes in 0/54. Neither establishes global invariance for arbitrary graphs or VLM repeatability.

### 5.4 Lexical similarity threshold sensitivity
| Threshold | A exact | B exact | A false high | A false low |
|---:|---:|---:|---:|---:|
| 0.25 | 14/21 | 12/21 | 3 | 4 |
| 0.4 | 15/21 | 13/21 | 2 | 4 |
| 0.5 | 15/21 | 13/21 | 2 | 4 |
| 0.62 | 17/21 | 15/21 | 0 | 4 |
| 0.8 | 17/21 | 15/21 | 0 | 4 |
| 1 | 17/21 | 15/21 | 0 | 4 |
At 0.25, Unit Price/Total Price, Start Date/End Date and the tax hard-negative pair produce false high A. Increasing the threshold avoids these particular false positives but does not recover the four alias fixtures. No lexical threshold is established for real documents.

### 5.5 Raw historical VLM observations
| Form / variant / projection | Fields ref/cand | Exact A/B | Lexical A/B | V3 A/B | Partial |
|---|---:|---|---|---|---|
| building_register/V1/literal | 30/18 | 0.500/0.250 | 0.667/0.417 | 0.500/0.250 | yes |
| building_register/V1/semantic | 30/25 | 0.109/0.036 | 0.618/0.436 | 0.109/0.036 | yes |
| building_register/V4/literal | 30/29 | 0.780/0.508 | 0.983/0.610 | 0.780/0.508 | no |
| building_register/V4/semantic | 30/32 | 0.484/0.323 | 0.806/0.548 | 0.484/0.323 | no |
| collateral_agreement/V1/literal | 25/23 | 0.833/0.292 | 0.875/0.333 | 0.833/0.292 | yes |
| collateral_agreement/V1/semantic | 26/26 | 0.500/0.231 | 0.654/0.269 | 0.500/0.231 | yes |
| collateral_agreement/V4/literal | 25/29 | 0.741/0.704 | 0.815/0.778 | 0.741/0.704 | yes |
| collateral_agreement/V4/semantic | 26/29 | 0.036/0.036 | 0.436/0.400 | 0.036/0.036 | no |
| hana_official_058/V1/literal | 37/36 | 0.849/0.849 | 0.877/0.877 | 0.849/0.849 | yes |
| hana_official_058/V1/semantic | 37/38 | 0.533/0.533 | 0.880/0.880 | 0.533/0.533 | yes |
| hana_official_058/V4/literal | 37/32 | 0.696/0.116 | 0.783/0.116 | 0.696/0.116 | yes |
| hana_official_058/V4/semantic | 37/32 | 0.435/0.116 | 0.870/0.261 | 0.435/0.116 | yes |
| hana_official_049/V1/literal | 43/53 | 0.688/0.146 | 0.771/0.229 | 0.688/0.146 | yes |
| hana_official_049/V1/semantic | 43/55 | 0.367/0.020 | 0.755/0.224 | 0.367/0.020 | yes |
| hana_official_049/V4/literal | 43/28 | 0.563/0.197 | 0.732/0.507 | 0.563/0.197 | yes |
| hana_official_049/V4/semantic | 43/28 | 0.310/0.169 | 0.620/0.394 | 0.310/0.169 | yes |
These numbers are diagnostic, not correctness against gold. Reader field segmentation and owner-role wording vary substantially. E.g. on building_register/V4 literal projection lexical A rises to 0.983 while B remains 0.610; on collateral_agreement/V4 semantic projection exact A/B are 0.036/0.036, lexical A/B 0.436/0.400. This does not prove which matches are correct, but shows that a fixed dictionary plus graph optimization cannot repair unstable semantic representations. Need explicit evidence-backed equivalence adjudication and scope normalization.

## 6. Decision
- Reuse concept: partial one-to-one correspondence, typed directed relations, explicit unmatched, consistent node map, duplicate-node ambiguity review, preserve observed roles and unknown.
- V3 is the best tested structural candidate. Keep it as experimental comparator; do not auto-promote to production, because equivalence model and full real-image end-to-end evaluation remain unverified. The local objective can settle at a non-global optimum or hide an unidentifiable permutation; use evidence/role constraints and abstain where ambiguity matters.
- Do not use lexical/alias-only scores as official M1. Actual pretrained embeddings were unavailable; no claims about their quality. Future: embed semantic labels as candidate retrieval, use VLM to confirm equivalent/non-equivalent/unknown including hard negatives, then one consistent mapping. Compare against original v4 VLM direct alignment on independently annotated held-out form families, with matched-pair/edge precision and recall, H1–H3, unknown coverage, time and token cost.
- Keep B-instance audit. A/B-schema can both be 1 when payroll records are assigned to wrong groups. B16 remains unknown when domain evidence cannot establish the relation. No KIE training benefit claimed.

## 7. Reproduction and files
- run.cjs: experimental engine + 33/4/21 case evaluation. Node.js 18+; run `node run.cjs` in this folder.
- fixtures.json: explicit input graphs and expected scoped scores.
- results.json: actual executed outputs including matched node/edge IDs and provenance.
- raw_diagnostic.json: value-free raw projection graphs, score tables and threshold sweep.
- raw_diagnostic.cjs: reproduces raw projections and threshold sweep from the repository reader files.
- test.cjs / test_results.json: run `node test.cjs` for assignment and permutation checks.
- comparison.html: readable case-by-case results, links to existing actual image pairs where available.
Execution used the exact engine/test JavaScript functions in the connected tool environment; the Node CLI wrapper was written afterward. CLI invocation itself was not independently run in a local checkout. New experiments did not call external VLM or embedding APIs.

## References
- SGA: https://human-interpretable-ai.github.io/assets/pdf/10_SGA_Scene_Graph_Alignment_f.pdf
- PSG-Score: https://openaccess.thecvf.com/content/ICCV2025/papers/Deng_Leveraging_Panoptic_Scene_Graph_for_Evaluating_Fine-Grained_Text-to-Image_Generation_ICCV_2025_paper.pdf
- SeSS: https://arxiv.org/html/2406.03865v2
- Parent research notes: ../scene_graph_reuse.md and ../nlp_semantic_graph.md.
