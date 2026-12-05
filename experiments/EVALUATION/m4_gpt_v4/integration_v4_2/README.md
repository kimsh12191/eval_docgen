# M4 v4.2 — 통합 연구 기준선 및 near-duplicate 감사
2026-12-05. 기존 v4·v4.1 산식/관측 보존. M4의 기본 연구 실행을 통합하되 운영 승인, 전 문서 scalar, 자동 근접 중복 임계값은 확정하지 않는다. M1~M3 및 M5 산식 변경 없음.

## 1. 선행 연구 재검토
- Warrens & van der Hoef (2022), [Understanding the Adjusted Rand Index and Other Partition Comparison Indices Based on Counting Object Pairs](https://doi.org/10.1007/s00357-022-09413-z): pair-counting 지표의 큰 그룹 편향. positive co-membership Jaccard와 전체 pair disagreement가 상이한 분모임을 확인. 둘 다 보고하고 count를 보존한다. ARI를 diversity distance로 임의 치환하지 않는다.
- Patil et al. (CVPR 2021), [LayoutGMN](https://arxiv.org/abs/2012.06547): layout 요소와 관계의 구조 매칭. 현재 의미 role 고정 M2/M3는 해당 원리를 참고하되 학습형 모델 전체를 재현하지 않는다.
- Arroyo et al. (CVPR 2021), [Variational Transformer Networks / Google Research 설명](https://research.google/blog/using-variational-transformer-networks-to-automate-document-layout-design/): DocSim 기반 실제 샘플 최근접 고유 매칭으로 분포 다양성 평가. 현재 목적은 동일 입력 후보 집합의 중복이므로 reference coverage와 동일한 지표는 아니다.
- [Precision-Recall / scikit-learn](https://scikit-learn.org/stable/auto_examples/model_selection/plot_precision_recall.html): 임계값 sweep, precision/recall trade-off. 여기서는 서식 단위 leave-one-form-out과 반례 감사. 별도 독립 평가자가 없어 탐색 결과로 제한한다.

## 2. Grouping 검증
| F→R | 변화 co-membership pair 수 | 가능한 모든 role pair | Jaccard 거리 | Rand disagreement |
|---|---:|---:|---:|---:|
| bank | 1 | 10 | 1.000 | 0.100 |
| pay | 3 | 15 | 1.000 | 0.200 |
| emp | 3 | 10 | 1.000 | 0.300 |
| b2 | 6 | 10 | 1.000 | 0.600 |

Jaccard는 양의 관계의 전부 소실에 모두 1.0. Rand disagreement는 전체 role pair 중 바뀐 비율이므로 포화 구분 가능하나 singleton/많은 무관 pair가 작은 그룹 변경을 희석한다. 두 점수를 별도 유지한다. 다른 서식 간 우열 근거로 사용하지 않는다. 6 role의 동일 partition에서 순차 분리하는 수학적 ladder:
| 분리 단계 | Jaccard | Rand disagreement | changed pairs |
|---:|---:|---:|---:|
| 0 | 0.000 | 0.000 | 0 |
| 1 | 0.333 | 0.333 | 5 |
| 2 | 0.600 | 0.600 | 9 |
| 3 | 0.800 | 0.800 | 12 |
| 4 | 0.933 | 0.933 | 14 |
| 5 | 1.000 | 1.000 | 15 |
마지막 singleton 분리 단계의 동일 partition plateau는 정상. 실제 F/R 이미지 외에는 partition 산식 통제이고 새 렌더가 아니다.

## 3. Near duplicate calibration pilot
실제 재직·급여·거래내역·건축물대장 원천→F(유사) 4쌍과 F→R(상이) 4쌍을 동일 컨텍스트에서 시각 라벨링했다. M1 적격 판정과 별도 구조 라벨이며 독립 전문가 gold 아님. 공통으로 확보한 coarse 축 GA_content, GB_content, group_rand, representation 사용. 전자는 공통 t, 후자는 0. 후보 t=.025/.05/.075/.10/.125/.15/.20/.25/.30. 학습 서식에서 FP 최소, TP 최대, 가장 작은 t 순으로 선택. 서식 단위 leave-one-form-out 결과:
| holdout 서식 | 선택 t | TP | FP | TN | FN | unknown |
|---|---:|---:|---:|---:|---:|---:|
| emp | 0.100 | 0 | 0 | 1 | 1 | 0 |
| pay | 0.150 | 1 | 0 | 1 | 0 | 0 |
| bank | 0.150 | 1 | 0 | 1 | 0 | 0 |
| b2 | 0.150 | 1 | 0 | 1 | 0 | 0 |
전체 8쌍에 적합한 t=0.150, TP=4, FP=0, TN=4, FN=0. 이는 train-fit 수치이지 독립 성능 아님. 실제 렌더 반례:
| 비교 | 기대 유사 | coarse 판정 | LA | LB | GA content | GB content |
|---|---|---|---:|---:|---:|---:|
| family_ref → family_move_1 | yes | duplicate | 0.000 | 0.000 | 0.015 | 0.010 |
| family_ref → family_swap | no | distinct | 0.000 | 0.000 | 0.635 | 0.572 |
| family_ref → family_cell_line | no | duplicate | 0.000 | 0.235 | 0.000 | 0.000 |
| building_ref → building_row_reorder | no | duplicate | 0.600 | — | 0.000 | 0.000 |
| crop_ref → crop_split | no | unknown | 0.000 | 0.066 | — | — |
| health_ref → health_merge | no | duplicate | 0.000 | 0.083 | 0.000 | 0.000 |
가족관계 본인 표 10px 이동 PNG는 같은 템플릿으로 보임. 본인 이름 셀에 세로 경계 추가 PNG는 Global/representation 불변이지만 LB가 반응한다. 건축물대장 내부 행 교환은 LA만 반응. 작은 셀 분할/병합은 구조 변화 라벨로 두었으나 실제 KIE 효용과 threshold 정책은 추가 판단 필요. Global-only near duplicate를 기본값으로 승격하지 않는다. **구조 거리의 임계값을 교차 축 공통으로 확정할 근거가 부족하다.** 실제 이미지에 대한 독립 VLM 재판독이 없으므로 noise 분포도 미측정이다.

## 4. 통합 실행 계약
- 이미지 동일 SHA/동일 고정 scope의 기존 관측을 합친다. 동일 source_id/input_id, 전체 의미/고정 값·개수·렌더 및 필요시 annotation 검증 선행. 이번은 provisional gate만 사용. 원천은 control, 의도 결함은 자연 생성 denominator 제외. bank/b2 F/R은 적격 미검증. n<2면 unavailable.
- v4 LA/LB/LG, page GA/GB, v4.1 content GA/GB, group Jaccard/Rand, representation, orientation을 한 쌍 출력에서 동시에 제공. null, coverage, raw region diagnostics 유지. 표→카드 LB를 임의 1로 환산 금지. Grouping의 분모/변경 role pair 보존. 입력에 없는 관측은 생성하지 않는다.
- 성분별 전체 pair matrix가 있을 때 mean/NN; observed mean은 부분 진단. 집합마다 사전 고정 profile axes 및 scope reason, exact-scoped duplicate(0+수치 epsilon). 어떤 축에서 차이 확인되면 distinct, 모든 선언 축이 측정되고 0이면 duplicate, 나머지는 unknown. 누락을 0으로 처리하지 않음. 불완전 분류는 pair/member rate null 및 하한/상한을 출력. 이는 선언한 선택 영역 동등성이지 전체 템플릿 중복 보증이 아니다.
- Near profile은 별도 calibration ID 및 축별 threshold가 명시될 때만 연구 진단 실행; 기본 null. 이번 coarse fit 결과 자동 적용 금지. 전체 문서 및 near threshold 승격은 독립 평가 뒤. scalar=null, production_status=design_pending.
- 기존 두 계산기를 import하여 연산 재사용. 모델 판독을 자동 호출하는 프로그램은 아니며 SKILL.md 절차를 따른다.

## 5. 전체 쌍별 실측 거리
| pair | LA | LB | LG | GA page | GB page | GA content | GB content | Jaccard | Rand | Repr | Orientation |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| health_ref → health_values | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | — |
| health_ref → health_merge | 0.000 | 0.083 | — | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | — |
| health_ref → health_move | 0.015 | 0.000 | 0.001 | 0.333 | 0.373 | 0.826 | 0.630 | 0.000 | 0.000 | 0.000 | — |
| health_merge → health_move | 0.015 | 0.083 | — | 0.333 | 0.373 | 0.826 | 0.630 | 0.000 | 0.000 | 0.000 | — |
| crop_ref → crop_split | 0.000 | 0.066 | — | — | — | — | — | — | — | — | — |
| building_ref → building_swap | 0.000 | — | — | 0.358 | 0.135 | 0.358 | 0.275 | 0.000 | 0.000 | 0.000 | — |
| building_ref → building_row_reorder | 0.600 | — | — | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | — |
| building_swap → building_row_reorder | 0.600 | — | — | 0.358 | 0.135 | 0.358 | 0.275 | 0.000 | 0.000 | 0.000 | — |
| family_ref → family_swap | 0.000 | 0.000 | 0.000 | 0.635 | 0.137 | 0.635 | 0.572 | 0.000 | 0.000 | 0.000 | — |
| emp_source → emp_F | 0.007 | 0.000 | 0.000 | 0.039 | 0.002 | 0.137 | 0.003 | 0.000 | 0.000 | 0.000 | 0.000 |
| emp_source → emp_R | 0.134 | — | — | 0.991 | 0.204 | 0.917 | 0.301 | 1.000 | 0.300 | 0.600 | 1.000 |
| emp_F → emp_R | 0.132 | — | — | 0.991 | 0.204 | 0.918 | 0.303 | 1.000 | 0.300 | 0.600 | 1.000 |
| emp_F → emp_Q | — | — | — | 0.278 | 0.028 | 0.388 | 0.038 | — | — | — | — |
| emp_F → emp_P_swap | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| pay_source → pay_F | 0.015 | 0.000 | 0.010 | 0.319 | 0.005 | 0.076 | 0.003 | 0.000 | 0.000 | 0.000 | 0.000 |
| pay_source → pay_R | 0.364 | — | — | 0.512 | 0.123 | 0.548 | 0.122 | 1.000 | 0.200 | 0.500 | 1.000 |
| pay_F → pay_R | 0.364 | — | — | 0.542 | 0.120 | 0.542 | 0.120 | 1.000 | 0.200 | 0.500 | 1.000 |
| pay_F → pay_Q | — | — | — | 0.620 | 0.016 | 0.364 | 0.016 | — | — | — | — |
| pay_F → pay_P_drop | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| bank_source → bank_F | — | — | — | 0.077 | 0.002 | 0.097 | 0.004 | 0.000 | 0.000 | 0.000 | 0.000 |
| bank_F → bank_R | — | — | — | 0.748 | 0.396 | 0.674 | 0.475 | 1.000 | 0.100 | 0.600 | 1.000 |
| b2_source → b2_F | — | — | — | 0.157 | 0.015 | 0.099 | 0.025 | 0.000 | 0.000 | 0.000 | 0.000 |
| b2_F → b2_R | — | — | — | 0.921 | 0.256 | 0.700 | 0.341 | 1.000 | 0.600 | 0.000 | 0.000 |
| family_ref → family_move_1 | 0.000 | 0.000 | 0.000 | 0.010 | 0.008 | 0.015 | 0.010 | 0.000 | 0.000 | 0.000 | — |
| family_ref → family_cell_line | 0.000 | 0.235 | — | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | — |

## 6. 통합 집합 검증
| 집합 | 시도/적격/거절/보류 | GA content 평균 | GA content NN | exact 중복 구성원율 | 선언 축 coverage | status |
|---|---:|---:|---:|---:|---:|---|
| emp_natural | 3/2/1/0 | 0.918 | 0.918 | 0.000 | 1.000 | scoped_research |
| pay_natural | 3/1/1/1 | — | — | — | — | insufficient_eligible |
| health_control | 4/2/1/1 | 0.826 | 0.826 | 0.000 | 1.000 | scoped_research |
| building_control | 3/3/0/0 | 0.239 | 0.119 | 0.000 | 1.000 | scoped_research |
| duplicates_10 | 10/10/0/0 | 0.000 | 0.000 | 1.000 | 1.000 | scoped_research |
| outlier_9_1 | 10/10/0/0 | 0.072 | 0.036 | 0.900 | 1.000 | scoped_research |
| two_modes_5_5 | 10/10/0/0 | 0.199 | 0.000 | 1.000 | 1.000 | scoped_research |
| three_distinct | 3/3/0/0 | 0.239 | 0.119 | 0.000 | 1.000 | scoped_research |
| bank_natural | 2/0/0/2 | — | — | — | — | insufficient_eligible |
| building_natural | 2/0/0/2 | — | — | — | — | insufficient_eligible |
clone controls는 독립 생성 아님. natural 집합의 의도 결함을 denominator에서 제외한 새 정책으로 v4와 yield 직접 비교 금지. 급여 F만 적격, bank/b2 모두 보류. 실제 자연 적격 F/R 집합은 재직 2장뿐이므로 분포 수준 검증 미완료.

## 7. 재현 및 한계
43/43 regression checks 실행 통과. 기존 엔진 blob SHA와 관측 provenance 저장. JS 연결 환경에서 함수 직접 실행; 별도 Node CLI/독립 판독은 미실행. 
```bash
node skills/docgen-m4-diversity/scripts/m4_integrated_v4_2.cjs experiments/EVALUATION/m4_gpt_v4/integration_v4_2/observations.json /tmp/m4.json
node experiments/EVALUATION/m4_gpt_v4/integration_v4_2/audit.cjs
node experiments/EVALUATION/m4_gpt_v4/integration_v4_2/test.cjs
```
[이미지 사례집](report.html) · [관측](observations.json) · [결과](results.json) · [임계값 및 grouping 감사](audit.json) · [검증](tests.json). 후속: 전체 24 자연 생성 독립 M1/값/렌더 gate, complete scope, 반복 VLM noise, 다수 적격 생성/서식과 blind human labels, 근접 threshold held-out 및 downstream KIE. 연구 기본 스킬로 승격 가능하지만 운영 수준 타당성은 미완료.


## 8. Guarded near-duplicate probe (후속)
공통 coarse 축에 LA(가설 .05) 및 LB(물리 격자 변화에 민감하도록 0)를 추가한 명시적 선택 영역 profile. 임계값은 **운영 보정값이 아니다**. 관측 축 하나라도 초과하면 distinct, 초과가 없고 누락이 있으면 unknown. 이 실험은 표 비교용 profile의 보수성을 보여주며, 표→카드/비표에 무조건 LB를 요구하는 일반 규칙이 아니다. 비적용 축과 미판독 축을 구분하고 실제 전체 구조 inventory에 맞춰 profile을 사전 선언해야 한다.

| Pair | 기대 동일 | Guarded | LA | LB |
|---|---|---|---:|---:|
| emp_source → emp_F | yes | duplicate | 0.007 | 0.000 |
| emp_F → emp_R | no | distinct | 0.132 | — |
| pay_source → pay_F | yes | duplicate | 0.015 | 0.000 |
| pay_F → pay_R | no | distinct | 0.364 | — |
| bank_source → bank_F | yes | unknown | — | — |
| bank_F → bank_R | no | distinct | — | — |
| b2_source → b2_F | yes | unknown | — | — |
| b2_F → b2_R | no | distinct | — | — |
| family_ref → family_move_1 | yes | duplicate | 0.000 | 0.000 |
| family_ref → family_swap | no | distinct | 0.000 | 0.000 |
| family_ref → family_cell_line | no | distinct | 0.000 | 0.235 |
| building_ref → building_row_reorder | no | distinct | 0.600 | — |
| crop_ref → crop_split | no | distinct | 0.000 | 0.066 |
| health_ref → health_merge | no | distinct | 0.000 | 0.083 |

6/6 추가 확인. 전체 14쌍: {"tp":3,"tn":9,"fp":0,"fn":0,"unknown":2}. 결측으로 abstain한 사례를 성공에 포함하지 않는다. 구조 변화의 세 반례 및 crop split은 검출하지만 관측 부족인 실제 충실 재현은 보류한다. 독립 판독 노이즈에 대한 보정 및 추가 held-out 평가 전 near 기본값 없음. [실험 코드](guarded_probe.cjs) · [결과](guarded_probe.json).
