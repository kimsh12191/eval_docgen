# M4 — Semantic-preserving Structural Diversity (v4 pilot)
2026-12-05. 동일 원천·고정 정보/값/레코드의 여러 생성본 사이 구조 다양성. M1은 의미 적격성, M2/M3는 거리의 재료. 공식 M4는 design_pending; 선택 영역 탐색 연구다.
[이미지 상세 사례집](report.html) · [관측](observations.json) · [계산 결과](results.json) · [테스트](tests.json) · [실험 스킬](../../../skills/docgen-m4-diversity/SKILL.md).

## 1. 배경과 가설
원본과 닮은 정도는 M2/M3, 생성본끼리 다른 정도는 M4. 의미를 보존한 재설계와 오류를 구분한다. M1은 값/반복 개수 변경을 허용하므로 고정 값 관문을 대체하지 않는다. H1 동일 구조·값 변경에 불변, H2 Local/Global 선택적 민감도, H3 중복 모드 검출, H4 오류와 unknown 배제, H5 표현 전환 대응, H6 독립 판독/사람 판단 및 학습 효용. H6 미검증. M2의 LayoutGMN-inspired 위치/관계, GriTS-inspired 물리 셀/adjacency와 M3 역할 고정 IoU/상대 벡터를 그대로 재사용한다. 선행 연구의 적용 범위는 [M1](../m1_gpt_v4/README.md), [M2](../m2_gpt_v4/README.md), [M3](../m3_gpt_v4/README.md) 참조. 새로운 체계적 문헌 조사/원 논문 모델 재현은 하지 않았다.

## 2. 실제 입력과 판독
기존 이미지 21장(19페이지 + 2 표 crop), 5개 서식군: 건강보험·건축물대장·가족관계·재직·급여. M2/M3 동결 관측 재사용 및 document_gen 합성 원천의 validation_20261202 F/R/Q·결함 렌더. 새 생성 없음. 경로 및 Git blob SHA 보존. document_gen JPG 비교에서 급여는 주요 값/구조가 동일, 건강보험은 값/레코드 수가 달랐으므로 별도 입력. 이미지 중복/해상도 차이를 독립 생성으로 세지 않는다.
건강보험은 기존 관측 재사용, 건축물대장 기본정보/가족 본인 표 및 재직·급여 좌표는 실제 이미지의 동일 컨텍스트 수동 근사 판독. 전체 M1 graph export/전수 값 감사 미실행. gate는 잠정 pilot_eligible/rejected/unverified/baseline이며 공식 M1 판정이나 승인 아님. 원본은 자연 생성 집합 제외, control에서만 의사 후보 허용.

## 3. 알고리즘 및 스킬 사용법
1. 동일 원천/논리 입력을 고정하고 M1 의미, 고정 값/개수, 렌더/라벨 필요성 감사. 이번에는 수동 잠정 gate.
2. 동일 역할 선택 scope에서 두 방향 raw similarity 평균 후 D=1-S. LA=M2-A label center/상대 벡터, LB=M2-B aligned cell/adjacency, LG=조건부 geometry(양쪽 셀 coverage 1일 때만), GA=M3-A role IoU, GB=M3-B 상대 중심 벡터. LA는 선언 지역 전체 matched anchor coverage 1. B는 별도 격자 scope. 표현 전환 raw B=0은 거리 null로 보류; 불명/비적용은 0/1로 치환하지 않는다. M2/M3 산식 변경 없음.
3. n개 적격 후보 n(n-1)/2 쌍. 축별 완전 행렬만 mean pairwise와 mean nearest-neighbor; 불완전 observed mean/coverage는 진단, n<2면 측정 불가. 공동 선언 축에서 거리 모두 0(수치 오차 1e-10)인 쌍을 관측 구조 동등으로 보고 쌍 비율과 중복 이웃이 있는 구성원 비율을 구분한다. 실제 near-duplicate 임계값 미보정. 이미지 blob 중복률 별도.
4. 적격/거절/보류 수 및 잠정 yield. 의도 결함은 attempted에 포함했으므로 모델 생산성으로 해석 금지. 원본 대비 비교는 민감도 진단, 실제 자연 생성은 F/R/Q 상호 비교. 단일 종합 점수 없음.
```bash
node skills/docgen-m4-diversity/scripts/m4_diversity_v4.cjs experiments/EVALUATION/m4_gpt_v4/observations.json /tmp/m4.json
node experiments/EVALUATION/m4_gpt_v4/test.cjs
```
Node 18+. 이번 실행은 연결 JS 환경에서 같은 함수 실행; 별도 checkout CLI는 미실행. engine SHA 저장.

## 4. 이미지 쌍별 실측 거리
| 비교 | LA | LB | LG | GA | GB | 잠정 gate |
|---|---:|---:|---:|---:|---:|---|
| health_ref → health_values | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | baseline / rejected |
| health_ref → health_merge | 0.000 | 0.083 | — | 0.000 | 0.000 | baseline / unverified |
| health_ref → health_move | 0.015 | 0.000 | 0.001 | 0.333 | 0.373 | baseline / pilot_eligible |
| health_merge → health_move | 0.015 | 0.083 | — | 0.333 | 0.373 | unverified / pilot_eligible |
| crop_ref → crop_split | 0.000 | 0.066 | — | — | — | baseline / pilot_eligible |
| building_ref → building_swap | 0.000 | — | — | 0.358 | 0.135 | baseline / pilot_eligible |
| building_ref → building_row_reorder | 0.600 | — | — | 0.000 | 0.000 | baseline / pilot_eligible |
| building_swap → building_row_reorder | 0.600 | — | — | 0.358 | 0.135 | pilot_eligible / pilot_eligible |
| family_ref → family_swap | 0.000 | 0.000 | 0.000 | 0.635 | 0.137 | baseline / pilot_eligible |
| emp_source → emp_F | 0.007 | 0.000 | 0.000 | 0.039 | 0.002 | baseline / pilot_eligible |
| emp_source → emp_R | 0.134 | — | — | 0.991 | 0.204 | baseline / pilot_eligible |
| emp_F → emp_R | 0.132 | — | — | 0.991 | 0.204 | pilot_eligible / pilot_eligible |
| emp_F → emp_Q | — | — | — | 0.278 | 0.028 | pilot_eligible / rejected |
| emp_F → emp_P_swap | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | pilot_eligible / rejected |
| pay_source → pay_F | 0.015 | 0.000 | 0.010 | 0.319 | 0.005 | baseline / pilot_eligible |
| pay_source → pay_R | 0.364 | — | — | 0.512 | 0.123 | baseline / unverified |
| pay_F → pay_R | 0.364 | — | — | 0.542 | 0.120 | pilot_eligible / unverified |
| pay_F → pay_Q | — | — | — | 0.620 | 0.016 | pilot_eligible / rejected |
| pay_F → pay_P_drop | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | pilot_eligible / rejected |

### 이미지별 시각 근거
- **[health_ref](../../../experiments/EVALUATION/m3_gpt_v4/validation_pack/validation_pack/images/health_ref.png)** (baseline): 원천 자격내역 표: 5열, 3개 레코드.
- **[health_values](../../../experiments/EVALUATION/m3_gpt_v4/validation_pack/validation_pack/images/health_values.png)** (rejected): 취득일·상실일 값 변경. 동일 입력 위반; 구조 불변성 대조.
- **[health_merge](../../../experiments/EVALUATION/m3_gpt_v4/validation_pack/validation_pack/images/health_merge.png)** (unverified): 3번째 기록의 두 날짜 칸 병합, 귀속이 모호해 보류.
- **[health_move](../../../experiments/EVALUATION/m3_gpt_v4/validation_pack/validation_pack/images/health_move.png)** (pilot_eligible): 표 전체 하단 이동, 헤더와 기록 내용 보존.
- **[building_ref](../../../experiments/EVALUATION/m3_gpt_v4/validation_pack/validation_pack/images/building_ref.png)** (baseline): 기본정보·전유·공용·소유자·가격.
- **[building_swap](../../../experiments/EVALUATION/m3_gpt_v4/validation_pack/validation_pack/images/building_swap.png)** (pilot_eligible): 전유와 공용 영역을 함께 이동, 역할·값 유지.
- **[building_row_reorder](../../../experiments/EVALUATION/m3_gpt_v4/validation_pack/validation_pack/images/building_row_reorder.png)** (pilot_eligible): 기본정보 두 행 교환, 역할과 값 유지.
- **[family_ref](../../../experiments/EVALUATION/m3_gpt_v4/validation_pack/validation_pack/images/family_ref.png)** (baseline): 본인·가족·등록기준지 기준.
- **[family_swap](../../../experiments/EVALUATION/m3_gpt_v4/validation_pack/validation_pack/images/family_swap.png)** (pilot_eligible): 본인·가족 표 순서 교환, 역할과 레코드 유지.
- **[crop_ref](../../../experiments/EVALUATION/m2_3_validation_v2/real_html_v3/m2_sensitivity/data/health_insurance_qualification/source.table.png)** (baseline): 표 crop 원천.
- **[crop_split](../../../experiments/EVALUATION/m2_3_validation_v2/real_html_v3/m2_sensitivity/data/health_insurance_qualification/split_further_horizontal__k1.table.png)** (pilot_eligible): 첫 기록의 빈 상실일 칸 분할. crop에서 값 유지.
- **[emp_source](../../../legacy/datasets/validation_20261202/sources/employment_certificate/source.png)** (baseline): 통합 표: 인적·재직·발급 그룹.
- **[emp_F](../../../legacy/datasets/validation_20261202/candidates/employment_certificate/F.png)** (pilot_eligible): 충실 재현. 주요 업무 값과 역할, 병합 구조 유지.
- **[emp_R](../../../legacy/datasets/validation_20261202/candidates/employment_certificate/R.png)** (pilot_eligible): 발급 영역을 상단 이동, 카드형 재설계. 보이는 값과 역할 유지; 인장·전화번호 근접은 별도 감사 필요.
- **[emp_Q](../../../legacy/datasets/validation_20261202/candidates/employment_certificate/Q.png)** (rejected): 담당업무가 발급 그룹으로 잘못 귀속.
- **[emp_P_swap](../../../legacy/datasets/validation_20261202/candidates/employment_certificate/P_swap.png)** (rejected): 성명·대표이사 값 교환. 가시 표 구조는 F와 동일.
- **[pay_source](../../../legacy/datasets/validation_20261202/sources/pay_stub/source.png)** (baseline): 월별·비정기 지급 분류와 공제/계산 방법.
- **[pay_F](../../../legacy/datasets/validation_20261202/candidates/pay_stub/F.png)** (pilot_eligible): 충실 재현, 주요 값과 구분 보존.
- **[pay_R](../../../legacy/datasets/validation_20261202/candidates/pay_stub/R.png)** (unverified): 지급/공제 분리, 근로 KV 재설계. 794×1228 페이지 및 비정기 지급 빈값을 해당없음으로 표현; 정책 확인 전 보류.
- **[pay_Q](../../../legacy/datasets/validation_20261202/candidates/pay_stub/Q.png)** (rejected): 매월 지급/격월·부정기 구분 소실.
- **[pay_P_drop](../../../legacy/datasets/validation_20261202/candidates/pay_stub/P_drop.png)** (rejected): 사번·지급액 합계 등 고정 값 누락; 구조 동일.

### 반례와 해석
건강보험 병합은 Local B만 달라지나 날짜 귀속이 불분명해 적격 보류. 빈 셀 분할 crop은 LB 민감도 확인, 전체 품질 아님. 표 이동은 GA/GB 변화와 LB 불변. 건축물대장 전유/공용 교환은 occupancy 동일인데 GA 반응, 내부 행 교환은 LA 반응. 가족관계는 본인 영역만 Local 측정했다. 재직 R은 표→카드로 B 측정 불가; 무조건 최대 거리 금지, LA 및 GA/GB만 조건부 사용. Q의 담당업무 귀속, P_swap의 고정값 교환은 거절. 급여 R은 구조 변화 진단 가능하나 페이지/빈값 정책 불명확, 집합에서는 보류. Q 역할 손실, P_drop 값 누락 배제. 관측 범위 및 M1 공통 ID/영역 split-merge 정책 필요.

## 5. 집합 검증
| 집합 | 시도/적격/거절/보류 | LA 평균 | GA 평균 | GA NN | Joint 중복 구성원율 | 상태 |
|---|---|---:|---:|---:|---:|---|
| emp_natural | 4/2/2/0 | 0.132 | 0.991 | 0.991 | 0.000 | scoped_pilot |
| pay_natural | 4/1/2/1 | — | — | — | — | insufficient_eligible |
| health_control | 4/2/1/1 | 0.015 | 0.333 | 0.333 | 0.000 | scoped_pilot |
| building_control | 3/3/0/0 | 0.400 | 0.239 | 0.119 | 0.000 | scoped_pilot |
| duplicates_10 | 10/10/0/0 | 0.000 | 0.000 | 0.000 | 1.000 | scoped_pilot |
| outlier_9_1 | 10/10/0/0 | 0.000 | 0.072 | 0.036 | 0.900 | scoped_pilot |
| two_modes_5_5 | 10/10/0/0 | 0.000 | 0.199 | 0.000 | 1.000 | scoped_pilot |
| three_distinct | 3/3/0/0 | 0.400 | 0.239 | 0.119 | 0.000 | scoped_pilot |

5+5는 평균 거리가 커도 전체 구성원에 중복 이웃이 존재한다. 9+1은 90% 검출. 3가지 구조는 선언 축에서 구분됨. 실제 10가지 독립 구조 생성 실험은 아님. 재직 F/R 잠정 적격 1쌍, 급여 F만 적격으로 집합 거리 없음. 급여 F/R 거리 진단은 보존.

## 6. 검증 및 다음 단계
37/37 체크 실행 통과: 값 불변, Local/Global 분리, 오류 배제, 표현 전환 null, 집합 중복, 대칭성, 순서 및 cross-input. 고정 관측 산식 검증이지 독립 판독/전문가 평가 아님. 8개 서식 24자연 생성 및 이전 24개 전수 확인 미완료. P0: 독립 고정값/의미/렌더 gate, 공통 semantic ID와 전체 영역, split/merge. P1: 동일 입력 다수 실제 적격 생성, 미세 변형/누적 강도, 사람 블라인드 ranking, 반복 판독과 근접 중복 임계값 보정. P2: multipage 및 KIE 학습효용. 공식 M4 승격은 후속 검증 뒤.

## 후속 v4.1 표현전환·공간 정규화
[실험 및 기술설명서](representation_v4_1/README.md) · [이미지별 비교](representation_v4_1/report.html). 표→카드/기록 리스트, 물리 grouping, page vs content geometry를 분리한 연구 후보. 기존 v4 결과 보존, 공식 M4 승격 보류.


## 후속 v4.2 — 통합 기본 연구 스킬
[기술보고서 및 이미지 사례집](integration_v4_2/README.md). v4/v4.1 관측 및 산식 보존, 통합 계산기 기본 연구 경로 승격. 43+6 검사 통과. 근접 중복 임계값과 운영 검증은 미완료.
