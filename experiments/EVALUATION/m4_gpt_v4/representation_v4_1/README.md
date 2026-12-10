# M4 v4.1 — 표현전환·물리 그룹·전역 기하 nuisance 검증 (연구 후보)
2026-12-05. [v4](../README.md)에서 드러난 표→카드 null과 절대 IoU 과민 문제를 분리 검증했다. 기존 M1~M3 및 M4 v4 계산기를 수정하지 않았다. 공식 M4는 design_pending.

## 1. 가설과 선행 방법
- H1 표→카드/행 리스트에서도 동일 의미 role과 label-value 슬롯의 표현 변화를 평가할 수 있다. M2-B 물리 셀 거리를 억지로 정의하지 않는다.
- H2 의미 role이 유지되면서 물리 프레임이 나뉘거나 합쳐지면 독립 grouping 거리로 검출한다. 역할과 물리 container ID를 혼동하지 않는다.
- H3 전체 선택 영역이 동일하게 이동/확대되거나 페이지 여백이 달라질 때 content-normalized geometry는 불변이다. 개별 role 이동/교환에는 반응한다. page geometry는 삭제하지 않는다.
- 배경: [LayoutGMN (CVPR 2021)](https://arxiv.org/abs/2012.06547)은 레이아웃 요소 간 기하 관계 그래프를 비교한다. [Warrens & van der Hoef (2022)](https://link.springer.com/article/10.1007/s00357-022-09413-z)는 pair-counting partition 지표와 그룹 불균형 문제를 다룬다. 여기서는 같은 의미 role 집합에 대한 positive co-membership Jaccard distance와 상대 geometry를 활용한다. 원 논문 네트워크/ARI를 구현한 것은 아니다. [pair-counting 비교 연구](https://pmc.ncbi.nlm.nih.gov/articles/PMC1802093/).

## 2. 계산 설계
1. 동일 source/input, frozen role inventory, actual supplied image 및 gate evidence. M1 의미/값/관계 및 렌더 적격성은 별도이며 이번은 수동 잠정 판단. 형식 변경을 이유로 적격 판정하지 않는다.
2. Representation: role별 기능적 표현 타입(같은 연결 KV grid, 개별 카드, 기록 행, 분리된 입출금 열 vs 유형 표시 단일 금액 슬롯, summary row/strip, text 등). 타입 불일치 비율. 색상만/테두리만 변경은 타입을 변경하지 않는다. 타입은 아직 연구용 taxonomy로 고정; 역할 inventory 미일치/불명 => null. 실제 read에서 색상과 grouping을 분리해야 한다.
3. Orientation: 동일 의미 field의 가시 label→value slot 방향(right/below 등), 동일 선택 field ID의 불일치 비율. 반복 표의 공용 헤더는 이번 제외. 모호/일부 ID 누락은 null. 값 글자 폭이나 색을 평가하지 않는다.
4. Group: 동일 role 집합의 한 층위 물리 partition. 연결 표/외곽 공유 프레임 vs 독립 카드. 공통 container인 role pair 집합 E를 만들고 D=|E1 Δ E2|/|E1 ∪ E2|. 둘 다 singleton partition이면 0. 역할 두 개 미만 또는 누락/중복/불명 null. split/merge pair 목록과 Rand disagreement도 별도 출력. 그룹 ID 이름/순서 불변. 계층/중첩/미확정 경계는 미지원. 작은 그룹이 많은 negative pair에 묻히는 Rand disagreement와 비교.
5. GA/GB page는 M3 그대로; content는 각 이미지의 같은 role bbox union envelope를 [0,1]²로 독립 정규화한 후 동일 M3 산식 재사용. envelope를 각각 x/y로 정규화하므로 평행이동·균일 스케일·비등방 스케일 및 padding을 제거한다. 비등방 변형이 실제 유용할 가능성이 있으므로 envelope aspect ratio와 page GA/GB는 반드시 함께 보존. 페이지 일부 선택이면 그 부분에 한정; 전체 문서 점수 금지. 정규화 전 scope 및 role identity 일치 확인. 기존 LA/LB/LG는 v4 그대로 별도. 단일 scalar 또는 자동 승인 없음.
6. 이번에는 새 거리 축을 집합 중복 임계값에 자동 반영하지 않는다. 동일 축과 범위를 전 후보에 적용하고 반복 판독 noise / near-duplicate 및 전문가 판단을 보정한 뒤 v4 집합 통계에 연결한다.

## 3. 입력
23개 기존 실제 이미지 기록(이전 관측 포함), 16개 실제 쌍, 새로 직접 확인한 거래내역 3장과 집합건축물대장 3장. 동일 컨텍스트 수동 근사 좌표 및 판독. 별도의 4개 수학적 좌표 변형은 PNG 생성 없이 알고리즘 불변성만 검증한다. 기존 v4의 M1 gate를 그대로 유지, 새 bank/b2 F/R은 전수 값과 문서/렌더 감사가 없으므로 unverified. page 1 scope; 건축물대장 b2와 이전 building은 입력이 다르므로 교차 비교 금지. 원본 경로 및 blob SHA 보존.

## 4. 실제 이미지 결과 (거리)
| Pair | GA page | GA content | GB page | GB content | Group | Repr | Orientation |
|---|---:|---:|---:|---:|---:|---:|---:|
| emp_source → emp_F | 0.039 | 0.137 | 0.002 | 0.003 | 0.000 | 0.000 | 0.000 |
| emp_F → emp_R | 0.991 | 0.918 | 0.204 | 0.303 | 1.000 | 0.600 | 1.000 |
| emp_F → emp_P_swap | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| pay_source → pay_F | 0.319 | 0.076 | 0.005 | 0.003 | 0.000 | 0.000 | 0.000 |
| pay_F → pay_R | 0.542 | 0.542 | 0.120 | 0.120 | 1.000 | 0.500 | 1.000 |
| pay_F → pay_P_drop | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| health_ref → health_values | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | — |
| health_ref → health_merge | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | — |
| health_ref → health_move | 0.333 | 0.826 | 0.373 | 0.630 | 0.000 | 0.000 | — |
| building_ref → building_swap | 0.358 | 0.358 | 0.135 | 0.275 | 0.000 | 0.000 | — |
| building_ref → building_row_reorder | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | — |
| family_ref → family_swap | 0.635 | 0.635 | 0.137 | 0.572 | 0.000 | 0.000 | — |
| bank_source → bank_F | 0.077 | 0.097 | 0.002 | 0.004 | 0.000 | 0.000 | 0.000 |
| bank_F → bank_R | 0.748 | 0.674 | 0.396 | 0.475 | 1.000 | 0.600 | 1.000 |
| b2_source → b2_F | 0.157 | 0.099 | 0.015 | 0.025 | 0.000 | 0.000 | 0.000 |
| b2_F → b2_R | 0.921 | 0.700 | 0.256 | 0.341 | 1.000 | 0.000 | 0.000 |

### 4.1 이미지별 해석
- [emp_source](../../../../legacy/datasets/validation_20261202/sources/employment_certificate/source.png) (baseline): 통합 표: 인적·재직·발급 그룹. 동일한 연결 격자의 인적/재직/발급 band; 라벨 오른쪽 값 슬롯.
- [emp_F](../../../../legacy/datasets/validation_20261202/candidates/employment_certificate/F.png) (pilot_eligible): 충실 재현. 주요 업무 값과 역할, 병합 구조 유지. 동일한 연결 격자의 인적/재직/발급 band; 라벨 오른쪽 값 슬롯.
- [emp_P_swap](../../../../legacy/datasets/validation_20261202/candidates/employment_certificate/P_swap.png) (rejected): 성명·대표이사 값 교환. 가시 표 구조는 F와 동일. 동일한 연결 격자의 인적/재직/발급 band; 라벨 오른쪽 값 슬롯.
- [emp_R](../../../../legacy/datasets/validation_20261202/candidates/employment_certificate/R.png) (pilot_eligible): 발급 영역을 상단 이동, 카드형 재설계. 보이는 값과 역할 유지; 인장·전화번호 근접은 별도 감사 필요. 분리된 세 카드 영역; 각 필드 라벨 아래 값. 물리적 그룹과 업무 역할은 별개.
- [pay_source](../../../../legacy/datasets/validation_20261202/sources/pay_stub/source.png) (baseline): 월별·비정기 지급 분류와 공제/계산 방법. 지급/공제/실수령액은 같은 연결 표. 근로현황은 헤더 아래 값.
- [pay_F](../../../../legacy/datasets/validation_20261202/candidates/pay_stub/F.png) (pilot_eligible): 충실 재현, 주요 값과 구분 보존. 지급/공제/실수령액은 같은 연결 표. 근로현황은 헤더 아래 값.
- [pay_P_drop](../../../../legacy/datasets/validation_20261202/candidates/pay_stub/P_drop.png) (rejected): 사번·지급액 합계 등 고정 값 누락; 구조 동일. 지급/공제/실수령액은 같은 연결 표. 근로현황은 헤더 아래 값.
- [pay_R](../../../../legacy/datasets/validation_20261202/candidates/pay_stub/R.png) (unverified): 지급/공제 분리, 근로 KV 재설계. 794×1228 페이지 및 비정기 지급 빈값을 해당없음으로 표현; 정책 확인 전 보류. 지급·공제 카드와 실수령액 banner 분리. 근로현황 라벨 우측 값. 빈값/페이지 정책 보류 유지.
- [health_ref](../../../../experiments/EVALUATION/m3_gpt_v4/validation_pack/validation_pack/images/health_ref.png) (baseline): 원천 자격내역 표: 5열, 3개 레코드. 표 내부 병합은 기존 LB로 검출하며 표현 유형은 그대로.
- [health_values](../../../../experiments/EVALUATION/m3_gpt_v4/validation_pack/validation_pack/images/health_values.png) (rejected): 취득일·상실일 값 변경. 동일 입력 위반; 구조 불변성 대조. 표 내부 병합은 기존 LB로 검출하며 표현 유형은 그대로.
- [health_merge](../../../../experiments/EVALUATION/m3_gpt_v4/validation_pack/validation_pack/images/health_merge.png) (unverified): 3번째 기록의 두 날짜 칸 병합, 귀속이 모호해 보류. 표 내부 병합은 기존 LB로 검출하며 표현 유형은 그대로.
- [health_move](../../../../experiments/EVALUATION/m3_gpt_v4/validation_pack/validation_pack/images/health_move.png) (pilot_eligible): 표 전체 하단 이동, 헤더와 기록 내용 보존. 표 내부 병합은 기존 LB로 검출하며 표현 유형은 그대로.
- [building_ref](../../../../experiments/EVALUATION/m3_gpt_v4/validation_pack/validation_pack/images/building_ref.png) (baseline): 기본정보·전유·공용·소유자·가격. 주요 4개 영역은 하나의 외곽 표 프레임. 역할 위치 변화는 grouping과 구분.
- [building_swap](../../../../experiments/EVALUATION/m3_gpt_v4/validation_pack/validation_pack/images/building_swap.png) (pilot_eligible): 전유와 공용 영역을 함께 이동, 역할·값 유지. 주요 4개 영역은 하나의 외곽 표 프레임. 역할 위치 변화는 grouping과 구분.
- [building_row_reorder](../../../../experiments/EVALUATION/m3_gpt_v4/validation_pack/validation_pack/images/building_row_reorder.png) (pilot_eligible): 기본정보 두 행 교환, 역할과 값 유지. 주요 4개 영역은 하나의 외곽 표 프레임. 역할 위치 변화는 grouping과 구분.
- [family_ref](../../../../experiments/EVALUATION/m3_gpt_v4/validation_pack/validation_pack/images/family_ref.png) (baseline): 본인·가족·등록기준지 기준. 세 개 독립 가시 표. 순서만 변동.
- [family_swap](../../../../experiments/EVALUATION/m3_gpt_v4/validation_pack/validation_pack/images/family_swap.png) (pilot_eligible): 본인·가족 표 순서 교환, 역할과 레코드 유지. 세 개 독립 가시 표. 순서만 변동.
- [bank_source](../../../../legacy/datasets/validation_20261202/sources/bank_statement/source.png) (baseline): 계좌정보 3행 2쌍, 거래 20행 및 합계 행. 입금/출금 별도 열.
- [bank_F](../../../../legacy/datasets/validation_20261202/candidates/bank_statement/F.png) (unverified): 충실 재현: 거래 20행 및 합계 하단, 입출금 분리 열. 전체 값 전수 감사 전 보류.
- [bank_R](../../../../legacy/datasets/validation_20261202/candidates/bank_statement/R.png) (unverified): 계좌 카드 3열 2행; 합계 상단 strip; 거래는 입금/출금의 종류 텍스트+단일 금액 슬롯. 20행 표시 확인, 전수 값·빈값 동등성 미감사.
- [b2_source](../../../../legacy/datasets/validation_20261202/sources/building_register/source.png) (baseline): 합성 집합건축물대장 제공 1페이지. 외곽 통합 표 내부 좌측 전유/공용, 우측 소유자/가격.
- [b2_F](../../../../legacy/datasets/validation_20261202/candidates/building_register/F.png) (unverified): 충실 재현: 원본과 비슷한 물리 구획 및 role 배치, 너비 1151. 제공 페이지 전수 감사 미완료.
- [b2_R](../../../../legacy/datasets/validation_20261202/candidates/building_register/R.png) (unverified): 소유자 전폭 상단, 전유/가격 좌우, 공용 전폭 하단. 다섯 독립 가시 프레임; 내부 row 형식은 대체로 유지. 전체 문서/값 감사 미완료.

- 재직 F→R: 표가 카드로 바뀌었고 세 업무 role의 물리적 연결이 끊겼다. Orientation은 12개 선택 label-value 슬롯에서 모두 변경. 기존 LB null을 대체하는 것이 아니라 표현/그룹 축을 추가한다. GA content가 여전히 큰 경우 role 재배치 자체와 크기/형상 변화를 의미; 무조건 낮아야 한다는 가설은 없다.
- 급여 F→R: 지급/공제/실수령액의 공유 표가 세 독립 프레임으로 나뉨. 근로현황 7개 슬롯 방향 변경. R은 빈값/페이지 정책 미검증으로 gate 보류. 원천→F는 충실 재현인데 page GA가 민감한 반례; content 정규화로 얼마나 감소하는지 표에서 확인. 모든 내부 행 높이 차이까지 사라지지는 않는다.
- 거래내역 F→R: 계좌 카드화, 입금/출금 통합 슬롯, 합계 행 상단 독립 분리. 20행으로 보이지만 각 값의 완전 일치/빈값 표현 동등성 미검증. 재설계라는 이름만으로 적격 처리하지 않는다.
- 집합건축물대장 b2 F→R: 소유자/전유/공용/가격의 물리 프레임 분리와 역할 재배치. row 표현이 유지되므로 representation=0이 정상. Group/Global 축은 반응한다. 건물의 원본/충실 재현은 너비와 여백 차이를 포함.
- 건강보험 병합은 representation=0인 정상적인 구분이다. 기존 LB가 셀 수준 변경 검출; 적격성 불확실. 영역 이동은 grouping 불변, geometry 변화.
- P_swap/P_drop과 values_only는 거리 0이어도 gate에서 거절한다. 본 축은 의미 충실도를 대신하지 않는다.

## 5. 좌표 수준 nuisance 대조
| Pair | GA page | GA content | GB page | GB content | Group | Repr | Orientation |
|---|---:|---:|---:|---:|---:|---:|---:|
| emp_F → emp_F_translate | 0.535 | 0.000 | 0.024 | 0.000 | 0.000 | 0.000 | 0.000 |
| emp_F → emp_F_scale | 0.865 | 0.000 | 0.046 | 0.000 | 0.000 | 0.000 | 0.000 |
| emp_F → emp_F_padding | 0.978 | 0.000 | 0.087 | 0.000 | 0.000 | 0.000 | 0.000 |
| emp_F → emp_F_anisotropic | 0.585 | 0.000 | 0.009 | 0.000 | 0.000 | 0.000 | 0.000 |

순수 좌표 평행이동/균일축소/페이지 padding/비등방 변형에서 content geometry 0을 기대했다. 실제 이미지로 재렌더링한 실험은 아니다. 비등방 스케일과 전역 이동을 다양성에서 완전히 제외할지는 사용자 목적에 따라 결정해야 한다. content normalized와 page distance를 함께 출력하는 것이 안전하다.

## 6. 검증·실행
41/41 회귀 체크 통과. 기존 M3 스킬 코드 blob 01c543c725c55ff8434fbc8f2b1fd198ed5420c7. 연결 JS 런타임에서 직접 계산. 별도 Node CLI checkout 실행은 미수행.
```bash
node skills/docgen-m4-diversity/scripts/m4_representation_v4_1.cjs experiments/EVALUATION/m4_gpt_v4/representation_v4_1/observations.json /tmp/m4-repr.json
node experiments/EVALUATION/m4_gpt_v4/representation_v4_1/test.cjs
```
[상세 이미지 사례집](report.html) · [관측](observations.json) · [결과](results.json) · [테스트](tests.json)

## 7. 결론 및 남은 검증
표→카드와 영역 분할의 미측정 문제를 보완할 명시적 축을 확보했다. 새로운 taxonomy와 그룹 관측은 1차 feasibility이며 독립 검증이 아니다. 역할별 표현 타입은 coarseness에 민감하고 표의 셀 세부구조를 대체하지 않는다. Group은 외곽 프레임 판독/층위 의존적이며, singleton과 split의 정당성은 의미/값 gate에서 별도 확인해야 한다. Content 정규화는 가장자리 역할 누락이나 outlier에 민감하고, 정규화 프레임 변화가 다른 role의 거리까지 전파될 수 있다. H1~H3의 수학적/선택 사례 지지는 확보, 운영 승격 보류. 다음: 8종 F/R/Q 전체 독립 role/partition/slot 판독, 동결 taxonomy와 inter-rater agreement, 실제 스타일/scale/여백 렌더 통제, 동일 유형 강도 ladder, pairwise 인간 순위, 측정 noise/near duplicate threshold와 동일 적격 집합에서 full matrix 검증. KIE 학습 효용은 별도.
