# 현재 인수인계 — 2026-12-02 (5개 지표 체계)
 
작업 브랜치: `exp-a/u2-gpt-followup`. 명세 개편 전 기준 커밋: `21d9e32e050111f237097402c48f345f7f330838`.
공식 번호: **M1 Semantic / M2 Local / M3 Global / M4 Diversity / M5 Robustness**. [공식 명세](../docs/metrics.md)와 [SKILL.md](../skills/docgen-eval/SKILL.md)를 먼저 읽는다. 구 번호와 새 번호를 혼동하지 않는다.

## 진행 상태
| 지표 | 현재 구현 | 다음 작업 |
|---|---|---|
| M1 Semantic | 독립 스킬/계산기/Reader 구현, 29개 단위 테스트 재통과 | 실제 원천·생성 이미지 독립 판독 및 타당성 검증 |
| M2 Local | M2 독립 스킬, 구 m4_grid/m4_geometry/m4_effective 그대로 재사용 | 실제 Reader 검증, 원본 계산 변경 없음 |
| M3 Global | M3 독립 스킬, 구 m6_layout 그대로 재사용 | 실제 Reader 검증, 원본 계산 변경 없음 |
| M4 Diversity | M4 독립 스킬 및 명세 (Semantic-preserving Local & Global), 계산기 design_pending | 신규 M1 관문, 기존 raw 거리 재사용과 실제 생성본 검증 |
| M5 Robustness | M5 독립 스킬 및 명세, 계산기 design_pending | baseline/stress의 독립 기대 입력, 의미 및 렌더 검증 |

새 score5는 아직 없다. 구 score7.py/metrics7.py/과거 실험 결과는 **구 체계**로 유지한다. 숫자만 재명명하지 않는다. M1의 기존 결함(G1–G4), 구 Robustness 누락 분모(G5), 구 Diversity 관문(G6/G7)은 해결된 것으로 취급하지 않는다. [기존 반례](../docs/u2_gpt_followup.md). M4/M6 구 구조 엔진 및 검증 상태도 변경하지 않았다.
 
## 다음 순서
M1 독립 계산기의 실제 이미지 검증부터 진행한다. 고정 기대 정보와 생성 이미지의 독립 판독 및 주석을 비교한다. 정보 단위의 존재/값/귀속/주석 오류를 분리하고 동일 판정 단위로 통합한다. 미판독을 성공 또는 분모 제외로 처리하지 않는다. 이후 M2/M3 연결 → M4 검증 → M5 검증 → 새 통합 실행 및 회귀 테스트. 
다양성은 원천별 동일 입력에서 생성본끼리 Local/Global을 비교한다. 이전 구 M5 component v2의 Inventory/Placement/Relation을 공식 축으로 유지하지 않는다. 통제 실험을 실제 생성 모델/독립 Reader 측정 타당성의 근거로 해석하지 않는다. 
 
## 보존 자료 및 제약
[개편 직전 인수인계](2026-12-02-handoff-before-five-metrics.md), [구 7개 지표 명세](../docs/metrics7_legacy.md), [구 평가 워크플로우](../skills/docgen-eval/references/legacy_score7_workflow.md), [데이터셋](../datasets/README.md) (완전한 후보 100개), [구 구조 통합 검증](../experiments/structure_integration_20261202/README.md).
원천 이미지/생성 HTML/실제 렌더 페이지, 필요 시 독립 주석/스트레스 자료 사용. 평가기가 HTML을 실행하지 않는다. 과거 결과를 수정하거나 누락 입력을 발명하지 않는다. 자동 학습 승인/KIE 효과 미검증.
[신규 M1 구현 기록](2026-12-02-m1-semantic-implementation.md), [명세](../docs/m1_semantic.md). 독립 계산기 및 테스트의 Git blob이 로컬 실행 파일과 일치함을 확인했다. 새 M1의 적용 범위는 사전 정합된 논리적 사실이며 익명 반복 레코드 매칭, 일반 문단 의미 및 위치 임계값 검증은 미완료다. 기존 엔진/score7 미변경. 전체 회귀 테스트 미실행.

## M1 스킬 분리
[독립 M1 스킬](../skills/docgen-m1-semantic/SKILL.md)이 명세/Reader/계산기 원본을 소유한다. 상위 docgen-eval은 라우팅한다. 기존 `scripts/m1_semantic.py`는 호환 wrapper. 계산기 blob f765486e7aa668f680efe5bcf9078260fab6c254 유지. 분리된 로컬 복사에서 기존 29개 테스트 재통과, 저장소 밖 복사 계산기의 catalog/score CLI smoke test 통과. 실제 에이전트의 스킬 자동 발견/독립 판독, 전체 저장소 테스트는 미검증. 다음 단계 실제 이미지 검증 및 M4/M5 구현. [분리 기록](2026-12-02-m1-skill-extraction.md).

## 나머지 스킬 분리 완료
[M2](../skills/docgen-m2-local/SKILL.md), [M3](../skills/docgen-m3-global/SKILL.md), [M4](../skills/docgen-m4-diversity/SKILL.md), [M5](../skills/docgen-m5-robustness/SKILL.md). 다섯 전용 스킬 + 상위 docgen-eval 라우팅. M2/M3 엔진 blob 원본과 일치, 이전 경로 wrapper. 분리 검증 7/7 (독립 실행/구·신 CLI JSON 일치/기존 import). M4/M5는 명세 및 의존 워크플로우만 분리, 새 공식 계산기 미구현. 전체 테스트/18쌍 회귀/호스트 자동 로딩은 미실행. [분리 기록](2026-12-02-metric-skill-split.md).

## 스킬 측정 타당성 검증 (2026-12-02, 수정 없음)
[검증 보고서](../experiments/skill_validation_20261202/validation_report.md) · [반례](../experiments/skill_validation_20261202/failure_cases.json) · [비교 HTML](../experiments/skill_validation_20261202/comparison.html) · [기록](2026-12-02-skill-validity-validation.md). 새 합성 원천 8종과 자연 생성 24개로 M1·M2·M3 를 실제 이미지 판독으로 확인했다. 계산기는 결함(맞바꿈·삭제·오기)에 반응하지만, M1 의 범위 밖 글자 처리·반복 행 ID, M2 의 표 인벤토리 불일치, M3 의 재판독 잡음이 해결되기 전에는 절대 점수·적격 판정으로 쓰지 않는다. 다음 순서: (1) M1 extra 정책과 안정 레코드 키 결정, (2) M2 표 인벤토리 규칙, (3) M3 임계값 보정(검토자 라벨 확대), (4) 그 뒤 M4 관문과 M5 stress 입력.
