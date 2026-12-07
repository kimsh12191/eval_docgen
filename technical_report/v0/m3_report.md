# M3 테크니컬 리포트 v0 — 의미 영역의 페이지 배치 보존

## 1. M3는 무엇을 평가하는가

문서의 기본정보·거래내역·서명 영역을 페이지의 어디에 놓았는지 평가한다. 표 내부의 셀 배치는 M2에서 다루고, M3는 제목과 업무 역할로 구분되는 영역 전체의 위치와 크기, 영역 사이 상대 배치를 본다.

전유부분 표와 공용부분 표를 맞바꾸면 페이지에서 표가 차지하는 총 면적은 같을 수 있다. M3는 먼저 의미 역할을 대응시켜 전유부분을 전유부분과 비교한다. 가까운 표끼리 연결하면 이 교환을 놓친다.

| 성분 | 비교 대상 | 예시 |
| --- | --- | --- |
| A · 절대 배치 | 같은 역할의 영역 bbox 겹침 | 거래내역 표가 페이지 위에서 아래로 이동 |
| B · 상대 배치 | 영역 중심 사이 방향과 거리 | 거래내역과 서명 영역의 순서가 뒤집힘 |
| 추가 진단 | 최저 IoU, 경계 오차, 순서 반전, coverage | 평균 점수가 높아도 특정 표가 완전히 다른 곳에 있음 |

## 2. 이미지에서 영역을 정하는 방법

에이전트는 같은 기준으로 양쪽 페이지의 영역 단위를 정한다. 예를 들어 제목이 붙은 전유부분 표 전체를 한 영역으로 정하면 내부의 개별 행은 M3 영역으로 다시 세지 않는다. 각 영역에는 `role`, 픽셀 bbox `[왼쪽, 위, 오른쪽, 아래]`, 페이지 크기, 제목이나 라벨 근거를 기록한다.

원본과 후보에서 같은 역할을 연결할 때는 제목, 소속, 업무 내용을 사용한다. 제목이 반복되면 상위 그룹을 함께 확인한다. 경계가 읽히지 않거나 역할이 모호하면 bbox를 추정해 채우지 않고 미확인으로 남긴다. [영역 판독 지침](../../skills/docgen-m3-global/references/global_ab_reader_v4.md)

## 3. 스킬 실행 절차

1. **에이전트가 이미지를 확보한다.** 원본 이미지와 후보 HTML에서 후보의 렌더 이미지를 준비하고 제공 페이지 목록을 기록한다.
2. **판독 모델이 문서별 영역 목록을 만든다.** 가능한 별도 컨텍스트에서 페이지 크기, 역할 후보, 경계, 근거와 불확실성을 기록한다.
3. **에이전트가 역할 대응을 고정한다.** M1의 근거 있는 역할 대응이 있으면 재사용한다. 위치나 점수로 대응표를 바꾸지 않는다. 비교할 페이지와 동일 범위를 확정한다.
4. **계산기에 docs와 cases를 전달한다.** docs에는 문서별 크기·scope·complete_scope와 regions를, cases에는 원본·후보 ID를 넣는다.
5. **페이지·범위별 A와 B를 저장한다.** 누락·추가·미확인 역할이 있으면 주 점수는 유보하고 대응한 영역만의 조건부 점수를 남긴다.

```text
node skills/docgen-m3-global/scripts/m3_global_ab.cjs input.json output.json
```

현재 계산은 같은 범위의 단일 페이지 쌍에 적용된다. 여러 페이지가 주어지면 페이지 목록과 확인된 페이지 대응을 기록하고, 측정한 범위를 명시한다. [계산 명세](../../skills/docgen-m3-global/references/global_ab_v4.md)

## 4. 점수 계산

A는 각 bbox를 페이지 너비·높이로 정규화한 후 같은 역할끼리 IoU를 계산해 평균한다. IoU는 교집합 면적을 합집합 면적으로 나눈 값이다. 완전히 같은 영역이면 1이고 전혀 겹치지 않으면 0이다. 영역 크기에 따른 가중은 적용하지 않는다.

B는 정규화된 영역 중심 c를 사용한다. 각 영역 쌍의 `d=c_j-c_i`를 계산하고, 원본과 후보 d의 x/y 차이 중 큰 값을 1에서 빼 유사도로 사용한다. 모든 쌍의 평균이 B다. 모든 영역이 같은 거리만큼 함께 이동하면 B는 유지될 수 있다. 영역이 하나면 B는 비적용이다.

A와 B를 따로 기록하고 최저 영역 IoU, 순서 반전 수, 경계 오차를 함께 남긴다. 미확인 영역을 제거해 전체 점수가 완결된 것처럼 보고하지 않는다.

## 5. 이미지로 보는 실험 결과

기존 이미지와 동결된 역할·bbox의 결과를 사용한다. 2026-12-07에 대표 이미지를 재대조하고 활성 계산기로 자연 생성 24쌍과 통제 60쌍을 재실행했다. [기존 관찰과 실험 설계](../../experiments/EVALUATION/m3_gpt_v4/expanded_v4/README.md)

### 사례 1. 건강보험 — 표 안을 합쳐도 전역 배치는 유지된다

| 원본 | 내부 셀 병합 |
| :---: | :---: |
| [![원본](../../experiments/EVALUATION/m3_gpt_v4/validation_pack/images/health_ref.png)](../../experiments/EVALUATION/m3_gpt_v4/validation_pack/images/health_ref.png) | [![내부 셀 병합](../../experiments/EVALUATION/m3_gpt_v4/validation_pack/images/health_merge.png)](../../experiments/EVALUATION/m3_gpt_v4/validation_pack/images/health_merge.png) |

**볼 곳.** 자격내역 표 내부의 날짜 셀을 비교한다. 표 전체가 차지하는 위치는 같다.

**결과.** 기록된 세 업무 영역 범위에서 **A 1.000, B 1.000**이었다. 내부 구획 차이는 M2가 측정한다.

### 사례 2. 건강보험 — 같은 표를 아래로 내리면 점수가 내려간다

| 원본 | 표를 아래로 이동 |
| :---: | :---: |
| [![원본](../../experiments/EVALUATION/m3_gpt_v4/validation_pack/images/health_ref.png)](../../experiments/EVALUATION/m3_gpt_v4/validation_pack/images/health_ref.png) | [![표를 아래로 이동](../../experiments/EVALUATION/m3_gpt_v4/validation_pack/images/health_move.png)](../../experiments/EVALUATION/m3_gpt_v4/validation_pack/images/health_move.png) |

**볼 곳.** 자격내역 표가 서명·발급 영역보다 아래로 이동했다. 내부의 헤더와 행은 남아 있다.

**결과.** **A 0.667, B 0.627**, 순서 반전 **1건**이었다. 절대 위치와 다른 영역에 대한 상대 위치가 모두 바뀌었다. [해당 파일럿 결과](../../experiments/EVALUATION/m3_gpt_v4/TECHNICAL_REPORT.md)

### 사례 3. 건축물대장 — 같은 크기의 두 표를 맞바꿔도 잡는다

| 원본 | 전유·공용 표 교환 |
| :---: | :---: |
| [![원본](../../experiments/EVALUATION/m3_gpt_v4/validation_pack/images/building_ref.png)](../../experiments/EVALUATION/m3_gpt_v4/validation_pack/images/building_ref.png) | [![전유·공용 표 교환](../../experiments/EVALUATION/m3_gpt_v4/validation_pack/images/building_swap.png)](../../experiments/EVALUATION/m3_gpt_v4/validation_pack/images/building_swap.png) |

**볼 곳.** 왼쪽의 전유부분과 공용부분 표 제목을 따라간다.

**잘된 부분.** 선택 영역 합집합 IoU는 **1.000**이었지만, 역할별 M3는 **A 0.642, B 0.865**, 순서 반전 **2건**이었다. 전유부분을 전유부분에 연결했기 때문에 바뀐 위치를 확인했다.

### 사례 4. 건강보험 — 중심을 고정하고 크기만 줄이면 B가 놓친다

| 크기 통제 원본 | 중심 고정 축소 |
| :---: | :---: |
| [![크기 통제 원본](../../experiments/EVALUATION/m3_gpt_v4/expanded_v4/images/controlled/health/ref.png)](../../experiments/EVALUATION/m3_gpt_v4/expanded_v4/images/controlled/health/ref.png) | [![중심 고정 축소](../../experiments/EVALUATION/m3_gpt_v4/expanded_v4/images/controlled/health/resize_3.png)](../../experiments/EVALUATION/m3_gpt_v4/expanded_v4/images/controlled/health/resize_3.png) |

**볼 곳.** 같은 중심을 기준으로 줄어든 표 영역을 본다.

**잘 안되는 부분.** 이 축소 조건의 A는 약 **0.750**으로 내려갔지만 B는 약 **1.000**이었다. B가 사용하는 중심 간 벡터는 크기 축소를 직접 측정하지 않는다. 따라서 B와 함께 A와 경계 정렬 진단을 읽어야 한다. [픽셀 통제와 결과](../../experiments/EVALUATION/m3_gpt_v4/expanded_v4/controlled/health.json)

### 사례 5. 실제 퇴직연금 생성본 — 잘린 영역이 있으면 주 점수가 없다

| 원본 | Haiku 생성 후보 |
| :---: | :---: |
| [![원본](../../datasets/paired/v9/hana_pension/example_x1.png)](../../datasets/paired/v9/hana_pension/example_x1.png) | [![Haiku 생성 후보](../../datasets/paired/v9/hana_pension/gen_haiku_x1.png)](../../datasets/paired/v9/hana_pension/gen_haiku_x1.png) |

**볼 곳.** 후보에서 기본정보가 커지고 금융소비자 구분 영역이 하단에서 읽히지 않는다.

**결과.** 기대한 7개 영역 중 **5개만 대응**돼 A와 B 주 점수는 `null`이었다. 남은 영역의 조건부 점수는 별도로 남긴다. 실제 생성 24쌍 중 완결된 선택 범위는 **16쌍**, partial은 **8쌍**이었다. 수치가 있는 16쌍의 A는 **0.335~0.932**, B는 **0.830~0.998**이었다. [자연 생성 결과](../../experiments/EVALUATION/m3_gpt_v4/expanded_v4/natural_results.json)

## 6. 재현과 후속 확인

```text
node skills/docgen-m3-global/scripts/replay_expanded_v4.cjs
node experiments/EVALUATION/m3_gpt_v4/test.cjs
```

이번 재실행에서 활성 엔진 **84/84 결과 일치**, 계산기 테스트 **24/24 통과**를 확인했다. 실제 생성에서는 높은 B와 낮은 A가 함께 나올 수 있으므로 같은 영역이 어디서 벗어났는지 원본 이미지와 개별 결과를 따라 확인해야 한다. 다음 검증은 영역 경계와 역할을 독립적으로 반복 판독하고 partial의 원인을 페이지 누락·잘림·역할 모호성으로 구체화하는 것이다. [활성 스킬](../../skills/docgen-m3-global/SKILL.md)

