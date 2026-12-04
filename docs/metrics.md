# 문서 생성 학습데이터 평가 — 5개 지표 (v2)
 
이 문서는 현재 공식 **지표 정의 및 번호 체계**다. 구 7개 지표 번호와 섞지 않는다. 구현 전환은 아직 완료되지 않았다. 기존 실행기와 과거 결과는 [구 7개 지표 명세](metrics7_legacy.md)를 기준으로 해석한다. 새 결과 계약에는 `metric_schema_version: "docgen-5-v1"`을 명시한다. 과거 결과의 키만 기계적으로 치환하지 않는다.

## 1. 지표 정의

| 신규 번호 | 이름 / 결과 키 | 평가 목적 | 구 번호(이력용) | 구현 상태 |
|---|---|---|---|---|
| M1 | Semantic / `M1_semantic` | 의미 요소·관계 보존 및 이미지–학습 라벨 일치 | 구 M1+M2+M7 | contract/관계 계산기 구현; 실제 이미지 검증 예정 |
| M2 | Local / `M2_local` | 표 내부 세부 구조 재현 | 구 M4 | 물리 셀 v2 실험 구현; 기존 GriTS 보존 |
| M3 | Global / `M3_global` | 문서 전체 배치 재현 | 구 M6 | 역할 대응 v2 실험 구현; 독립 판독 대응 불안정 |
| M4 | Diversity / `M4_diversity` | 동일 Semantic 조건에서 생성본 간 Local/Global 구조 변화 | 구 M5 | 새 정의로 재통합 필요 |
| M5 | Robustness / `M5_robustness` | 값·행·페이지 확장 시 정보 및 렌더링 유지 | 구 M3 | 신규 M1 기반 재검증 필요 |

다섯 지표를 평균하지 않는다. M1은 생성 조건과 라벨에 대한 단일 후보 평가, M2/M3는 원천 또는 신뢰 기준 대비 단일 후보 평가, M4는 동일 원천·동일 입력 조건의 생성본 집합 평가, M5는 동일 템플릿의 정상/스트레스 인스턴스 평가다.

## 2. M1 Semantic
판독 구현 절차: 소스/생성 이미지를 각각 원시 관찰(docgen-image-observation-v1)로 읽고, 실제 문구·영역·논리 레코드와 역할 해석을 분리한다. 이후 HTML의 선언과 화면 문맥을 대조하고 의미 대응 근거를 남겨 계산 입력을 생성한다. 정답 ID를 이미지 판독에 먼저 주거나 canonical ID를 그대로 관계 근거로 사용하지 않는다. [판독 프롬프트](../skills/docgen-m1-semantic/references/reader_prompt.md) · [대응 절차](../skills/docgen-m1-semantic/references/alignment_prompt.md). 필드 존재와 빈 상태 정확도는 분리하며, 확인된 빈 슬롯도 요소 존재로 인정한다. 이번 개편 테스트는 사용자 요청으로 실행하지 않았다.

2026-12-03 변경: 학습데이터 평가의 기준을 생성 과제 contract로 전환했다.

스킬의 외부 입력은 소스 이미지와 생성 HTML이다. 에이전트/VLM이 둘을 분석해 contract를 내부 산출물로 만들고, 실제 HTML 렌더를 독립 판독한 뒤 계산한다. 소스의 주요 필드는 HTML에 없더라도 기준에 남긴다. contract를 사용자에게 요구하지 않는다. 실제 라벨이 없으면 HTML의 명시적 바인딩을 후보 주석으로 사용할 수 있으나 그 출처를 보고하며, 바인딩도 없으면 일치 검사는 not_run이다.

M1은 **의미 요소 보존**, **의미 관계 보존**, **이미지–학습 라벨 일치**를 별도로 검사한다. 원천 값·행 수·순서·배치의 동일성은 기본 조건이 아니다. 학습 대상 필드와 소스에서 확인한 역할/귀속 관계를 내부 contract.json에 고정한다. 실제 렌더에서 역할/소속을 별도 판독하고 소스의 관계 규칙과 비교한다. 필드 ID가 맞거나 이미지와 라벨이 일치한다고 관계가 맞다고 가정하지 않는다. 체크박스 상태·빈칸·위치 주석은 명시적으로 선택한다.

semantic_elements는 필수 요소 존재, semantic_relations는 역할/귀속의 일치와 증거, image_label_agreement는 이미지와 라벨의 P/R/F1을 보고한다. required_structure는 semantic_elements의 호환 별칭이다. 필수 필드 누락이나 관계 오류는 라벨 F1=1로 상쇄하지 않는다. 세 검사 모두 pass여야 전체 pass다. 관계 규칙/관계 판독이나 라벨이 없으면 해당 검사는 not_run이며 전체 통과를 내지 않는다. 불완전 판독은 최종 score=null. 상위 score는 라벨 일치 F1이며 Semantic 종합 점수가 아니다. 반복 행은 후보별 ID를 쓰며 자동 행 정합은 구현하지 않았다. 원천 내용 보존은 명시적인 --expected 호환 모드로 검사한다.

[스킬](../skills/docgen-m1-semantic/SKILL.md) · [현행 명세](../skills/docgen-m1-semantic/references/spec.md) · [원천 보존 호환 명세](../skills/docgen-m1-semantic/references/legacy_source_fidelity.md).
M4/M5의 고정 입력 보존 관문은 별도 재검증 전까지 새 M1의 점수만으로 대체하지 않는다.

## 3. M2 Local
2026-12-04 사용자 요청에 따라 [물리 셀 v2](../skills/docgen-m2-local/references/physical_v2.md)를 추가했다. `m2_physical.py`는 물리 셀의 1:1 보존·병합·분할·재구획을 구분하고 `structure_score`와 영향 셀 수·비율을 함께 출력한다. 새 Geometry는 구조 보존 셀에 한정한 정규화 네 변 위치 오차이며 coverage를 반드시 표시한다. GriTS와 정의·척도가 다르다. 기존 25조건에서 전역 격자 세분화에 의한 분할 과민성을 줄였지만 개발 데이터 재평가이며 자동 합격선은 없다. 새 결과의 metric ID는 `M2_physical_cells_v2`로 명시한다.

아래는 보존된 v1 설명이다.
[M2 Local 스킬](../skills/docgen-m2-local/SKILL.md)의 `scripts/m4_grid.py`, `m4_geometry.py`, `m4_effective.py` 구현을 그대로 유지한다. 익명 물리 격자의 GriTS-Top 및 정규화한 상대 셀 좌표의 GriTS-Loc을 별도로 보고한다. 단일 평균을 만들지 않는다. Geometry에는 Topology 변화가 포함된다. 확인된 훼손에 대한 effective 값은 별도 진단이다. 판독 누락/불완전은 partial, 닫힌 빈 표 인벤토리는 not_applicable. 표가 없는 문서의 일반 Local 표현 및 의미 ID 배치 비교는 미검증 범위다.
[Topology](m4_grid.md) · [Geometry](m4_geometry.md). 이 파일명 속 m4는 구 번호다.

## 4. M3 Global
2026-12-04 [역할 대응 v2](../skills/docgen-m3-global/references/identity_v2.md)를 추가했다. `m3_identity.py`는 새 독립 판독의 고정 제목/역할 identity로 블록을 대응한 IoU를 계산하고 동일 판독의 occupancy도 진단으로 반환한다. 미확인·중복 identity는 전체 score=null이다. 같은 타입 표 자리 교환의 계산기 한계는 줄였지만 독립 판독 17사례 중 13사례에서 전체 점수가 미측정이고, 값 변경 불변성도 불안정했다. **운영용 검증 완료가 아니다.** metric ID는 `M3_role_anchored_layout_v2`다. [수정 후 실제 이미지 보고서](../experiments/EVALUATION/m2_3_validation_v2/report.html).

아래는 보존된 v1 설명이다.
[M3 Global 스킬](../skills/docgen-m3-global/SKILL.md)의 `scripts/m6_layout.py` 재사용: 페이지별 heading/table/text/graphic 타입의 교집합 합 / 합집합 합, 페이지 평균. 누락·추가 페이지 0, 불완전 판독 partial 및 score null, 닫힌 빈 문서 쌍 not_applicable. 의미 ID나 셀 내부, 렌더 훼손을 대신 측정하지 않는다.
[Typed Layout IoU](m6_layout.md). 파일명 m6는 구 번호다.

## 5. M4 Diversity
Content-preserving Local & Global Diversity.
원천 1개와 하나의 고정 논리 정보/값 입력에서 복수 템플릿을 생성한다. 원천 간 비교 금지. 적격 후보에 대해서만 생성본 간 쌍별 거리 `1 - similarity`의 평균을 계산한다. 우선 M2의 raw Topology/Geometry와 M3 Global을 재사용하고 방향성이 있으면 양방향 평균을 사용한다. 훼손 감점은 다양성이 아니다.
- Local: topology_distance, geometry_distance를 별도 보고.
- Global: global_distance.
- 보조: 최근접 거리, Local/Global 동시 구조 중복률(임계값 미검증), valid_yield, 유효 쌍 수 및 판독 coverage. 후보 2개 미만이면 측정 불가. 불완전/비적용 비교는 임의로 0/1을 부여하지 않는다.
- 내용/개체 개수 차이는 다양화 점수가 아니라 조건 위반이다. 단순 이동/크기 변경 과대평가 및 같은 물리 격자의 필드 재배치 미검출은 검증할 한계다. 실제 자유 생성 결과의 사람 판단과 비교하여 필요할 때만 보완한다.
- 구 M5 physical v1 및 semantic component v2는 비교용 실험 이력이다. Inventory/Placement/Relation을 공식 독립 축으로 승격하지 않는다. [구 physical v1](m5_diversity.md), [구 component v2](m5_component_diversity.md).
Reproduction 과제의 M2/M3가 높아야 하는 조건을 Diversification 과제에 강제하지 않는다. 유효성 관문과 구조 재현도는 분리한다.

## 6. M5 Robustness
동일 템플릿에 정상 값/레코드와 미리 정의한 긴 값, 반복 행, 페이지 증가 등의 스트레스 입력을 제공한다. 각 조건의 Expected는 독립적인 신뢰 입력으로 고정한다. 정상과 스트레스의 값이 달라져도 그것 자체는 오류가 아니다. 신규 M1으로 의미 및 학습 라벨 유지 여부를 검사하고 잘림·겹침·페이지 유실·가독성 문제를 실제 렌더에서 별도로 감사한다.
정상 성공 필드 생존율, 조건별 Semantic 및 렌더 실패 수, 정상 실패/미측정 상태를 보고한다. 새 필드/레코드의 보존도 검증해야 한다. 누락된 스트레스 판독을 분모에서 제거하지 않는다. 정상 기준 실패 시 baseline_failed. 통합 산식 및 스트레스 케이스는 후속 개발한다. 구 M3 구현은 알려진 관문 결함 때문에 새 M5 점수로 자동 승격하지 않는다.

## 7. 실행과 마이그레이션
새 지표 계약은 `M1_semantic`, `M2_local`, `M3_global`, `M4_diversity`, `M5_robustness`. `not_run`, `not_applicable`, `partial`, `design_pending` 등의 상태를 실제 근거에 맞게 사용한다. 아직 새 통합 실행기는 없다.
기존 `skills/docgen-eval/scripts/score7.py`, `metrics7.py`, 계산기 파일 이름과 결과는 **구 7개 번호 체계** 그대로 보존한다. 기존 구조 계산기를 단독 실행하여 새 M2/M3로 보고할 수 있으나 해당 엔진의 내부 metric ID는 구 번호다. 기존 결과를 새 스키마로 위조하지 않는다. [구 실행 명세](metrics7_legacy.md).
개발 순서: (1) M1 Canonical Semantic schema/reader/comparator 및 실제 사례 검증 (2) M2/M3의 버전별 엔진·독립 판독 검증 (3) M4 새 M1 관문 + M2/M3 거리 검증 (4) M5 M1 기반 stress 검증 (5) 새 score5 통합 CLI 및 회귀 테스트. 기존 v1 엔진은 보존하고 사용자 요청의 수정 지표는 v2로 구분한다. M4/M5를 v2로 자동 전환하지 않는다.

## 지표별 스킬 분리
상위 `skills/docgen-eval/SKILL.md`는 평가 라우팅과 결과 보고를 담당한다. M1은 `skills/docgen-m1-semantic/`에 독립 번들로 이동했다. 기존 M1 Python 경로는 같은 구현을 호출하는 호환 진입점이다. M2 [Local](../skills/docgen-m2-local/SKILL.md), M3 [Global](../skills/docgen-m3-global/SKILL.md)은 기존 엔진/판독을 독립 번들로 옮겼다. M4 [Diversity](../skills/docgen-m4-diversity/SKILL.md), M5 [Robustness](../skills/docgen-m5-robustness/SKILL.md)도 각각 스킬·명세로 분리했으나 공식 계산기는 design_pending. M4는 M1/M2/M3, M5는 M1을 재사용한다. 이전 구조 엔진 경로는 호환 wrapper이고 raw engine ID는 보존한다. 새 score5 CLI 없이 상위 스킬이 결과를 취합한다.
