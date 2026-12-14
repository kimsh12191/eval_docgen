# 최신 변경 — 2026-12-05 M4 v4.2 기본 연구 스킬 반영
29개 기존 이미지, 25쌍, 10개 집합, 통합 43개 및 guarded probe 6개 검사 실행 통과. v4/v4.1 계산기 import로 M2/M3, 표현/그룹/방향, page/content, 집합 통계 통합. Jaccard/Rand 병렬, 결측 duplicate unknown 및 bounds. 근접 threshold coarse LOFO 7/8 및 local 반례로 기본값 보류, guarded probe도 미보정. 1차 기본 연구 실행 승격, production_status design_pending. M1~M3/M5 산식 불변. 독립 판독·전체 KIE 효용 미검증. [보고서](../experiments/EVALUATION/m4_gpt_v4/integration_v4_2/README.md) · [이력](2026-12-05-m4-v4-2-skill-promotion.md).

# 최신 변경 — 2026-12-05 M3 확장 검증 스킬 반영
94조건/129 PNG 경로, 실제 생성 16/24 complete scope, 통제 190/190 checks. 기존 v4 계산기 동일 blob, 활성 스킬로 frozen 84/84 exact replay. M3 reader 및 필수 진단/coverage/다중 페이지 null 계약 반영, 상위 스킬과 명세 갱신. 새 독립 VLM 및 M1 자동 연결·전체 문서 집계 미완료. M4/M5 design_pending 유지. [이력](2026-12-05-m3-expanded-skill-alignment.md).

# 최신 변경 — 2026-12-05 M2/M3 v4 기본 연구 스킬 반영
M2: v4 A + v4.2 aligned B, M3: v4 role-anchored A/B를 기본 연구 실행으로 승격. M2 계산기는 기존 스킬의 동일 코드 사용, M3 실험 계산기를 동일 blob으로 스킬에 번들링. 이전 v1/v2/overlap 엔진은 명시적 비교 전용; 자동 fallback 금지. 상위 라우팅, README, 지표 명세, reader/reference 일치. M4/M5는 design_pending, 후보 거리 검증 이후 연결. 공식 기본 스킬 반영과 독립 측정 타당성/전체 문서 집계/학습 효용 검증은 별개. [변경 기록](2026-12-05-m2-m3-v4-skill-promotion.md). 아래는 과거 이력.

# 최신 변경 — 2026-12-04 M1 GPT v4 기본 스킬 연결
M1-A 의미 필드와 M1-B 스키마·개별 레코드 관계가 기본이다. 기존 라벨 일치/contract CLI는 역사적 모드로만 유지한다. [공식 스킬](../skills/docgen-m1-semantic/SKILL.md), [정본 명세](../skills/docgen-m1-semantic/references/v4_spec.md), [파일럿](../experiments/EVALUATION/m1_gpt_v4/README.md). B16처럼 헤더가 같아도 레코드 소속이 의심되면 명시적 근거로 fail 또는 unknown; 추정으로 통과 금지. 현재 독립 평가 검증은 미완료, M4/M5 고정 값 관문 자동 전환 금지. 아래는 과거 이력.

# 최신 변경 — 2026-12-04 M2·M3 v2 재실험

사용자 요청으로 물리 셀 기반 M2 v2와 역할 대응 M3 v2를 추가했다. 기존 v1/score7/Diversity는 보존한다. M2는 병합·분할 25조건에서 영향 셀 수를 맞게 집계했고 추가 분할 과민성을 줄였다. M3는 정답 영역의 표 자리 교환에 반응하지만 독립 17사례 중 13사례가 identity 문제로 미측정이다. 운영 검증 완료가 아니다. 새·기존 단위검증 합계 53개 통과. [변경 기록](2026-12-04-m2-m3-revision.md), [현재 보고서](../experiments/EVALUATION/m2_3_validation_v2/report.html). 아래 M1 기록과 과거 엔진 상태는 이력으로 보존한다.

# 최신 변경 — 2026-12-03 M1

최신 판독 개편: 원시 이미지 관찰→의미 해석→소스/후보 대응→계산 입력 변환으로 분리했다. source_observation.json/candidate_observation.json은 로컬 ID와 실제 문구·그룹·근거를 보존하며 이미지 판독기에 contract/catalog를 주지 않는다. HTML 선언과 화면 문맥은 별도 분석한다. reader_prompt.md, observation_format.md, html_analysis_prompt.md, alignment_prompt.md와 스킬/명세를 연결했다. 확인된 빈 슬롯을 필드 존재로 인정하도록 계산기 요소 검사도 조정했다. **사용자가 테스트를 추후 요청하겠다고 했으므로 이번 변경의 테스트/판독 실험은 실행하지 않았다.** 아래 52/138개 통과는 이전 버전 기록이다. [변경 기록](2026-12-03-m1-observation-prompts.md).

최신 v2: M1은 semantic_elements(의미 요소), semantic_relations(역할/귀속), image_label_agreement(학습 주석) 세 검사로 분리했다. 소스 관계 규칙을 contract.relations에, 독립 렌더 관계 판독을 observed.relations/relations_complete에 기록한다. 관계 미실행은 전체 pass가 아니며 라벨 F1=1로 의미 오류를 덮지 않는다. required_structure는 요소 검사의 호환 별칭이다. 상위 score는 라벨 F1이고 Semantic 종합 점수가 아니다. [기록](2026-12-03-m1-semantic-relations.md).

입력 경계 수정: 스킬은 소스 이미지 + 생성 HTML을 받아 분석하고 내부 contract를 작성한다. 사용자가 contract를 준비하지 않는다. [절차](../skills/docgen-m1-semantic/references/prepare_inputs.md). HTML 누락 필드를 기준에서도 삭제하지 않고, 실제 렌더 판독으로 검증한다. 실제 라벨/HTML 명시 바인딩 출처를 구분한다. 이번 수정은 스킬 준비 워크플로우이며 Python 자동 VLM/렌더 엔트리포인트를 추가한 것은 아니다.

기본 M1 스킬은 생성 조건 contract 기반 필수 의미 구조 + 이미지–라벨 일치로 변경했다. --contract를 사용한다. 기존 --expected 및 score()/catalog()는 원천 보존 호환 모드다. 아래의 기대값 보존 설명은 이전 모드에 해당한다. M4/M5 관문은 자동 전환하지 않는다. [변경 기록](2026-12-03-m1-training-contract.md).

# 현재 인수인계 — 2026-12-02 (5개 지표 체계)
 
작업 브랜치: `exp-a/u2-gpt-followup`. 명세 개편 전 기준 커밋: `21d9e32e050111f237097402c48f345f7f330838`.
공식 번호: **M1 Semantic / M2 Local / M3 Global / M4 Diversity / M5 Robustness**. [공식 명세](../legacy/docs/metrics.md)와 [SKILL.md](../skills/docgen-eval/SKILL.md)를 먼저 읽는다. 구 번호와 새 번호를 혼동하지 않는다.

## 진행 상태
| 지표 | 현재 구현 | 다음 작업 |
|---|---|---|
| M1 Semantic | 독립 스킬/계산기/Reader 구현, 29개 단위 테스트 재통과 | 실제 원천·생성 이미지 독립 판독 및 타당성 검증 |
| M2 Local | M2 독립 스킬, 구 m4_grid/m4_geometry/m4_effective 그대로 재사용 | 실제 Reader 검증, 원본 계산 변경 없음 |
| M3 Global | M3 독립 스킬, 구 m6_layout 그대로 재사용 | 실제 Reader 검증, 원본 계산 변경 없음 |
| M4 Diversity | M4 독립 스킬 및 명세 (Semantic-preserving Local & Global), 계산기 design_pending | 신규 M1 관문, 기존 raw 거리 재사용과 실제 생성본 검증 |
| M5 Robustness | M5 독립 스킬 및 명세, 계산기 design_pending | baseline/stress의 독립 기대 입력, 의미 및 렌더 검증 |

새 score5는 아직 없다. 구 score7.py/metrics7.py/과거 실험 결과는 **구 체계**로 유지한다. 숫자만 재명명하지 않는다. M1의 기존 결함(G1–G4), 구 Robustness 누락 분모(G5), 구 Diversity 관문(G6/G7)은 해결된 것으로 취급하지 않는다. [기존 반례](../legacy/docs/u2_gpt_followup.md). M4/M6 구 구조 엔진 및 검증 상태도 변경하지 않았다.
 
## 다음 순서
M1 독립 계산기의 실제 이미지 검증부터 진행한다. 고정 기대 정보와 생성 이미지의 독립 판독 및 주석을 비교한다. 정보 단위의 존재/값/귀속/주석 오류를 분리하고 동일 판정 단위로 통합한다. 미판독을 성공 또는 분모 제외로 처리하지 않는다. 이후 M2/M3 연결 → M4 검증 → M5 검증 → 새 통합 실행 및 회귀 테스트. 
다양성은 원천별 동일 입력에서 생성본끼리 Local/Global을 비교한다. 이전 구 M5 component v2의 Inventory/Placement/Relation을 공식 축으로 유지하지 않는다. 통제 실험을 실제 생성 모델/독립 Reader 측정 타당성의 근거로 해석하지 않는다. 
 
## 보존 자료 및 제약
[개편 직전 인수인계](2026-12-02-handoff-before-five-metrics.md), [구 7개 지표 명세](../legacy/docs/metrics7_legacy.md), [구 평가 워크플로우](../legacy/docs/legacy_score7_workflow.md), [데이터셋](../datasets/README.md) (완전한 후보 100개), [구 구조 통합 검증](../legacy/experiments/structure_integration_20261202/README.md).
원천 이미지/생성 HTML/실제 렌더 페이지, 필요 시 독립 주석/스트레스 자료 사용. 평가기가 HTML을 실행하지 않는다. 과거 결과를 수정하거나 누락 입력을 발명하지 않는다. 자동 학습 승인/KIE 효과 미검증.
[신규 M1 구현 기록](2026-12-02-m1-semantic-implementation.md), [명세](../legacy/docs/m1_semantic.md). 독립 계산기 및 테스트의 Git blob이 로컬 실행 파일과 일치함을 확인했다. 새 M1의 적용 범위는 사전 정합된 논리적 사실이며 익명 반복 레코드 매칭, 일반 문단 의미 및 위치 임계값 검증은 미완료다. 기존 엔진/score7 미변경. 전체 회귀 테스트 미실행.

## M1 스킬 분리
[독립 M1 스킬](../skills/docgen-m1-semantic/SKILL.md)이 명세/Reader/계산기 원본을 소유한다. 상위 docgen-eval은 라우팅한다. 기존 `scripts/m1_semantic.py`는 호환 wrapper. 계산기 blob f765486e7aa668f680efe5bcf9078260fab6c254 유지. 분리된 로컬 복사에서 기존 29개 테스트 재통과, 저장소 밖 복사 계산기의 catalog/score CLI smoke test 통과. 실제 에이전트의 스킬 자동 발견/독립 판독, 전체 저장소 테스트는 미검증. 다음 단계 실제 이미지 검증 및 M4/M5 구현. [분리 기록](2026-12-02-m1-skill-extraction.md).

## 나머지 스킬 분리 완료
[M2](../skills/docgen-m2-local/SKILL.md), [M3](../skills/docgen-m3-global/SKILL.md), [M4](../skills/docgen-m4-diversity/SKILL.md), [M5](../skills/docgen-m5-robustness/SKILL.md). 다섯 전용 스킬 + 상위 docgen-eval 라우팅. M2/M3 엔진 blob 원본과 일치, 이전 경로 wrapper. 분리 검증 7/7 (독립 실행/구·신 CLI JSON 일치/기존 import). M4/M5는 명세 및 의존 워크플로우만 분리, 새 공식 계산기 미구현. 전체 테스트/18쌍 회귀/호스트 자동 로딩은 미실행. [분리 기록](2026-12-02-metric-skill-split.md).

## 스킬 측정 타당성 검증 (2026-12-02, 수정 없음)
[검증 보고서](../legacy/experiments/skill_validation_20261202/validation_report.md) · [반례](../legacy/experiments/skill_validation_20261202/failure_cases.json) · [비교 HTML](../legacy/experiments/skill_validation_20261202/comparison.html) · [기록](2026-12-02-skill-validity-validation.md). 새 합성 원천 8종과 자연 생성 24개로 M1·M2·M3 를 실제 이미지 판독으로 확인했다. 계산기는 결함(맞바꿈·삭제·오기)에 반응하지만, M1 의 범위 밖 글자 처리·반복 행 ID, M2 의 표 인벤토리 불일치, M3 의 재판독 잡음이 해결되기 전에는 절대 점수·적격 판정으로 쓰지 않는다. 다음 순서: (1) M1 extra 정책과 안정 레코드 키 결정, (2) M2 표 인벤토리 규칙, (3) M3 임계값 보정(검토자 라벨 확대), (4) 그 뒤 M4 관문과 M5 stress 입력.

## 2026-12-05 — M1 v4.1
Active M1 skill now uses metric_id=M1_semantic_v4_1, scoring_policy=edit_cap_p05_v1, penalty_base=.95. Preserve raw_score (old proportional F1 / validity), edit_ops and score=min(raw_score,.95^edit_ops) for A/schema/instance; B raw/adjusted minima; unknown null. A/schema edit_ops=FP+FN; instance invalid. No combined scalar or automatic approval. Independent VLM repeatability and coefficient/utility calibration remain open. See experiments/EVALUATION/m1_gpt_v4/score_sensitivity/TECHNICAL_REPORT.md and earlier graph_matching/atomic_verification reports. M4/M5 gates not migrated. GitHub skill source updated; installed copies require refresh.
