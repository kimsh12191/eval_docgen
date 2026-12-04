# M2 v4 — Local Spatial Structure Preservation (2026-12-05 KST)

## 1. Objective
M2 compares the within-region spatial arrangement of matched semantic fields (A) and fine-grained physical partition of tables/forms (B). M1 measures semantic existence/roles; M3 measures page-level region positions. M2 is reproduction similarity, not document quality or acceptance. M1-high/M2-low may be useful diversity. User's priority is detailed rowspan, colspan, irregular row-specific subdivisions, empty cells and local separators. Preserve both A and B, do not average.

## 2. Related work and reuse
- [LayoutGMN, CVPR 2021](https://openaccess.thecvf.com/content/CVPR2021/html/Patil_LayoutGMN_Neural_Graph_Matching_for_Structural_Layout_Similarity_CVPR_2021_paper.html): semantic/geometric nodes and pairwise relative geometry on a directed complete graph; learned GMN triplet model. Reuse the representation, not the trained model or similarity function. Fixed semantic IDs prevent score-maximizing remapping. Primary PDF direct retrieval failed; indexed primary excerpts and abstract inspected.
- [CARTE](https://github.com/naver-ai/carte): matched-cell adjacency counting, parameter-free matching in its original implementation. Reuse adjacency notion only; current overlap-based correspondence is different and threshold-dependent. Not an official CARTE reproduction.
- [GriTS](https://arxiv.org/abs/2203.12555): 2D grid similarity over topology/location/content. Prior repository GriTS scores used for comparison.
- [TEDS-Struct](https://github.com/ibm-aur-nlp/PubTabNet/blob/master/src/metric.py): tree edit distance with text ignored; reviewed, not executed. HTML nesting is not a unique visible partition; compare later on canonical visual structure.
- Existing physical v2: unique physical cell counts and normalized overlap components, conditional geometry. Retained as cell F1 baseline. New B also counts adjacency of 1:1 preserved cells. No M1 5% error penalty transferred.

## 3. Candidate calculation
### M2-A
Freeze region identity and correspondence based on M1 and visual evidence, before looking at coordinates. Use same anchor convention on both sides. The pilot uses visible label centers (not measured slot bounding boxes). Normalize x and y to the matched local region/band frame independently. For paired node i: n_i=1-||p_i-q_i||_inf. For all matched unordered pairs i,j: r_ij=1-min(1,||(p_j-p_i)-(q_j-q_i)||_inf). Score A=min(mean node, mean pair, mean explicitly grounded semantic edge score if supplied). An actual semantic edge's spatial vector is measured only if both endpoint positions are grounded; no new semantic match. All-pair relation is a spatial relation, not M1's semantic Edge. Report coverage and worst displacement; missing matched nodes excluded and coverage flagged. Region and sub-band definitions matter; fixed region frame cannot be fitted to maximize score. A single pair relation may receive zero due to clipping. Current implementation measures label centers only, not field sizes or value-slot positions. Actual image A has no full M1 edge export: explicit semantic-edge functionality tested only on constructed fixture. No claim of complete M1 integration. Independent anchor extraction and label vs slot choice remain open.
### M2-B
Read visible anonymous physical cells including empty cells and spans; ignore values. Identical partitions use exact span-index mapping. Otherwise build components of overlap/min(area) >= .5 under independently normalized region axes, as v2. Only 1:1 components count as preserved cells. B_cell=2*matched_cells/(n_ref+n_cand). Directional edges right/below count once per touching cell pair, excluding internal same-cell lattice borders. B_adj=2*matched_edges/(e_ref+e_cand) with one consistent preserved-cell mapping. B_structure=min(B_cell,B_adj) when adj applicable. Geometry=1-mean absolute normalized bbox edge displacement among preserved 1:1 cells, reported separately with coverage; **not combined into B_structure**. A region with no cells on both sides is N/A; grid→non-grid is representation change (0 structure) only if visually established, not for obscured/unknown regions. Record all merge/split/repartition components, number of affected cells, conditional coverage, max geometry deviation. Current correspondence uses uncalibrated .5 overlap; exact threshold ties abstain; large shifts can cause false merges even away from ties. Adjacent-edge penalties depend on graph degree; not necessarily equally severe for a horizontal/vertical edit. Distinguish count of affected cells and structural events.
### Repeated records
Only if explicitly designated as variable repeated rows based on source task semantics, collapse homogeneous within-row partition patterns to one template row (no rowspan crossing or spanning repeat rows, no exceptional partition). Report original instance score as diagnostic; template geometry unscored (ordinal row heights cannot serve as geometry). Different counts plus irregular pattern => null template, raw instance diagnostic. Never collapse fixed mandatory blank rows or unique headers/totals. The pilot health record-row control assumes the row count is permitted; if not, raw score applies. This policy is limited and unvalidated on mixed repeated bands.

## 4. Image pilot
Actual selected existing PNGs were directly reviewed in the same conversation, with approximate rounded manual coordinates and physical grids. No new independent model calls; controls known. 13 region comparisons, not 13 independent documents. Several examples share images. A covers selected labels only, B covers selected table/section. No full-document aggregation. Source and candidate paths, approximate anchors, grids, observed findings and scores in visual_inputs.json and results/visual_pilot.json. For unchanged structures identical rounded coordinates were reused where visually justified; not a precision test. A all-pairs relation only on images. Prior M1 context informs identity, no actual complete M1 JSON passed. Images and previous review provenance in ../m2_gpt_v1/casebook.json. No DOM inputs in visual pilot.

| Case | A | B cell | B adjacency | B structure | B conditional geometry | Scope |
|---|---:|---:|---:|---:|---:|---|
| health_values | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 자격내역 표: A=5개 헤더, B=표 전체 |
| health_merge | 1.000 | 0.962 | 0.917 | 0.917 | 1.000 | 자격내역 표: A=헤더, B=표 전체 |
| health_blank_split | 1.000 | 0.963 | 0.934 | 0.934 | 1.000 | 자격내역 표 crop: A=헤더, B=전체 표 |
| health_merge_header | 0.978 | 0.962 | 0.947 | 0.947 | 1.000 | 자격내역 표 crop: A=헤더, B=전체 표 |
| health_move | 0.985 | 1.000 | 1.000 | 1.000 | 0.999 | 자격내역 표: A=헤더, B=표 전체 |
| health_repeat | 0.998 | 1.000 | 1.000 | 1.000 | — | A=헤더 band, B=동형 반복 body (정상 반복 허용 가정) |
| building_header_split | 0.969 | 0.875 | 0.837 | 0.837 | 1.000 | 공용부분 crop: A=제목+5개 열 헤더, B=표 전체 |
| building_card_identity | 0.635 | 0.000 | — | 0.000 | — | 건물 표시 6개 라벨; 가로 격자 대 세로 KV |
| building_card_common | 0.932 | 1.000 | 1.000 | 1.000 | — | 공용부분 열 헤더+반복 body; 제목·여백 footer 제외 |
| building_card_owner | 0.909 | 0.400 | 0.308 | 0.308 | 0.982 | 소유자현황 헤더+1개 데이터행 |
| opus_gov | 0.987 | 1.000 | 1.000 | 1.000 | 0.990 | 일반건축물대장 상단 비정형 5행; A=선택 8개 라벨 |
| haiku_salary | 0.996 | 1.000 | 1.000 | 1.000 | 0.998 | 근무처별 소득명세 표; A=선택 6개 라벨, B=해당 표 |
| haiku_top | — | — | — | — | — | 상단 정보 영역 |

Findings:
- Values unchanged in physical sense: A/B=1 on health header/table. Moving same table: B=1, A=.985 due to ~0.5 px relative rounding in a narrow header frame; formula exact translation/scale fixture=1. Not evidence of a calibrated noise floor.
- Blank cell split: A=1, B=.934 vs cell-only .963. Header split: B=.837 vs .875; four added physical cells, one split group. This is original user priority.
- Health date merge: A=1 on headers, B=.917 vs .962. Cannot claim actual value instance anchors unaffected because not checked.
- Same semantic identity fields moved from horizontal grid to vertical KV: A=.635, B representation-change 0. Common property table keeps five columns despite 3→4 rows: template B=1, A=.932 for column layout change; template geometry not evaluated. Owner table changes 4→6 columns: B=.308 but overlap alignment may overcount splits, thus provisional rather than gold structural severity.
- Real Opus general building upper grid A=.987, B=1 with geometry=.990. Real Haiku withholding salary table A=.996 B=1; upper overlapping region both unknown. High score in one region cannot certify entire document.
- Same-grid semantic swap A=0 B=1 only on constructed fixture, not a new rendered control. Pure geometry-only fixture B structure=1, geometry=.938; geometry is a separate output, so do not interpret B_structure as complete geometry score. Exact scale/translation fixture A=1. Repeat anomaly yields null template, not a false pass. See fixtures.json.

## 5. Controlled score-only validation
25 existing actual rendered HTML mutation conditions across health insurance, building register and collateral agreement. Recompute on frozen privileged DOM control grids only, never official image reads. Source/candidate oracle blob SHAs and grids saved in three batches. Compare prior GriTS and physical cell v2 to adjacency-aware B. 25/25 affected source/candidate counts equal mutation manifest, 25/25 event-group counts equal k. 9/9 severity ladders strictly decrease. All scores conditional on correct input structure; this is not a new independent reader test. Prior 59 raw image reads are historical, not re-executed with new metric.

| Case | GriTS | Cell v2 | New B structure | Event groups |
|---|---:|---:|---:|---:|
| health_insurance_qualification__merge_horizontal__k1 | 0.975 | 0.962 | 0.947 | 1 |
| health_insurance_qualification__merge_horizontal__k3 | 0.925 | 0.883 | 0.846 | 3 |
| health_insurance_qualification__merge_horizontal__k6 | 0.850 | 0.757 | 0.694 | 6 |
| health_insurance_qualification__merge_vertical__k1 | 0.975 | 0.962 | 0.947 | 1 |
| health_insurance_qualification__merge_vertical__k3 | 0.925 | 0.883 | 0.853 | 3 |
| health_insurance_qualification__merge_vertical__k6 | 0.907 | 0.757 | 0.726 | 6 |
| health_insurance_qualification__split_further_horizontal__k1 | 0.830 | 0.963 | 0.934 | 1 |
| health_insurance_qualification__split_further_horizontal__k3 | 0.567 | 0.892 | 0.797 | 3 |
| health_insurance_qualification__split_further_horizontal__k6 | 0.392 | 0.791 | 0.649 | 6 |
| building_register__merge_horizontal__k1 | 0.967 | 0.930 | 0.875 | 1 |
| building_register__merge_horizontal__k3 | 0.900 | 0.780 | 0.658 | 3 |
| building_register__merge_horizontal__k6 | 0.800 | 0.526 | 0.371 | 6 |
| building_register__merge_vertical__k1 | 0.967 | 0.930 | 0.889 | 1 |
| building_register__merge_vertical__k3 | 0.900 | 0.780 | 0.675 | 3 |
| building_register__merge_vertical__k6 | 0.873 | 0.526 | 0.389 | 6 |
| building_register__split_original__k1 | 0.867 | 0.875 | 0.837 | 1 |
| building_register__split_original__k2 | 0.733 | 0.769 | 0.689 | 2 |
| collateral_agreement__merge_horizontal__k1 | 0.957 | 0.927 | 0.907 | 1 |
| collateral_agreement__merge_horizontal__k3 | 0.886 | 0.769 | 0.648 | 3 |
| collateral_agreement__merge_horizontal__k6 | 0.717 | 0.500 | 0.375 | 6 |
| collateral_agreement__merge_vertical__k1 | 0.931 | 0.927 | 0.827 | 1 |
| collateral_agreement__merge_vertical__k3 | 0.866 | 0.769 | 0.648 | 3 |
| collateral_agreement__merge_vertical__k6 | 0.774 | 0.500 | 0.338 | 6 |
| collateral_agreement__split_original__k1 | 0.943 | 0.909 | 0.825 | 1 |
| collateral_agreement__split_original__k3 | 0.829 | 0.750 | 0.591 | 3 |

Health single horizontal/vertical merge both .947; six horizontal .694 versus vertical .726 despite both changing 12 original cells. The new adjacency term magnifies differences in local connectivity. This is an interpretable tradeoff, not proof that adjacency is better calibrated. GriTS heavily over-penalizes global grid refinement (health split k1 .830 vs new .934). Cell-only remains useful. Do not apply arbitrary 5% cap from M1; low M2 means different structure, not semantic failure. Need held-out matched perceptual judgments before final aggregation and sensitivity policy.

## 6. Status and decisions
Implemented executable JS region comparator and saved reproducible input/output artifacts. Adopt candidate A/B research definition and expose **experimental opt-in** skill path; keep legacy default, M4 downstream and document aggregation unchanged until independent full-coverage reading and region pairing validated. User requested development and actual image evaluation, not silently reversion of existing workflows. Report candidate scores as M2_local_ab_v1, not older v1/v2 or M1. No new default score, no automatic quality gate. Remaining: full 24 model generations, independent VLM anchor/region extraction, actual M1 edge mapping, geometry/slot anchors, mixed repeat bands, actual CARTE/TEDS execution, cross-size/shape and local displacement calibration, symmetry and correspondence robustness, downstream usefulness. 13 scoped cases are feasibility evidence not full validation.

## 7. Reproduction and artifacts
Copy of experimental engine frozen in this folder (same Git blob as skill script); Node 18+ `node m2_local_ab.cjs visual_inputs.json recomputed.json`. Exact algorithm executed in connected environment; CLI wrapper not independently tested on a checkout. `results/controls_01.json` through `03` contain frozen inputs and outputs. `comparison.html` includes original and candidate images via relative paths; no image files duplicated. Earlier casebook preserved in m2_gpt_v1. See README for index. 
