# 문서 생성 학습데이터 평가 — 5개 지표 (v2)
 
이 문서는 현재 공식 **지표 정의 및 번호 체계**다. 구 7개 지표 번호와 섞지 않는다. 구현 전환은 아직 완료되지 않았다. 기존 실행기와 과거 결과는 [구 7개 지표 명세](../legacy/docs/metrics7_legacy.md)를 기준으로 해석한다. 새 결과 계약에는 `metric_schema_version: "docgen-5-v1"`을 명시한다. 과거 결과의 키만 기계적으로 치환하지 않는다.

## 1. 지표 정의

| 신규 번호 | 이름 / 결과 키 | 평가 목적 | 구 번호(이력용) | 구현 상태 |
|---|---|---|---|---|
| M1 | Semantic / `M1_semantic` | 의미 요소·관계 보존 | 구 M1+M2 (라벨 일치 제외) | v4.1 기본 스킬, 독립 검증 미완료 |
| M2 | Local / `M2_local` | 표 내부 세부 구조 재현 | 구 M4 | v4 A / v4.2 aligned B 기본 연구 스킬; 독립 검증 미완료 |
| M3 | Global / `M3_global` | 문서 전체 배치 재현 | 구 M6 | v4 역할 대응 A/B 기본 연구 스킬; 독립 판독 대응 불안정 |
| M4 | Diversity / `M4_diversity` | 동일 Semantic 조건에서 생성본 간 Local/Global 구조 변화 | 구 M5 | v4.2 기본 연구 계산기; 독립 검증 및 근접 중복 보정 미완료 |
| M5 | Robustness / `M5_robustness` | 값·행·페이지 확장 시 정보 및 렌더링 유지 | 구 M3 | 신규 M1 기반 재검증 필요 |

다섯 지표를 평균하지 않는다. M1은 원본 대비 생성 문서의 의미 구조 단일 후보 평가, M2/M3는 원천 또는 신뢰 기준 대비 단일 후보 평가, M4는 동일 원천·동일 입력 조건의 생성본 집합 평가, M5는 동일 템플릿의 정상/스트레스 인스턴스 평가다.

**2026-12-14 파이프라인 점수 정책 변경 (`defect_curve_v1`, `pipelines/`의 M1·M2·M3 공통).**
- 점수는 결함 수에서만 나온다: `score = 1/(1+α·n)`, α = 1/0.7 − 1. 결함 0개 1.00, 1개 0.70, 2개 0.54, 3개 0.44, 5개 0.32, 10개 0.19 (설정 `scoring.first_defect_score`).
- 판단 보류(unknown)와 null 점수는 없다. 문서 내용 때문에 판단할 수 없는 항목은 결함으로 센다(M1은 재확인에 보내 반박되지 않으면 결함). 모델 호출이 끝내 실패하면 그 쌍은 `eval_error`로 점수 없이 재실행한다.
- 판정은 결함 0개면 pass, 아니면 fail. 비율 점수(F1, 통과 비율, 가중 평균)는 `raw` 진단값으로만 남긴다.
- metric ID: `M1_semantic_v6`, `M3_global_structure_v2`, M2는 `scoring_policy: defect_curve_v1`. 아래의 v4.1(0.95 상한) 결과와 같은 척도로 섞어 쓰지 않는다. 세부 규칙은 각 `pipelines/<metric>/README.md`.
- 지표마다 **종합점수**(`overall`, 세부 결함 합계의 곡선)와 **세부점수**(M1: A·B schema·B instance, M2: A·B, M3: A·B, 각자의 결함 수의 곡선)를 함께 낸다. 한 잘못이 여러 세부점수에 걸치면 합산한다. M1의 B = min(schema, instance)는 없앴다. M1과 M2는 서로 독립된 지표로, 필드 누락·영역 추가는 양쪽에 잡힐 수 있다.
- 2026-12-14 보강: M3는 생성에만 있다고 나온 덩어리를 원본에서 되묻고(원본 판독 누락으로 생긴 가짜 추가 결함 제거), B 관계에 겹침 비율 경계 구간(0.4–0.6)을 둔다. M1은 생성본에 새로 생긴 행도 기록 검사에 넣고, 재확인이 결함 위치를 답한다. M2는 짝지어진 영역 안의 짝 없는 라벨을 재확인에 보내, 반대쪽 이미지에도 있으면(판독 차이) 결함에서 뺀다. 세부점수별 하락·유지 검증은 `python -m pipelines.common.validate`(통합 통제셋 `coverage_matrix.csv` 기준).

## 2. M1 Semantic (v4.1, 기본 스킬)
원본과 생성 문서의 실제 이미지에서 의미 필드와 관계를 VLM이 읽고 대응한다. 값·배치·허용된 반복 행 수는 달라져도 된다. M1-A는 의미 필드 F1, M1-B는 스키마 관계 F1 및 개별 레코드의 의미 관계 감사로 구성한다. M1-B는 두 적용 가능한 점수의 min을 잠정 사용하며, 중요한 관계가 미확인되면 null이다. 근거·누락·추가·잘못된 관계·unknown을 함께 보고한다. 종합 M1 scalar 및 M1-C(이미지–라벨 일치)는 기본 지표에서 제외한다. HTML은 렌더 준비용, 별도 contract 및 기존 Python 실행 불필요. [정본 스킬](../skills/docgen-m1-semantic/SKILL.md) · [v4 명세](../skills/docgen-m1-semantic/references/v4_spec.md) · [연구 및 사례집](../experiments/EVALUATION/m1_gpt_v4/README.md).
2026-12-05 v4.1 기본 점수는 각 적용 가능한 component에서 score=min(raw_score, 0.95^edit_ops); A와 B-schema의 edit_ops=FP+FN, B-instance의 edit_ops=invalid. B는 raw/adjusted 각각 적용 가능한 하위 점수 min. raw_score 및 counts는 반드시 함께 보고하며 미확인/null 규칙 유지. metric ID M1_semantic_v4_1, scoring_policy edit_cap_p05_v1. 5%는 잠정 정책이며 학습 효용으로 보정되지 않았다. [점수 민감도 실험](../experiments/EVALUATION/m1_gpt_v4/score_sensitivity/TECHNICAL_REPORT.md). 과거 v4 raw-only 결과와 동일 척도로 혼용하지 않는다.

v4.1은 현재 기본 평가 절차이지만 독립 측정 타당성 검증은 미완료다. 과거 contract/label 및 --expected 모드는 역사적 재현용. M4/M5의 고정 값·개수 관문은 별도 근거가 필요하며 자동 전환하지 않는다.

## 3. M2 Local

**2026-12-05 현재 기본 연구 구현:** [M2 스킬](../skills/docgen-m2-local/SKILL.md) — A: 동일 의미 역할의 국소 정규화 label-center 및 관계 벡터; B: 증거 기반 공통축 셀 footprint/adjacency F1, 조건부 geometry, partial separator/T-junction 별도 진단. A/B raw ID M2_local_ab_v1 / M2_B_aligned_detail_v1. 축 미확정 null, 대표 영역과 문서 전체를 구분, 합산하지 않는다. [실험](../experiments/EVALUATION/m2_gpt_v4/README.md). 아래 v1/v2는 역사적 비교 전용.
2026-12-04 사용자 요청에 따라 [물리 셀 v2](../skills/docgen-m2-local/references/physical_v2.md)를 추가했다. `m2_physical.py`는 물리 셀의 1:1 보존·병합·분할·재구획을 구분하고 `structure_score`와 영향 셀 수·비율을 함께 출력한다. 새 Geometry는 구조 보존 셀에 한정한 정규화 네 변 위치 오차이며 coverage를 반드시 표시한다. GriTS와 정의·척도가 다르다. 기존 25조건에서 전역 격자 세분화에 의한 분할 과민성을 줄였지만 개발 데이터 재평가이며 자동 합격선은 없다. 새 결과의 metric ID는 `M2_physical_cells_v2`로 명시한다.

아래는 보존된 v1 설명이다.
[M2 Local 스킬](../skills/docgen-m2-local/SKILL.md)의 `scripts/m4_grid.py`, `m4_geometry.py`, `m4_effective.py` 구현을 그대로 유지한다. 익명 물리 격자의 GriTS-Top 및 정규화한 상대 셀 좌표의 GriTS-Loc을 별도로 보고한다. 단일 평균을 만들지 않는다. Geometry에는 Topology 변화가 포함된다. 확인된 훼손에 대한 effective 값은 별도 진단이다. 판독 누락/불완전은 partial, 닫힌 빈 표 인벤토리는 not_applicable. 표가 없는 문서의 일반 Local 표현 및 의미 ID 배치 비교는 미검증 범위다.
[Topology](../legacy/docs/m4_grid.md) · [Geometry](../legacy/docs/m4_geometry.md). 이 파일명 속 m4는 구 번호다.

## 4. M3 Global

**2026-12-05 현재 기본 연구 구현:** [M3 스킬](../skills/docgen-m3-global/SKILL.md) — 역할 고정 A: page-normalized region IoU 평균; B: pairwise 상대 중심 벡터 유사도, order reversal 및 margin 진단. raw ID M3_global_ab_v4_candidate. 단일 페이지 동일 scope만 구현, 누락/미확인/중복 role은 main null, conditional 별도. [실험](../experiments/EVALUATION/m3_gpt_v4/README.md). 확장 실험 [94조건·129 PNG 경로](../experiments/EVALUATION/m3_gpt_v4/expanded_v4/README.md), 활성 엔진 84/84 replay 일치. B는 상대 중심 벡터로 한정하며 A 최저/edge MAE, B 최저/edge alignment/order reversal·분모·margin transition을 필수 진단으로 보고한다. 잘림/대응 불확실성은 coverage 및 main null, 조건부 수치는 구분한다. 다중 페이지 전체 점수와 자동 기준 미정. 아래 v1/v2는 역사적 비교 전용.
2026-12-04 [역할 대응 v2](../skills/docgen-m3-global/references/identity_v2.md)를 추가했다. `m3_identity.py`는 새 독립 판독의 고정 제목/역할 identity로 블록을 대응한 IoU를 계산하고 동일 판독의 occupancy도 진단으로 반환한다. 미확인·중복 identity는 전체 score=null이다. 같은 타입 표 자리 교환의 계산기 한계는 줄였지만 독립 판독 17사례 중 13사례에서 전체 점수가 미측정이고, 값 변경 불변성도 불안정했다. **운영용 검증 완료가 아니다.** metric ID는 `M3_role_anchored_layout_v2`다. [수정 후 실제 이미지 보고서](../experiments/EVALUATION/m2_3_validation_v2/report.html).

아래는 보존된 v1 설명이다.
[M3 Global 스킬](../skills/docgen-m3-global/SKILL.md)의 `scripts/m6_layout.py` 재사용: 페이지별 heading/table/text/graphic 타입의 교집합 합 / 합집합 합, 페이지 평균. 누락·추가 페이지 0, 불완전 판독 partial 및 score null, 닫힌 빈 문서 쌍 not_applicable. 의미 ID나 셀 내부, 렌더 훼손을 대신 측정하지 않는다.
[Typed Layout IoU](../legacy/docs/m6_layout.md). 파일명 m6는 구 번호다.

## 5. M4 Diversity
동일 원천·고정 논리 입력의 생성본 간 구조 다양성. [v4.2 기본 연구 스킬](../skills/docgen-m4-diversity/SKILL.md) 및 [검증 보고서](../experiments/EVALUATION/m4_gpt_v4/integration_v4_2/README.md). M1 의미·값·개수·렌더/학습주석 적격성은 별도. 원천 재현도와 다양성 분리.
- Local LA/LB/LG, Global GA_page/GB_page 및 GA_content/GB_content; 표현 전환은 B 임의 거리로 대체하지 않는다.
- Grouping Jaccard 및 전체 role pair 변화율(Rand disagreement), Representation, Orientation을 별도 출력. content geometry는 page geometry의 대체가 아님.
- 적격 n개 쌍별 coverage/mean/nearest, scoped exact duplicate 및 blob duplicate, valid yield. 선언된 축의 모든 거리 0일 때만 scoped equivalent; 누락은 unknown. 불완전 중복률은 bounds. 근접 중복 기본 임계값 없음, 보정 profile 연구용만.
- 기본 연구 실행 metric_id M4_diversity_v4_2, status default_research, production_status design_pending, score null. 이전 v4/v4.1과 구 M5는 역사 비교; 독립 판독/전체 문서/학습 효용 미검증.

## 6. M5 Robustness
동일 템플릿에 정상 값/레코드와 미리 정의한 긴 값, 반복 행, 페이지 증가 등의 스트레스 입력을 제공한다. 각 조건의 Expected는 독립적인 신뢰 입력으로 고정한다. 정상과 스트레스의 값이 달라져도 그것 자체는 오류가 아니다. M1 v4로 의미 구조를 검사하고, 고정 값·레코드 수 및 필요한 학습 라벨 정합은 별도 근거로 검사하며 잘림·겹침·페이지 유실·가독성 문제를 실제 렌더에서 별도로 감사한다.
정상 성공 필드 생존율, 조건별 Semantic 및 렌더 실패 수, 정상 실패/미측정 상태를 보고한다. 새 필드/레코드의 보존도 검증해야 한다. 누락된 스트레스 판독을 분모에서 제거하지 않는다. 정상 기준 실패 시 baseline_failed. 통합 산식 및 스트레스 케이스는 후속 개발한다. 구 M3 구현은 알려진 관문 결함 때문에 새 M5 점수로 자동 승격하지 않는다.

## 7. 실행과 마이그레이션
새 지표 계약은 `M1_semantic`, `M2_local`, `M3_global`, `M4_diversity`, `M5_robustness`. `not_run`, `not_applicable`, `partial`, `design_pending` 등의 상태를 실제 근거에 맞게 사용한다. 아직 새 통합 실행기는 없다.
기존 `legacy/code/docgen_eval_scripts/score7.py`, `metrics7.py`, 계산기 파일 이름과 결과는 **구 7개 번호 체계** 그대로 보존한다. 기존 구조 계산기는 명시적 역사 비교로만 실행하며 해당 엔진의 내부 metric ID는 구 번호다. 최신 M2/M3 기본 연구 스킬은 v4 계열이며 독립 측정 검증은 미완료다. 기존 결과를 새 스키마로 위조하지 않는다. [구 실행 명세](../legacy/docs/metrics7_legacy.md).
개발 순서: (1) M1 Canonical Semantic schema/reader/comparator 및 실제 사례 검증 (2) M2/M3의 버전별 엔진·독립 판독 검증 (3) M4 새 M1 관문 + M2/M3 거리 검증 (4) M5 M1 기반 stress 검증 (5) 새 score5 통합 CLI 및 회귀 테스트. 기존 v1 엔진은 보존하고 사용자 요청의 수정 지표는 v2로 구분한다. M4는 v4.2 기본 연구 경로, M5는 별도 설계. 역사 버전 자동 전환 금지.

## 지표별 스킬 분리
상위 `skills/docgen-eval/SKILL.md`는 평가 라우팅과 결과 보고를 담당한다. M1은 `skills/docgen-m1-semantic/`에 독립 번들로 이동했다. 기존 M1 Python 경로는 같은 구현을 호출하는 호환 진입점이다. M2 [Local](../skills/docgen-m2-local/SKILL.md), M3 [Global](../skills/docgen-m3-global/SKILL.md)은 기존 엔진/판독을 독립 번들로 옮겼다. M4 [Diversity](../skills/docgen-m4-diversity/SKILL.md), M5 [Robustness](../skills/docgen-m5-robustness/SKILL.md)도 각각 스킬·명세로 분리했다. M4 v4.2 연구 계산기 구현, 운영 검증 design_pending; M5는 계산기 설계 단계. M4는 M1/M2/M3, M5는 M1을 재사용한다. 이전 구조 엔진 경로는 호환 wrapper이고 raw engine ID는 보존한다. 새 score5 CLI 없이 상위 스킬이 결과를 취합한다.
