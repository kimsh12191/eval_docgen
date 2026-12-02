# 문서 생성 학습데이터 평가 — 5개 지표 (v2)
 
이 문서는 현재 공식 **지표 정의 및 번호 체계**다. 구 7개 지표 번호와 섞지 않는다. 구현 전환은 아직 완료되지 않았다. 기존 실행기와 과거 결과는 [구 7개 지표 명세](metrics7_legacy.md)를 기준으로 해석한다. 새 결과 계약에는 `metric_schema_version: "docgen-5-v1"`을 명시한다. 과거 결과의 키만 기계적으로 치환하지 않는다.

## 1. 지표 정의

| 신규 번호 | 이름 / 결과 키 | 평가 목적 | 구 번호(이력용) | 구현 상태 |
|---|---|---|---|---|
| M1 | Semantic / `M1_semantic` | 논리적 정보·값·관계 보존 및 학습 주석 일치 | 구 M1+M2+M7 | 독립 스킬/계산기 구현; 실제 이미지 검증 예정 |
| M2 | Local / `M2_local` | 표 내부 세부 구조 재현 | 구 M4 | 기존 Topology/Geometry 계산기 재사용 |
| M3 | Global / `M3_global` | 문서 전체 배치 재현 | 구 M6 | 기존 Typed Layout IoU 계산기 재사용 |
| M4 | Diversity / `M4_diversity` | 동일 Semantic 조건에서 생성본 간 Local/Global 구조 변화 | 구 M5 | 새 정의로 재통합 필요 |
| M5 | Robustness / `M5_robustness` | 값·행·페이지 확장 시 정보 및 렌더링 유지 | 구 M3 | 신규 M1 기반 재검증 필요 |

다섯 지표를 평균하지 않는다. M1/M2/M3는 원천 또는 신뢰 기준 대비 단일 후보 평가, M4는 동일 원천·동일 입력 조건의 생성본 집합 평가, M5는 동일 템플릿의 정상/스트레스 인스턴스 평가다.

## 2. M1 Semantic
Semantic = 물리적 구조와 무관한 논리적 정보(개체/소속, 필드, 값, 의미 관계). 반복 레코드의 개수와 귀속, 의미 있는 순서·단위·부호·소수점은 보존한다. 필드명 동의어, 의미가 같은 값 표기, 의미와 무관한 행 순서나 물리적 배치 변화는 허용한다. 비교 정책은 원천별로 고정한다.
- Expected: 원천 이미지에서 판독·검수하여 고정한 논리적 정보, 또는 값/행 확장 과제의 신뢰 가능한 생성 입력.
- Observed: 실제 렌더 이미지에서 독립적으로 읽은 정보. 기대 값은 판독기에 주지 않는다. 의미 ID만 제공하며, 예상 값으로 누락이나 관계를 복원하지 않는다.
- Annotation: 학습용 정답 및 필요한 경우 위치 주석. 생성기의 manifest 자체를 진실로 간주하지 않는다.
- Content Fidelity: Expected ↔ Observed의 일치. (논리적 소속, 필드, 값) 단위의 중복 보존 매칭에 기반한 P/R/F1을 기본 후보로 둔다. 일반 문단의 의미 단위, 관계/반복 개체 매칭 규칙, 타입별 표기 정규화는 후속 명세에서 확정한다.
- Training Integrity: Expected ↔ Observed ↔ Annotation 동시 충족 정보에 대한 P/R/F1을 기본 후보로 둔다. 위치 주석은 위치와 의미·값을 함께 검증한다.
- 구 M1 필드 존재, 구 M2 값/관계, 구 M7 주석의 상세 실패 원인은 내부 진단으로 유지한다. 산술평균하지 않는다. 누락·추가·값 오류·잘못된 귀속·주석 오류와 미판독을 구분한다. Unknown을 성공으로 보거나 분모에서 숨기지 않는다. 주석 미제공 시 Training Integrity는 not_run; Content Fidelity와 혼동하지 않는다.
- 고정 내용 다양화의 적격 조건: 평가 범위 내 의미 정보가 모두 일치하고 미확인 항목·확인된 렌더 훼손이 없어야 한다. 주석까지 평가하는 과제에서는 Training Integrity도 확인해야 한다. 구현/검증 전 자동 승인 금지.
기존 metrics7.py의 값 정규화, M2 분모, M7 판정, reconcile에는 알려진 [반례](u2_gpt_followup.md)가 있다. 이를 단순 결합하지 않는다. 신규 M1은 [독립 스킬](../skills/docgen-m1-semantic/SKILL.md)로 실행하며 [상세 명세](../skills/docgen-m1-semantic/references/spec.md)를 따른다. 29개 단위/CLI 테스트 통과; 실제 이미지 판독 및 복잡한 레코드 정합은 검증 전이다.

## 3. M2 Local
[M2 Local 스킬](../skills/docgen-m2-local/SKILL.md)의 `scripts/m4_grid.py`, `m4_geometry.py`, `m4_effective.py` 구현을 그대로 유지한다. 익명 물리 격자의 GriTS-Top 및 정규화한 상대 셀 좌표의 GriTS-Loc을 별도로 보고한다. 단일 평균을 만들지 않는다. Geometry에는 Topology 변화가 포함된다. 확인된 훼손에 대한 effective 값은 별도 진단이다. 판독 누락/불완전은 partial, 닫힌 빈 표 인벤토리는 not_applicable. 표가 없는 문서의 일반 Local 표현 및 의미 ID 배치 비교는 미검증 범위다.
[Topology](m4_grid.md) · [Geometry](m4_geometry.md). 이 파일명 속 m4는 구 번호다.

## 4. M3 Global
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
개발 순서: (1) M1 Canonical Semantic schema/reader/comparator 및 실제 사례 검증 (2) M2/M3 기존 엔진 연결 (3) M4 새 M1 관문 + M2/M3 거리 검증 (4) M5 M1 기반 stress 검증 (5) 새 score5 통합 CLI 및 회귀 테스트. 기존 M2/M3 계산식은 변경하지 않는다.

## 지표별 스킬 분리
상위 `skills/docgen-eval/SKILL.md`는 평가 라우팅과 결과 보고를 담당한다. M1은 `skills/docgen-m1-semantic/`에 독립 번들로 이동했다. 기존 M1 Python 경로는 같은 구현을 호출하는 호환 진입점이다. M2 [Local](../skills/docgen-m2-local/SKILL.md), M3 [Global](../skills/docgen-m3-global/SKILL.md)은 기존 엔진/판독을 독립 번들로 옮겼다. M4 [Diversity](../skills/docgen-m4-diversity/SKILL.md), M5 [Robustness](../skills/docgen-m5-robustness/SKILL.md)도 각각 스킬·명세로 분리했으나 공식 계산기는 design_pending. M4는 M1/M2/M3, M5는 M1을 재사용한다. 이전 구조 엔진 경로는 호환 wrapper이고 raw engine ID는 보존한다. 새 score5 CLI 없이 상위 스킬이 결과를 취합한다.
