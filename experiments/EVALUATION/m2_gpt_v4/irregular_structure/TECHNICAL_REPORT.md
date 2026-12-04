# M2-B v4.2 — Fine-grained Irregular Table Structure Similarity

2026-12-05 KST. Experimental candidate metric ID `M2_B_aligned_detail_v1`. The v4 folder name is research history; this is not a validated replacement of the repository's legacy default M2. A/B remain separate. This extension targets fidelity to distinctive source table partitions, not generic generation quality.

## 1. Problem and hypotheses
A grid can look similar while losing local row/column partitions, partial boundaries, irregular rowspan/colspan, or empty cells. Conversely a changed width is not necessarily a partition error. H1: same logical partition under monotone axis warps and ID renaming stays 1. H2: matched axes reveal single split/merge, including empty cells and unchanged total cell count. H3: progressive simplification lowers overall and distinctive-feature similarity. H4: distinctive detail should not disappear in a large inventory of ordinary cells. H5: detailed diagnostics should not catastrophically collapse the whole score for one edit. These are scoped hypotheses, not independent reader accuracy.

## 2. Related research and reuse
- [GriTS (Microsoft)](https://arxiv.org/abs/2203.12555): two-dimensional grid alignment and topology/location/content distinction. Previous GriTS results retained, not reimplemented in this step.
- [CARTE](https://github.com/naver-ai/carte): matched cell adjacency and a parameter-free correspondence method in the original. Retain adjacency concept; our explicit evidence-axis mapping is different. Original CARTE was not executed.
- [Split, Embed and Merge (SEM)](https://arxiv.org/abs/2107.05214): split potential separator lattice and merge atomic grids into logical physical cells; logical span vs physical bbox distinction. Borrow representation, not training/model.
- [Deep-learning and graph-based approach to table structure recognition](https://snu.elsevierpure.com/en/publications/deep-learning-and-graph-based-approach-to-table-structure-recogni/): planar graph faces as cell regions, junction confidence/line fields. Motivates separator junctions; no claim that the authors propose our evaluation score.
- [TSRNet](https://www.sciencedirect.com/science/article/pii/S0031320322004265): jointly models cell detection and relation parsing for tables/forms including sparse/no rulings, empty cells, spans. Supports need for visual structure parsing, not evaluation validity.
- [TEDS-Struct](https://github.com/ibm-aur-nlp/PubTabNet/blob/master/src/metric.py): tree edit structural comparison. Not executed; different markup can express the same visible partition.

Sources inspected via public abstract/indexed primary material; no full-paper reproduction. No evidence of a standard universal weight for irregular features. Do not invent calibrated importance.

## 3. Algorithm
1. Freeze corresponding region and observed physical cells, including blank cells. Each rectangular cell has ID and spans in ordered atomic x/y axes. A grid is a physical partition, not a text matrix; invisible inferred boundaries require evidence or unknown.
2. Establish explicit, order-preserving axis correspondence **before scoring**. Source and candidate x/y arrays map to a common integer lattice. Shared endpoints required; unmatched interior axes are represented as inserted/deleted positions. Equal counts alone are insufficient; never optimize correspondence to increase scores. On known DOM mutation controls only, exact original coordinate union is justified by construction. On generation probes, same visible row roles and known column/separator roles support provisional mapping. Missing/ambiguous map yields null. Not an automatic axis discovery algorithm.
3. Lift each physical cell to its integer rectangle on the common lattice. Match identical rectangle footprints exactly, independent of pixel widths/heights. Only identical footprint counts as preserved. Build directed adjacency right/below across cell boundaries, deduplicate each cell pair/direction. Reuse a single matched-cell map for edge TP.
4. Compute cell F1 and adjacency F1, structure=min(available F1s). Connected components of positive shared lattice occupancy give merge/split/repartition events (not edit cost or business severity). Report number of unmatched cells and events independently.
5. Geometry: normalized bbox edge displacement on exact preserved cells using **original image axes**, not common lattice. Geometry=1−mean absolute displacement over 4 bbox coordinates and matches; report coverage. No match => null. Keep separate from structure. A pure axis warp can reduce geometry without changing structure.
6. Detail: convert cell partition to separator occupancy. At each internal x/y axis find maximal contiguous runs of boundary between different cell IDs. A partial run is a nonempty maximal run that does not extend across the full orthogonal table dimension; represent by (orientation, axis ID, start, end). T junction is an internal crossing of degree 3, with (x,y,up,right,down,left) direction mask. Only topology of observed/inferred logical partition, not literal stroke quality. Exclude full-through ordinary lines from partial-run inventory and degree-4 intersections from T inventory. Compare sets under the same axis map with TP/FP/FN, precision, recall, F1. Both empty => N/A; one empty => F1 0, source recall undefined if source empty. Also report all-runs overlap as diagnostic. Exact run endpoints can be brittle; a split changes several motifs. Full-width/height regular-axis insertion may not be an irregular feature, but cell/adjacency scores still capture it.
7. Do NOT take min of detail F1 and global structure. Keep structure, geometry, partial-run and T-junction diagnostics with counts. They are correlated views of the same partition, not independent error counts. No score cap, no combined A/B scalar. Known differences remain visible even at high global F1. Repeat-row policy stays in earlier opt-in A/B implementation; this aligned comparator evaluates explicit instance scope, and does not silently collapse rows. Template-level integration and irregular repeat bands remain open.

## 4. Data and execution
- 25 historical actual HTML rendered mutation conditions from three forms (health insurance, building, collateral), reusing frozen privileged DOM grids with known axes. Separate from visual reader tests.
- 24 actual generated candidates (nine forms, 33 PNGs), one previously read representative region per form. 20 aligned scoped scores, two N/A non-grid, withholding Haiku unknown due overlap, withholding Opus axis unresolved because earlier notes conflict. No new independent image reads; frozen approximate reads and correspondence evidence reused. Prior observed grids may be wrong. All prior scores preserved.
- 31 constructed conditions derived from four actual source grids (building, collateral, pension, general building), plus regular-grid counterexample: split original spans, warp axes, relocate equal-count partition, add ordinary rows. These are **synthetic grid mutations**, not new rendered document images. The casebook draws their partitions as SVG and separately links actual PNGs for existing real cases.
- All computations executed by exact JS functions in the connected tool environment. SHA provenance and inputs saved. Tests compare reversed fixed maps, renamed IDs, exact shared axis union, and monotonic ladders.

## 5. Results
### 5.1 Controlled rendered-grid regression
25/25 affected cell counts match mutation provenance; 25/25 event counts match k. 9/9 overall structural ladders strictly decrease, 9/9 detail ladders nonincreasing (ties possible, not strictly monotonic). Symmetric numeric results 76/76 with reversed explicit map; ID relabel 76/76. Redundant lattice subdivision without cell changes preserved 1; missing map yields null; invalid axis order/size rejected in test. These tests check conditional math, not correct discovery of axis correspondences.

| Case | v4 overlap B | aligned B | partial-run F1 | T-junction F1 | Geometry | events |
|---|---:|---:|---:|---:|---:|---:|
| health_insurance_qualification__merge_horizontal__k1 | 0.947 | 0.947 | 0.000 | 0.000 | 1.000 | 1 |
| health_insurance_qualification__merge_horizontal__k3 | 0.846 | 0.846 | 0.000 | 0.000 | 1.000 | 3 |
| health_insurance_qualification__merge_horizontal__k6 | 0.694 | 0.694 | 0.000 | 0.000 | 1.000 | 6 |
| health_insurance_qualification__merge_vertical__k1 | 0.947 | 0.947 | 0.000 | 0.000 | 1.000 | 1 |
| health_insurance_qualification__merge_vertical__k3 | 0.853 | 0.853 | 0.000 | 0.000 | 1.000 | 3 |
| health_insurance_qualification__merge_vertical__k6 | 0.726 | 0.726 | 0.000 | 0.000 | 1.000 | 6 |
| health_insurance_qualification__split_further_horizontal__k1 | 0.934 | 0.934 | 0.000 | 0.000 | 1.000 | 1 |
| health_insurance_qualification__split_further_horizontal__k3 | 0.797 | 0.797 | 0.000 | 0.000 | 1.000 | 3 |
| health_insurance_qualification__split_further_horizontal__k6 | 0.649 | 0.649 | 0.000 | 0.000 | 1.000 | 6 |
| building_register__merge_horizontal__k1 | 0.875 | 0.875 | 0.750 | 0.875 | 1.000 | 1 |
| building_register__merge_horizontal__k3 | 0.658 | 0.658 | 0.500 | 0.750 | 1.000 | 3 |
| building_register__merge_horizontal__k6 | 0.371 | 0.371 | 0.500 | 0.750 | 1.000 | 6 |
| building_register__merge_vertical__k1 | 0.889 | 0.889 | 0.889 | 0.941 | 1.000 | 1 |
| building_register__merge_vertical__k3 | 0.675 | 0.675 | 0.889 | 0.941 | 1.000 | 3 |
| building_register__merge_vertical__k6 | 0.389 | 0.389 | 0.889 | 0.941 | 1.000 | 6 |
| building_register__split_original__k1 | 0.837 | 0.837 | 0.000 | 0.667 | 1.000 | 1 |
| building_register__split_original__k2 | 0.689 | 0.689 | 0.000 | 0.000 | 1.000 | 2 |
| collateral_agreement__merge_horizontal__k1 | 0.907 | 0.907 | 0.833 | 0.941 | 1.000 | 1 |
| collateral_agreement__merge_horizontal__k3 | 0.648 | 0.648 | 0.833 | 0.941 | 1.000 | 3 |
| collateral_agreement__merge_horizontal__k6 | 0.375 | 0.375 | 0.727 | 0.800 | 1.000 | 6 |
| collateral_agreement__merge_vertical__k1 | 0.827 | 0.827 | 0.923 | 0.941 | 1.000 | 1 |
| collateral_agreement__merge_vertical__k3 | 0.648 | 0.648 | 0.833 | 0.875 | 1.000 | 3 |
| collateral_agreement__merge_vertical__k6 | 0.338 | 0.338 | 0.833 | 0.875 | 1.000 | 6 |
| collateral_agreement__split_original__k1 | 0.825 | 0.825 | 0.667 | 0.750 | 1.000 | 1 |
| collateral_agreement__split_original__k3 | 0.591 | 0.591 | 0.667 | 0.500 | 1.000 | 3 |

### 5.2 Actual generated candidate regression
| Case | v4 overlap B | aligned B | partial-run F1 | T-junction F1 | Geometry | events |
|---|---:|---:|---:|---:|---:|---:|
| gov_building/gen_opus/land_building_band | 1.000 | 1.000 | 1.000 | 1.000 | 0.994 | 0 |
| gov_building/gen_haiku/land_building_band | 1.000 | 1.000 | 1.000 | 1.000 | 0.996 | 0 |
| gov_building/gen_sonnet/land_building_band | 1.000 | 1.000 | 1.000 | 1.000 | 0.997 | 0 |
| gov_withholding/gen_opus/payer_income_identity | 1.000 | — | — | — | — | — |
| gov_withholding/gen_haiku/payer_income_identity | — | — | — | — | — | — |
| gov_withholding/gen_sonnet/payer_income_identity | 0.625 | 0.625 | 0.857 | 0.778 | 0.987 | 2 |
| hana_remittance/gen_opus/applicant | 1.000 | 1.000 | 1.000 | 1.000 | 0.989 | 0 |
| hana_remittance/gen_haiku/applicant | 0.600 | 0.600 | 0.909 | 0.933 | 0.963 | 2 |
| hana_remittance/gen_sonnet/applicant | 0.737 | 0.737 | 0.909 | 0.933 | 0.982 | 1 |
| hana_pension/gen_opus/continuous_instruction | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0 |
| hana_pension/gen_haiku/continuous_instruction | 1.000 | 1.000 | 1.000 | 1.000 | 0.981 | 0 |
| hana_pension/gen_sonnet/continuous_instruction | 0.095 | 0.838 | 0.960 | 0.963 | 0.967 | 1 |
| gov_tax_cert/gen_opus/deferment_table | 1.000 | 1.000 | 1.000 | 1.000 | 0.999 | 0 |
| gov_tax_cert/gen_haiku/deferment_table | 1.000 | 1.000 | 1.000 | 1.000 | 0.999 | 0 |
| gov_tax_cert/gen_sonnet/deferment_table | 1.000 | 1.000 | 1.000 | 1.000 | 0.997 | 0 |
| hana_safebox/gen_opus/first_agent | 1.000 | 1.000 | 1.000 | 1.000 | 0.974 | 0 |
| hana_safebox/gen_haiku/first_agent | 1.000 | 1.000 | 1.000 | 1.000 | 0.989 | 0 |
| hana_safebox/gen_sonnet/first_agent | 1.000 | 1.000 | 1.000 | 1.000 | 0.969 | 0 |
| emp/gen_opus/certificate_subject | — | — | — | — | — | — |
| emp/gen_sonnet/certificate_subject | — | — | — | — | — | — |
| ovs/gen_opus/beneficiary_bank | 1.000 | 1.000 | 1.000 | 1.000 | 0.963 | 0 |
| ovs/gen_sonnet/beneficiary_bank | 1.000 | 1.000 | 1.000 | 1.000 | 0.964 | 0 |
| pay/gen_opus/payment_deduction_main | 1.000 | 1.000 | 1.000 | 1.000 | 0.999 | 0 |
| pay/gen_sonnet/payment_deduction_main | 1.000 | 1.000 | 1.000 | 1.000 | 0.984 | 0 |

Pension Sonnet: prior overlap 0.095 (11 groups), fixed same 14×3 axes gives 0.838 (1 split), detail 0.960 / 0.963 and geometry 0.967. The same logical row/column roles were visible in prior images. The correction is conditional on that observed map; no independent gold. Remittance Haiku B .600, partial .909, T .933: several physical cell changes can leave most motifs, so detail cannot replace cell structure. General building three generation variants: structure and detail 1 for selected observed band, geometry varies. Does not certify entire document.

### 5.3 Synthetic simplification and warp stress
| Case | v4 overlap B | aligned B | partial-run F1 | T-junction F1 | Geometry | events |
|---|---:|---:|---:|---:|---:|---:|
| building/identity | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0 |
| building/warp_only | 1.000 | 1.000 | 1.000 | 1.000 | 0.884 | 0 |
| building/simplify_1 | 0.837 | 0.837 | 0.000 | 0.667 | 1.000 | 1 |
| building/simplify_1_warp | 0.070 | 0.837 | 0.000 | 0.667 | 0.879 | 1 |
| building/simplify_2 | 0.689 | 0.689 | 0.000 | 0.000 | 1.000 | 2 |
| collateral/identity | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0 |
| collateral/warp_only | 1.000 | 1.000 | 1.000 | 1.000 | 0.869 | 0 |
| collateral/simplify_1 | 0.864 | 0.864 | 0.769 | 0.824 | 1.000 | 1 |
| collateral/simplify_1_warp | 0.049 | 0.864 | 0.769 | 0.824 | 0.865 | 1 |
| collateral/simplify_2 | 0.747 | 0.747 | 0.545 | 0.667 | 1.000 | 2 |
| collateral/simplify_4 | 0.562 | 0.562 | 0.182 | 0.462 | 1.000 | 4 |
| collateral/simplify_7 | 0.333 | 0.333 | 0.000 | 0.000 | 1.000 | 7 |
| pension/identity | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0 |
| pension/warp_only | 1.000 | 1.000 | 1.000 | 1.000 | 0.853 | 0 |
| pension/simplify_1 | 0.800 | 0.800 | 0.700 | 0.727 | 1.000 | 1 |
| pension/simplify_1_warp | 0.000 | 0.800 | 0.700 | 0.727 | 0.849 | 1 |
| pension/simplify_2 | 0.643 | 0.643 | 0.267 | 0.353 | 1.000 | 2 |
| pension/simplify_4 | 0.542 | 0.542 | 0.000 | 0.133 | 1.000 | 4 |
| pension/simplify_5 | 0.504 | 0.504 | 0.000 | 0.000 | 1.000 | 5 |
| gov_building/identity | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0 |
| gov_building/warp_only | 1.000 | 1.000 | 1.000 | 1.000 | 0.825 | 0 |
| gov_building/simplify_1 | 0.892 | 0.892 | 0.571 | 0.800 | 1.000 | 1 |
| gov_building/simplify_1_warp | 0.024 | 0.892 | 0.571 | 0.800 | 0.823 | 1 |
| gov_building/simplify_2 | 0.776 | 0.776 | 0.333 | 0.500 | 1.000 | 2 |
| gov_building/simplify_4 | 0.636 | 0.636 | 0.000 | 0.286 | 1.000 | 4 |
| gov_building/simplify_5 | 0.562 | 0.562 | 0.000 | 0.000 | 1.000 | 5 |
| building/same_cell_count_relocate | 0.659 | 0.659 | 0.000 | 0.400 | 1.000 | 2 |
| building/padding_0 | 0.837 | 0.837 | 0.000 | 0.667 | 1.000 | 1 |
| building/padding_20 | 0.969 | 0.969 | 0.500 | 0.800 | 1.000 | 1 |
| building/padding_100 | 0.993 | 0.993 | 0.500 | 0.800 | 1.000 | 1 |
| regular/one_new_merge | 0.522 | 0.522 | 0.000 | 0.000 | 1.000 | 1 |

- All four simplification ladders decrease strictly in structure and nonincrease in both detail metrics. Full atomic simplification removes all observed partial runs/T motifs but global cell structure still ranges ~.333–.689; topology retains signal for how much ordinary structure survived.
- One split plus nonlinear warp: old B .070/.049/.000/.024, aligned .837/.864/.800/.892. All 4 match their unwarped one-split result in structure and detail; geometry decreases. This addresses the specific geometry-contamination failure **given correct axes**.
- Building equal-count relocation: structure .659, detail .000/.400, two edit components. Count alone would falsely pass.
- Padding 0/20/100 ordinary rows: structure .837/.969/.993, partial .000/.500/.500 and T .667/.800/.800. Padding changes motif context (a previously edge-ending partial line can gain another run); not strictly padding invariant, but far less diluted in this example. A high overall score can hide loss of distinctive source partition. Preserve missing feature coordinates and counts for review.
- Naive min fails: on 100-cell regular grid, one merge yields structure 0.964 but partial/T 0 and naive min 0. A source with no irregular features has undefined detail recall. In building first header split partial-run F1 already 0 although bottom span remains; T gives .667 and additional split gives 0. Exact run matching can saturate. Do not use these as universal acceptance thresholds, nor force them into one scalar.

## 6. Validity conclusion and limits
Representation and conditional calculation: supported for rectangular visible cell partitions, empty cells, rowspan/colspan, row-wise irregular separators, and known geometric warps. H1–H4 supported within frozen controls and synthetic probes; H5 shows direct min aggregation is unsuitable. Not validated: VLM independent visual reading of tiny separators, borderless/inferred boundaries, nested/nonrectangular cells, multi-page and variable row normalization with aligned axes, automatic alignment, empirical human judgment/learning utility, independent gold. New detail scores assess explicit structural motifs, not OCR fidelity, rendering style or true rarity across a corpus. Exact run F1 is a strict diagnostic; T junction is more graded in some cases, not universally superior. User's near-source requirement should be checked by both overall similarity and confirmed missing/extra detail, with geometry separately. No numeric production pass/fail threshold yet. 
Adopt only as opt-in evidence-anchored B calculation with detail diagnostics; no default replacement or M4 change. Legacy overlap outputs can be retained as historical diagnostics, not substituted when axis map unresolved. Need independent reads and adjudicated alignments before promoting.

## 7. Reproduction
`node test.cjs` checks stored frozen cases and regenerates tests; `node replay.cjs` recomputes all stored partitions. CLI wrappers saved but not independently executed in a checkout. All score functions/tests were executed in this session. See [results.json](results.json), [tests.json](tests.json), [summary.json](summary.json), [comparison.html](comparison.html). Actual image links refer to existing repository paths; synthetic grid drawings are not original document renderings.
