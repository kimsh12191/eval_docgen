# M2 Local — research plan (2026-12-05 KST)
Status: initial design proposal. Existing official M2 is unchanged. No new measurements in this step.

## Objective and boundary
Evaluate reproduction of within-region physical document structure, independently of information semantics (M1) and page-level placement (M3). M2 is reproduction similarity, not a quality or acceptance gate. A valid different structure can receive low M2 and be useful for M4. First investigate table/form grids; non-table information regions are a separate scope decision, not silently treated as tables. No tables on both sides => not applicable to the grid metric.

## Questions to resolve before choosing formula
- M2-A Topology: physical cells, rowspan/colspan, adjacency and row/column organization. Are equivalent visible partitions scored equally even if the atomic lattice or markup differs?
- M2-B Geometry: relative widths/heights and relative boundaries within a region. Is this an independent useful component rather than a second penalty for topology? Confirm whether geometry should be conditional on preserved cells. Report coverage. Do not average A/B.
- Value changes and text wrapping that do not change physical partitions should not change topology. Translation/scale of the whole table should not change either local score when internal normalized geometry is unchanged. Row count change is a separate policy: raw instance reproduction may change; a template-level repeat-normalized comparison is a candidate requiring evidence, not assumed equivalent. Fixed row count for first controlled comparisons.
- Same anonymous physical grid with fields relocated: M2 physical-only may stay high while M1 may detect role errors. Semantic field identity as a local structural axis is a separate decision, particularly for M4. Do not count it automatically as a physical error.

## Prior results to reuse
Read ../m2_3_validation_v2/REPORT.md and real_html_v3/metric_revision_v4/EXECUTION_LOG.md therein. 25 existing controlled conditions of real HTML tables, 59 prior reader outputs, 17 actual HTML comparison cases. Prior report: v2 correct affected-cell counts in 25/25 privileged DOM conditions; 47/50 candidate image reads agree with known structure. One split in health-insurance table: GriTS .8295, v2 .9630. One pair merge: .9750 -> .9620. Six horizontal/vertical merges v2 both .7568. Do not claim these as new executions or independent validation.
Current v2 uses physical-cell overlap components, uncalibrated threshold .5; topology/geometry entangled in correspondence when shapes differ. M2 v1 GriTS and v2 conditional geometry use different scales.

## Related work to reproduce or compare, not reinvent
- GriTS: https://arxiv.org/abs/2203.12555 and https://github.com/microsoft/table-transformer ; existing bundled engine, topology/location/content; use topology and location only.
- TEDS-Struct: https://github.com/ibm-aur-nlp/PubTabNet/blob/master/src/metric.py ; HTML tree edit similarity excluding text content. Canonicalize from visually observed grid, not privileged candidate HTML for the official image evaluation.
- CARTE: https://github.com/naver-ai/carte ; parameter-free cell matching and matched adjacency counting. Compare official implementation, not assume superior.
- ICDAR cTDaR adjacency: https://cndplab-founder.github.io/cTDaR2019/evaluation.html ; reference baseline.
- Existing physical-cell v2; test merge/split/repartition event counts and overlap threshold. Do not port M1's 5% penalty without checking event unit, scale and reproduction purpose.

## Experiment order and preregistered hypotheses (proposed)
1. Freeze objective and region/row policy; inspect actual complex documents and existing high/low cases. Include merged headers, unequal columns, nested/irregular forms, borderless and multipage tables. Separate non-table scope.
2. H1 invariance: value/text/font/color changes that preserve visible partitions; label renumbering; table translation and uniform scale; topology unchanged by pure internal width/height change. Check real images, no semantic equality inferred from HTML.
3. H2 discriminant sensitivity: merge/split one cell, delete separator, change spanning, row/column rearrangement where observable, geometry-only displacement; no automatic semantic or global penalty. Same topology and geometry with changed content is a negative control.
4. H3 monotonicity and resolution: same table/visual base, 0/1/2/4 distinct structural modifications, vary table size and event type. Compare GriTS, TEDS-Struct, CARTE, physical v2; then only if needed compare explicit event-count penalty or hybrid. Separate a merge event from the number of affected cells and atomic slots. Check equal-size horizontal/vertical changes and split into multiple cells. Geometry sensitivity separately in normalized displacement units, inspect worst local change and coverage.
5. Use frozen visual reads across methods to isolate score behavior, and independently rendered known mutations for evaluation targets. DOM is control provenance, not an official candidate observation. Record image-based reading errors separately; no artificial perfect reader assumed. Reuse prior data first; reserve unseen form families (e.g., from document_gen/docgen_share/docgen/forms) for held-out test. Do not treat previous development cases as holdout.
6. Real model generations: reuse paired catalog (24 model generations and other controlled pairs), add difficult forms, audit high/low, disagreements, missing tables and unknown. Side-by-side HTML with visible source/candidate, cell mapping/overlays, raw scores, edit events, evidence and coverage. Review whether scores mean reproduction similarity rather than perceived quality.
7. After evidence, select/modify official M2 skill, preserve metric ID/version and old artifacts; update router and docs only if adopted. M4 must use an appropriate symmetric structural distance, not blindly invert adjusted penalty or rendering-damage scores. Keep independent reader and downstream KIE validation open if unavailable.

## Artifacts
README/technical report, related-work note, source+candidate manifest (hashes), actual image observations, frozen pairing policy, experiment code and outputs, HTML casebook. Prior M1 research provides the workflow, not a requirement to copy its score formula. Current step only records research plan and existing evidence.

## 2026-12-05 existing image review
[CASEBOOK.md](CASEBOOK.md) · [casebook.html](casebook.html) · [casebook.json](casebook.json). 18 images/11 pairs directly reviewed, 7 old target scores reused, 4 qualitative-only pairs. Key open issues: repeat-row policy, table/KV region representation, pure geometry controls. No new scoring or official skill change.

## 2026-12-05 — 사용자 확인에 따른 M2 평가 목적 개정
M2 = Local Spatial Structure Preservation (국소 공간 구조 보존도). 이전의 Topology/Geometry를 M2-A/B로 두는 초기 제안은 폐기하고 아래 두 평가 축으로 연구한다.
- M2-A Semantic Layout: M1의 확정된 의미 노드/관계 대응을 재사용하여 대응 정보 영역 내부의 상대 위치, 크기, 방향, 정렬, 공간 관계를 비교한다. 의미 관계의 존재 여부는 M1, 영역 전체의 문서상 이동은 M3. 위치 점수를 최대화하도록 의미 대응을 재설정하지 않는다. 실제 label/field slot evidence와 text extent를 구분한다. 미대응/미확인 노드의 coverage를 표시하며 M1 오류와 공간 변화의 혼동을 피한다. 구체적인 좌표 정규화, 반복 행 대응, edge 공간 표현과 산식은 후속 실험으로 확정.
- M2-B Cell Structure: 기존 물리 셀 비교를 계승한다. 특히 rowspan, colspan, 비정형 행별 열 구획, 빈 셀, 국소 separator의 누락/추가, 셀 병합/분할을 민감하게 구분하는 것이 최초 연구 목적이다. Topology와 Geometry는 이 축의 내부 진단이다. 셀의 글자/의미 자체와 페이지 전체 위치는 평가 대상이 아니다. 표가 없는 양쪽은 B not_applicable; 표에서 KV 목록으로 변환한 경우는 구조 변화 후보이며 관측 불가와 구분한다. 기존 GriTS, physical v2와 다른 선행 방법을 비교한다.
- A/B는 평균하지 않는다. M2는 재현 유사도, M4는 다양성 평가이므로 낮은 M2를 무조건 결함으로 해석하지 않는다.
- 독립성 반례: 동일 격자에서 필드 위치 교환(A 감소/B 유지), 빈 셀 추가 분할 또는 병합(A 유지 가능/B 감소), 표 전체 이동(A/B 유지/M3 감소), 값 변경(물리 배치 고정 시 A/B 유지). 기존 이미지 사례집을 활용하고 필요한 반례만 추가한다.
- 우선 M2-B의 상세 셀 구획을 검증하고, M2-A를 M1 graph grounding과 연계해 검증한다. 반복 행의 정상 변화 정책과 세부 산식/감점 강도는 아직 확정하지 않는다. 이 기록은 연구 범위의 확정이며 공식 스킬의 실행 산식 변경이나 검증 완료를 의미하지 않는다.

## Follow-up
Research implementation, image-based scoped experiments and control-grid recalculation are consolidated in [m2_gpt_v4](../m2_gpt_v4/README.md). This v1 directory is retained as initial design history.
