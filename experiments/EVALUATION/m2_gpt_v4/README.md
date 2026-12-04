# M2 — Local Spatial Structure Preservation (v4.2 연구 후보)

> 원본 문서와 생성 이미지 사이에서 **동일 의미 요소의 국소 공간 관계와 표의 세부 물리 셀 구획이 얼마나 비슷한지** 평가한다. 특히 원본 특유의 비정형 병합·분할, 행별 열 구성, 빈 셀 및 국소 경계를 보존하는지를 확인한다.

**2026-12-05 KST 기준:** M2-A/B 실험 구현, 실제 이미지 대표 영역 평가, 통제 격자 산식 검증, 매칭 실패 수정 및 비정형 구획 보존 진단을 수행했다. 신규 aligned B는 명시적 축 대응이 있는 경우 사용할 수 있는 실험 후보이며, 독립 이미지 판독과 전체 문서 검증은 미완료다. 실험 당시 기존 기본 스킬 및 M4는 변경하지 않았다. **후속 통합(2026-12-05): v4 A / v4.2 aligned B를 [기본 연구 스킬](../../../skills/docgen-m2-local/SKILL.md)로 반영했다.** 산식 및 실험 결과는 그대로이며 독립 검증·M4 연결은 미완료다.

- [스킬](../../../skills/docgen-m2-local/SKILL.md) · [A/B 명세](../../../skills/docgen-m2-local/references/local_ab_v4.md) · [aligned B 명세](../../../skills/docgen-m2-local/references/irregular_aligned_v4.md)
- [초기 실제 이미지 사례집](comparison.html) · [24개 생성본 사례집](generation_comparison.html) · [비정형 구획 검증 사례집](irregular_structure/comparison.html)
- Metric IDs: `M2_local_ab_v1` (초기 A/B), `M2_B_aligned_detail_v1` (후속 B 실험). 서로 다른 대응 방식의 결과를 동일 버전으로 혼용하지 않는다.

## 1. 연구 배경 및 평가 목적

원본 서식에서 HTML을 생성해 KIE 학습데이터를 만들 때, 의미 필드가 모두 남아 있고 문서 전체 배치가 유사해도 복잡한 표가 단순한 규칙적 격자로 바뀌는 경우가 있다. 특히 금융·행정 서식은 행마다 열 수가 다르거나 분류 셀이 여러 행을 포함하며, 빈 입력칸 자체도 서식의 중요한 구성이다. 이를 M1 의미 점수나 M3 전역 배치 점수로 대신 측정할 수 없다.

| 지표 | 평가 목적 | 대표 사례 |
|---|---|---|
| M1 | 업무 정보 및 의미 관계 보존 | 채무자와 설정자의 역할 구분 |
| M2-A | 동일 의미 요소의 영역 내부 위치 및 공간 관계 | 은행코드가 같은 표 안에서 왼쪽으로 이동 |
| M2-B | 물리 셀 구획 및 국소 경계의 재현 | 병합 헤더, rowspan, 빈 셀 분할 |
| M3 | 정보 영역의 페이지 내 전역 배치 | 표 전체가 문서 하단으로 이동 |

M2는 **원본 대비 재현 유사도**이지 모든 생성 결과의 품질을 판단하는 절대 척도가 아니다. 원본 구조 재현을 요구하는 생성에서는 M2가 높은 것이 기대되지만, 명시적으로 다른 레이아웃을 요구하는 생성에서는 M1이 높고 M2가 낮아도 유용할 수 있다. M4 다양성이나 M5 렌더링 판단과 자동으로 결합하지 않는다.

| 변형 | A | B 구조 | 기타 |
|---|---|---|---|
| 값만 변경, 구획 유지 | 유지 | 유지 | 글자 길이 변화가 실제 위치를 바꾼 경우 별도 |
| 동일 격자에서 의미 필드 교환 | 감소 | 유지 | M1 의미 관계 오류는 별개 |
| 빈 셀 분할 | 유지 가능 | 감소 | 텍스트 없는 셀도 평가 |
| 비정형 헤더 단순화 | 유지 가능 | 감소 | 특징 경계 진단 |
| 열 너비·행 높이 변경 | 감소 가능 | 유지 | B Geometry 변화 |
| 영역 전체 이동/비례 확대 | 유지 | 유지 | M3에서 배치 평가 |
| 정상 반복 행 수 변경 | 스키마 위치 기준 검토 | 템플릿과 instance 구분 | 고정 서식 빈 행은 함부로 제거하지 않음 |
| 표→KV 목록 | 변화 가능 | representation_changed | 의미 보존과 구분 |

### 연구 가설
- H1 Invariance: 셀 ID, 값, 전체 위치 및 축 크기 변화가 물리 구조를 변경하지 않으면 B Topology 유지.
- H2 Sensitivity: 병합/분할, 빈 셀, 같은 셀 개수의 구획 재배치도 검출. A/B는 의미 위치 변화와 물리 구획 변화를 구별.
- H3 Monotonicity: 동일한 구조 변경을 누적하면 구조 유사도가 감소.
- H4 Fine-grained detail: 많은 정상 셀이 특징적인 원본 구획의 손실을 가리지 않아야 한다.
- H5 Robustness: 물리 좌표 변경 때문에 정상 셀이 잘못 대응되거나, 한 개 특징 오류만으로 전체 점수가 0이 되는 문제를 피한다.
- H6 Reliability/utility: 독립 시각 판독, 전체 문서 평가, KIE 학습 효용은 후속 검증.

## 2. 배경 지식 및 선행 연구

### 2.1 M1 graph에서 공간 graph로
M1의 role-aware 의미 대응을 재사용하면 각 필드가 어느 역할에 속하는지 이미 결정된 상태에서 공간 차이를 평가할 수 있다. 의미 Node를 바꿔 끼워 점수를 최대화하면 위치 교환이 사라지므로 금지한다. 의미 Edge에 별도 물리 좌표가 있는 것이 아니라 양 endpoint의 위치·상대 벡터를 비교한다.

M2-A는 현재 라벨 중심을 중심으로 개발했으며, 실제 label-value/slot 영역과 전체 M1 graph export 연동은 아직 완성하지 않았다.

### 2.2 표 구조는 무엇인가
표를 하나의 사각형이나 균일한 행렬로 평가하는 대신, 가능한 행·열 경계를 ordered atomic lattice로 표시하고, 같은 ID가 차지하는 연속적인 사각 영역을 하나의 물리 셀로 읽는다. 반복 ID는 병합, 새로운 ID는 구획을 나타낸다. 빈 셀도 실제 물리 셀이다. 가로/세로 인접관계는 서로 다른 두 물리 셀이 경계를 공유할 때 발생한다.

```text
원본:                      생성본:
h h h h h                  h1 h2 h3 h4 h5
a b c d e                  a  b  c  d  e
f g i j k                  f  g  i  j  k
```

원본의 헤더 1개가 5개로 분할됐다. atomic slot의 총 개수는 동일하지만 물리 셀 및 인접관계가 바뀌었다. 그 특징은 내부 세로 경계가 헤더에서 끊기는 위치에도 나타난다.

### 2.3 주요 참고 연구와 실제 재사용

| 연구 | 가져온 개념 | 실제 구현 범위 |
|---|---|---|
| [LayoutGMN](https://openaccess.thecvf.com/content/CVPR2021/html/Patil_LayoutGMN_Neural_Graph_Matching_for_Structural_Layout_Similarity_CVPR_2021_paper.html) | 의미 요소와 상대 공간 벡터 | A의 고정 의미 대응 및 거리 계산, 학습 GMN 미실행 |
| [GriTS](https://arxiv.org/abs/2203.12555) | 2D grid alignment 및 Topology/Location 분리 | 기존 저장소 점수 비교, 이 단계 신규 원본 구현 없음 |
| [CARTE](https://github.com/naver-ai/carte) | 대응 셀의 인접관계 집계 | adjacency F1 개념, 원 논문의 parameter-free matching 미실행 |
| [Split, Embed and Merge](https://arxiv.org/abs/2107.05214) | separator lattice와 spanning cell | 논리 격자 표현, 원 모델 미실행 |
| [Graph-based table structure recognition](https://snu.elsevierpure.com/en/publications/deep-learning-and-graph-based-approach-to-table-structure-recogni/) | 평면 그래프의 셀 face·junction | 국소 경계 및 T-junction 표현 참고 |
| [TSRNet](https://www.sciencedirect.com/science/article/pii/S0031320322004265) | 복잡한 서식·빈 셀·인접 관계 판독 | 구조 판독 문제의 배경 |
| [TEDS-Struct](https://github.com/ibm-aur-nlp/PubTabNet/blob/master/src/metric.py) | HTML tree edit 기반 구조 비교 | 조사만, 실행 비교 미완료 |

이 연구들의 표현 및 평가 원리를 조합한 것이다. 신규 특징 점수는 해당 논문의 공식 지표가 아니고, 원 논문 전체를 재현했다고 주장하지 않는다. [초기 선행연구](related_work.md) · [비정형 구획 기술보고서](irregular_structure/TECHNICAL_REPORT.md).

## 3. 현행 실험 산식

### 3.1 M2-A — Semantic Layout
원본과 생성에서 같은 의미 ID로 대응된 Node의 위치 p, q를 해당 영역 bbox의 x/y 축으로 독립 정규화한다. 스키마 헤더를 비교할 때는 동일 의미의 헤더 band를 사용하고, 전체 인스턴스 위치 평가로 확대 해석하지 않는다.

```text
node_i = 1 - L_inf(p_i - q_i)
pair_ij = 1 - min(1, L_inf((p_j-p_i)-(q_j-q_i)))
A = min(mean(node), mean(pair), mean(grounded_semantic_edge_if_available))
```

실제 의미 Edge의 endpoint가 모두 grounded인 경우에만 해당 관계 벡터 점수를 포함한다. 모든 쌍의 공간 벡터는 의미 Edge 자체와 구분한다. 대응 개수, 양쪽 coverage, 최대 변위와 개별 Node/Pair 결과를 보존한다. 일치할 의미 요소가 없거나 중요한 판독 불확실성이 있으면 해당 범위 점수는 null이다.

현재 실제 이미지 입력은 선택한 라벨 중심 좌표다. 크기·값 슬롯·완전한 M1 graph grounding은 아직 미구현/미검증이며, 별도의 라벨→값 시작점 진단 실험만 있다. 좌표 판독 자체의 오차를 줄이기 위한 기준과 반복 검증이 필요하다.

### 3.2 M2-B — Overall Cell Structure
초기 v4는 물리적으로 정규화한 bbox의 overlap/min(area) >= .5로 연결 성분을 구성했다. 실제 퇴직연금 Sonnet 사례에서 열 너비 변화와 rowspan 분할이 함께 발생하자 정상 셀까지 잘못 매칭됐다.

v4.2 후보는 **공간 좌표의 유사성을 대응의 결정 기준으로 사용하지 않는다.** 대응되는 행·열을 근거와 함께 먼저 고정하고, 서로 다른 내부 축은 공통 정수 격자에 삽입해 두 표의 셀 footprint를 비교한다.

```text
C = exact matched physical cell footprints
E = matched directed adjacency relations under one fixed cell mapping
B_cell = 2*C / (N_ref + N_cand)
B_adj  = 2*E / (E_ref + E_cand)
B_structure = min(B_cell, B_adj)  # adjacency N/A이면 cell만
```

원본과 후보 셀이 차지하는 공통 격자의 footprint가 정확히 같을 때만 셀 TP로 집계한다. adjacency는 right/below 방향을 구분하며 각 셀쌍 및 방향을 한 번 집계한다. 공통 격자에서 양의 영역을 공유하는 셀 그룹으로 split, merge, repartition을 진단한다. 사건 수와 변경된 셀 수는 다르다.

행·열 수가 같다고 대응을 자동 확정하지 않는다. 이전 이미지에서 확인한 행 역할과 경계 근거 또는 통제 변형의 provenance가 있어야 한다. 근거 없는 경우 aligned B는 null이다. 축 자동 발견 알고리즘을 구현한 것은 아니다.

### 3.3 B Geometry — 조건부 크기·위치
대응된 물리 셀의 원래 이미지 bbox 네 좌표를 각 표 범위로 정규화한다.

```text
B_geometry = 1 - mean(abs(bbox_ref_norm - bbox_cand_norm))
```

공통 정수 격자의 좌표로 geometry를 계산하면 실제 크기 차이를 숨기므로 원래 좌표를 사용한다. 1:1 보존 셀에 한정하고 coverage를 표시한다. 미대응 셀을 포함한 전체 표 geometry 점수로 해석하지 않는다. 독립된 진단이며 B_structure에 합산하지 않는다.

### 3.4 B Detail — 특징적인 비정형 셀 구획 보존
규칙적인 일반 셀이 많으면 전체 Cell/Adjacency F1에서 중요한 복잡 구획의 손실이 희석된다. 원본을 특징짓는 부분 경계(Partial Separator Run)와 T자 접합부(T-junction)를 별도로 표현한다.

| 특징 | 정의 | 예 |
|---|---|---|
| Partial separator run | 내부 축에서 이어지는 최대 연속 경계가 표 전체를 관통하지 않는 경우 | 병합 헤더에서 세로 경계가 끊김 |
| T-junction | 내부 경계 교차점에서 상·우·하·좌 중 정확히 3방향이 연결 | rowspan/colspan이 끝나는 위치 |
| All runs | 모든 최대 연속 내부 경계 | 규칙 및 비정형 경계 진단 |

```text
run = (orientation, axis_id, start_id, end_id)
T = (x_axis_id, y_axis_id, up, right, down, left)
detail.F1 = 2*TP / (2*TP + FP + FN)
detail.recall = TP / (TP + FN)
```

각 특징 집합을 동일한 axis correspondence 아래 비교한다. 전체를 통과하는 일반 경계는 partial에서 제외한다. 원본/후보 모두 특징이 없으면 N/A; 한쪽만 특징이 있으면 F1=0. 원본에 특징이 없으면 원본 보존 recall은 N/A. 누락·추가 좌표와 TP/FP/FN을 함께 저장한다.

**B_detail을 B_structure와 단순 min 또는 평균하지 않는다.** 규칙적 100셀 표에서 한 쌍 병합만으로 detail=0이 될 수 있지만 실제 전체 구조 점수는 .964다. 특징 F1은 엄격한 진단이며 정확한 run의 시작/끝 변화에도 민감하다. 전체 유사도와 함께 원본 특유 구조가 누락됐는지 확인하는 것이 목적이다. 빈 셀·특이 경계의 중요도가 실제 업무 효용에 어떤 비중인지 아직 보정하지 않았다.

### 3.5 반복 행 정책
이전 A/B 후보에는 명시적으로 반복 가능한 동형 행 band를 하나로 접는 보수적 template 비교가 있다. instance 결과는 별도로 남긴다. 고정된 빈 행, 합계·유일 헤더 및 rowspan을 무조건 접지 않는다. aligned B v4.2는 명시된 instance scope의 구조만 평가하고 반복 정규화는 자동 실행하지 않는다. 템플릿 수준 축 대응 및 예외 row 검증이 필요하다.

## 4. 스킬의 세부 작동 프로세스

```mermaid
flowchart TD
 S["원본 전체 페이지"] --> SR["독립 시각 판독"]
 C["생성 전체 페이지"] --> CR["독립 시각 판독"]
 SR --> F["관찰 JSON 및 영역 대응 동결"]
 CR --> F
 M["M1 의미 대응"] --> F
 F --> A["A: 동일 의미 ID 좌표/공간 벡터"]
 F --> B["B: 빈 셀 포함 physical partition"]
 B --> X["행·열 축 대응 근거 확정"]
 X --> Q{"축 대응 확정?"}
 Q -->|아니오| U["unknown/null + 기존 진단 보존"]
 Q -->|예| L["공통 논리 격자"]
 L --> T["Cell/Adjacency F1 + events"]
 L --> D["Partial run / T-junction"]
 L --> G["원래 좌표 Geometry + coverage"]
 A --> O["영역별 m2 결과 및 evidence"]
 T --> O
 D --> O
 G --> O
 U --> O
```

**Step 0. 평가 scope 고정.** 원본과 후보 페이지 전체를 입력으로 받고 대응 가능한 표·KV region의 역할, bbox, 페이지 ID를 기록한다. 연구에서는 일부 대표 영역만 평가했으므로 전체 문서라고 주장하지 않는다. 이미지가 없으면 not_run, 중요 판독 불확실성이 있으면 unknown. HTML/DOM 정답을 시각 판독에 주입하지 않는다.

**Step 1. Independent visual reading.** 원본/후보를 가능한 별도 컨텍스트에서 판독한다. 표의 빈 셀, 국소 경계, 병합 헤더와 rowspan, 비정형 행을 원자 격자와 물리 셀 ID로 기록한다. 원천 픽셀 좌표와 실제 라벨 근거를 저장한다. 흐릿하거나 겹치는 경계를 정상이라고 추정하지 않는다. 동일 대화 판독은 paired로 명시한다.

**Step 2. M1 기반 의미 및 region 대응.** 역할과 의미가 맞는 필드/영역을 먼저 연결한다. 위치로 의미를 재정의하지 않는다. A는 고정한 local frame에서 같은 anchor convention으로 Node/Edge를 계산한다.

**Step 3. B 축 대응.** 각 표의 잠재 경계 x/y를 정렬하고 source/candidate의 축 index를 공통 정수 축 ID로 mapping한다. 예: source x=[0,1,3], candidate x=[0,1,2,3]이면 candidate에 새 내부 축 2가 있는 상황이다. 실제 대응 근거가 있어야 하고, 동일 축 개수만으로 자동 매칭하지 않는다. 축 순서·공통 외곽·누락/추가 축을 기록한다. 불명확하면 null. 정답 DOM coordinate union은 통제 실험에서만 사용한다.

**Step 4. Cell/Adjacency 계산.** 공통 lattice에서 같은 사각 footprint를 하나의 cell map으로 동결한다. 맞지 않는 셀은 실제 구획 경계 근거를 재확인하고 split/merge/repartition을 반환한다. 원본 물리 좌표를 이용해 조건부 geometry를 별도 계산한다.

**Step 5. Fine-grained audit.** partial-run 및 T-junction의 누락·추가 위치를 검토한다. 그림상 선이 끊긴 이유가 병합인지, 단순 렌더링 결함인지 불명확하면 구조 판독을 유보한다. 구조 similarity가 1에 가까워도 특징 손실이 확인되면 로그에 남긴다. 점수에 맞춰 축 또는 셀 관측을 바꾸지 않는다.

**Step 6. 결과 저장.** metric ID, reader/model/version, scope, images and hashes, original observations, axis map and evidence, M1 correspondence coverage, A node/pair/edge, B cell/adjacency, geometry+coverage, partial/T counts and missing/extra, split/merge/repartition, unknown/N/A 상태를 기록한다. A/B를 평균하지 않고 자동 승인 임계값을 두지 않는다. 현재 구현은 region-pair 계산기이며 full-document 집계는 아직 확정하지 않았다.

## 5. 개발 이력 및 검증

### 5.1 기존 물리 셀 연구
[기존 M2/M3 보고서](../m2_3_validation_v2/REPORT.md) 및 [초기 사례집](../m2_gpt_v1/CASEBOOK.md). GriTS 대비 기존 physical-cell 방식의 국소 변화 민감도와 과도한 전체 격자 감점을 검토했다. 새 A/B 구분은 원본 특유의 셀 디테일과 의미 배치를 함께 측정하되 합산하지 않기 위한 개정이다.

### 5.2 실제 이미지 기반 A/B 탐색
[TECHNICAL_REPORT](TECHNICAL_REPORT.md) · [13개 영역](comparison.html) · [판독 및 점수](results/visual_pilot.json).

| 사례 | A | 초기 B | 해석 |
|---|---:|---:|---|
| 건강보험 값만 변경 | 1.000 | 1.000 | 불변성 |
| 빈 셀 분할 | 1.000 | .934 | A와 B 분리 |
| 병합 헤더 분할 | .969 | .837 | 특이 셀 구조 손실 |
| 표 전체 이동 | .985 | 1.000 | A 근사 좌표 오차 있음 |
| 건축물대장 가로→KV | .635 | 0 | 표현 변화 |
| 반복 행 증가 | .932 | 1.000 template | 반복 policy 가정 |

13개 대표 영역 비교 및 6개 구성 fixture, 25개 통제 DOM 격자 재계산. 독립 판독이나 전체 문서 비교는 아니다.

### 5.3 24개 실제 생성본
[GENERATION_REPORT](GENERATION_REPORT.md) · [이미지 사례집](generation_comparison.html). 9개 서식군, 24개 생성본 및 9개 원본 PNG. 서식별 동일 대표 영역을 평가했다. A 24개, 초기 B 21개 수치 결과, N/A 2개 및 unknown 1개. 해외송금 Opus는 A=.879/B=1.000으로 의미 배치와 물리 구획의 차이를 검출했다. 재직증명서 값 열 이동은 라벨만으로는 완전하게 평가할 수 없다.

퇴직연금 Sonnet은 열 너비 변화로 기존 B=.095, 11개 변경 그룹을 산출했다. 시각적으로 동일한 14×3 축을 대응시켜 B=.838, 1개 rowspan 분할로 수정 가능함을 확인했다. 이는 새로운 axis-based 실험의 출발점이다.

### 5.4 v4.2 — axis alignment와 비정형 셀 구획 검증
[기술보고서](irregular_structure/TECHNICAL_REPORT.md) · [이미지 및 격자 도식](irregular_structure/comparison.html) · [결과](irregular_structure/results.json) · [테스트](irregular_structure/tests.json).

25개 과거 실제 렌더 통제 DOM 격자, 24개 실제 생성본의 동결된 대표 영역 관찰, 31개 실제 원천 격자 기반 합성 변형 조건을 계산했다. 새 합성 조건은 표 구획 도식이며 새 문서 이미지 렌더가 아니다.

| 검증 | 결과 |
|---|---|
| 통제 격자 변경 셀 수 일치 | 25/25 |
| 통제 병합/분할 사건 수 일치 | 25/25 |
| 통제 구조 점수 단조 감소 | 9/9 실험군 |
| Detail 점수 비증가 | 9/9 실험군 (동점 포함) |
| 원천 격자 단순화 ladder | 4/4 구조 감소 및 detail 비증가 |
| 분할+geometry warp 분리 | 4/4 동일 구조·detail 점수 |
| 역방향 고정 대응 대칭성 | 76/76 |
| 셀 ID 변경 불변성 | 76/76 |
| 실제 생성본 aligned score | 20/24, N/A 2, unknown/unresolved 2 |

**Geometry 혼입 반례:** 건축물대장 헤더 하나 분할 시 B=.837. 동일 분할에 심한 축 warp까지 적용하면 이전 B=.070이나 aligned B=.837이다. 네 원천 격자에서 동일 결과를 확인했다. 단, 축 대응이 정확하다는 조건이다.

**디테일 희석:** 동일한 헤더 분할 후 양쪽에 정상적인 행을 추가했다.

| 추가 정상 행 | B_structure | Partial run F1 | T-junction F1 |
|---:|---:|---:|---:|
| 0 | .837 | .000 | .667 |
| 20 | .969 | .500 | .800 |
| 100 | .993 | .500 | .800 |

일반 셀이 많아지면 구조 점수에서 원본 특징 손실이 희석된다. 특징 점수는 그 차이를 더 잘 드러내지만, 경계 맥락 변화에 따른 값 변화도 있으므로 완전한 문서 크기 불변성은 아니다.

**단순 합성 반례:** 규칙적 100셀 표에서 한 쌍 병합 시 B_structure=.964, partial/T F1=0. 특징 점수의 최솟값을 전체 점수로 쓰면 과도하게 감점된다. 따라서 B는 구조와 디테일을 나눠 보고하며, 특징 누락 count 및 좌표를 함께 제시한다. 점수 민감도 확대를 위해 M1의 5% cap을 복사하지 않았다.

### 5.5 현재 판정
| 항목 | 상태 |
|---|---|
| A/B 정의 및 계산 코드 | 연구 후보 구현 |
| 세부 셀 구획 검출 | 통제·부분 실제 이미지 근거 확보 |
| B Topology/Geometry 분리 | 축 대응이 알려진 조건에서 검증 |
| Partial run/T-junction 특징 진단 | 구현 및 초기 검증, 단일 점수 미채택 |
| 축 자동 대응 | 미완료 |
| 독립 VLM 판독·전체 M1 edge grounding | 미완료 |
| 중첩/비정형 비사각 셀, 다페이지, 반복 band 통합 | 미검증 |
| 전체 문서 집계 및 KIE 효용 | 미완료 |

## 6. 실행 및 연구 자료

```bash
# Node.js 18+; 초기 A/B 대표 영역 계산
node m2_local_ab.cjs visual_inputs.json recomputed.json
# 후속 B aligned 연구 전체 재현
cd irregular_structure
node replay.cjs
node test.cjs
```

동일 JS 함수 및 테스트를 연결 도구에서 실제 실행했다. 저장한 로컬 CLI를 별도 checkout에서 실행 검증한 것은 아니다. 실행 시 명시된 image read/axis map을 제공해야 하며, 계산기가 이미지 자체를 자동 판독하지 않는다. [aligned 실행 명세](../../../skills/docgen-m2-local/references/irregular_aligned_v4.md).

| 자료 | 용도 |
|---|---|
| [TECHNICAL_REPORT.md](TECHNICAL_REPORT.md), [related_work.md](related_work.md) | 초기 설계와 조사 |
| [comparison.html](comparison.html), [visual_inputs.json](visual_inputs.json), [results/](results/) | 기존 실제 이미지 및 관측/산식 |
| [GENERATION_REPORT.md](GENERATION_REPORT.md), [generation_comparison.html](generation_comparison.html) | 실제 생성본 24개와 실패 사례 |
| [irregular_structure/](irregular_structure/) | v4.2 코드·실험·회귀 테스트·보고서·사례집 |
| [fixtures.json](fixtures.json), [m2_local_ab.cjs](m2_local_ab.cjs) | 초기 연구 재현 |

실제 PNG는 저장소 기존 경로를 참조하며 신규 합성 변형은 격자 SVG 도식으로 구분했다. 내부망 단독 복사용 이미지 팩은 별도 미구성이다. 저장소를 함께 복사하면 상대 경로의 이미지 참조를 유지할 수 있다.

## 7. 앞으로 해야 할 일

| 우선순위 | 과제 | 검증 기준 |
|---|---|---|
| P0 | 독립 VLM 판독 및 axis 대응 | 동일 이미지 fresh read 반복, gold separator/cell/axis, 누락·추가 검출 정확도, 점수 변동 및 unknown 비율 |
| P0 | 전체 영역 coverage | 24개 생성본의 모든 정보 영역/모든 제공 페이지 inventory, 보이지 않는 영역은 보류, 대표 영역 결과를 전체 점수로 혼용 금지 |
| P1 | M2-A 실제 M1 연동 | role-aware map, 값 슬롯 bbox/label→value, edge 공간 관계 및 anchor noise |
| P1 | 난이도별 holdout | 미사용 금융·행정 서식, 중첩 및 borderless, 고정 빈 셀과 정상 반복 변형 구분, 축 correspondence 오류 |
| P1 | 비정형 detail 해석 보정 | 특징 count, source recall, T-junction 및 partial-run 민감도, exact run 포화/경계 맥락 편향, 전문가 구조 유사성 평가 |
| P2 | 집계 및 downstream | 영역/문서 단위 집계·가중치·필요시 판정 기준, M4 distance 검증, 동일 학습 조건에서 실제 KIE 효용 확인 |

**완료 기준:** 독립 판독 및 대응 재현성, 미사용 서식의 정확한 정상/변형 구분, 근거 있는 비정형 구획 손실 검출, geometry 혼입 방지 및 unknown 처리가 검증되어야 한다. 지금은 표현·산식의 조건부 타당성을 확인한 연구 단계이며, 기본 연구 스킬 반영과 별개로 운영 지표 및 학습데이터 승인 기준은 아직 확정하지 않는다.
