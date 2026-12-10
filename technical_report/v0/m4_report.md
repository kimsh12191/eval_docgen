# M4 테크니컬 리포트 v0 — 동일 입력 생성 문서의 구조 다양성

## 1. M4는 무엇을 평가하는가

같은 원본으로 문서를 여러 장 생성했을 때, 서로 얼마나 다른 구조를 갖는지 평가한다. 예를 들어 같은 사람·재직 정보·발급 정보를 담은 재직증명서를 표형과 카드형으로 만들면 업무 내용은 유지하면서 배치와 묶음이 달라질 수 있다.

M4의 평가 단위는 **같은 논리 입력을 보존한 후보 집합**이다. 논리 입력에는 업무 값과 기록 수, 기록 사이 연결이 포함된다. M1에서 허용하는 값·행 수 변화도 M4의 동일 입력 비교에서는 별도 확인이 필요하다. 먼저 내용과 렌더의 적격성을 확인하고, 적격 후보끼리 구조 거리를 계산한다.

M2와 M3는 유사도가 높을수록 1에 가깝고, M4의 거리는 **같으면 0, 달라질수록 증가**한다. M4는 현재 v4.2 통합 계산기를 사용한다.

## 2. 무엇이 달라졌는지 나누어 측정한다

| 축 | 비교 내용 | 계산 |
| --- | --- | --- |
| LA / LB / LG | 영역 내부 라벨 배치 / 셀 구획 / 셀 기하 | 대응 M2 유사도의 양방향 평균을 1에서 뺌 |
| GA_page / GB_page | 페이지 위의 절대·상대 배치 | 대응 M3 유사도를 1에서 뺌 |
| GA_content / GB_content | 선택 영역 전체의 외곽으로 다시 정규화한 배치 | 정규화 후 M3 산식 적용 |
| Grouping | 같은 외곽 프레임에 함께 묶이는 역할 쌍 | Jaccard 거리와 Rand 불일치 비율 |
| Representation | 역할별 표현 종류 | 표·카드 등 다른 종류의 역할 비율 |
| Orientation | 같은 필드의 라벨에서 값으로 향하는 방향 | 오른쪽·아래 등 방향이 다른 비율 |

예를 들어 인적·재직·발급 역할이 한 표에 붙어 있다가 독립 카드가 되면 grouping이 바뀐다. 역할별 표현 범주도 바뀔 수 있고, 라벨 오른쪽에 있던 값이 아래로 가면 orientation도 변한다. 색상만 바뀌었다면 같은 표현 범주를 유지한다.

## 3. 스킬은 집합을 어떻게 준비하는가

1. **에이전트가 후보 집합을 고정한다.** 원본 ID, 값과 기록 수를 포함한 입력 ID, 생성 시도 수, 비교 범위를 기록한다. 각 후보 HTML의 렌더를 확보한다.
2. **적격성을 확인한다.** M1 의미 관계, 고정 값·기록, 렌더와 필요한 주석을 검토한다. 근거가 있는 후보는 `pilot_eligible`, 위반은 `rejected`, 미검증은 `unverified`로 기록한다. 의도적으로 만든 결함 통제는 자연 생성 시도 수에 넣지 않는다.
3. **판독을 고정한다.** M2 라벨·셀과 M3 역할 bbox를 재사용하고 물리 그룹, 표현 범주, 라벨→값 방향을 추가한다. 모델은 가능한 한 후보별로 별도 판독한다.
4. **비교 축을 먼저 선언한다.** `profile.axes`에 범위에 필요한 축과 선택 이유를 적는다. 표→카드 전환으로 LB가 비적용인 경우와, 읽지 않아 미측정인 경우를 구분한다.
5. **계산기를 실행한다.** 같은 입력의 적격 후보 n장에 대해 n(n−1)/2쌍을 계산한다. 축별 평균 거리, 최근접 거리, 중복률과 coverage를 저장한다.

```text
node skills/docgen-m4-diversity/scripts/m4_integrated_v4_2.cjs input.json output.json
```

입력 docs에는 후보의 M2/M3 관찰, partition과 representation 등을 넣고, maps에는 쌍별 축 대응을, sets에는 같은 입력의 구성원과 profile을 기록한다. [실행 계약](../../skills/docgen-m4-diversity/references/integration_v4_2.md) · [표현·그룹 판독](../../skills/docgen-m4-diversity/references/representation_v4_1.md)

## 4. 집합 통계와 중복을 읽는 방법

적격 후보가 3장이면 3쌍, 10장이면 45쌍이다. 평균 거리는 전체 쌍에서 얼마나 다른지, 평균 최근접 거리는 각 후보가 가장 닮은 다른 후보와 얼마나 다른지 보여준다. 평균이 높아도 복제된 후보가 여러 장 있으면 최근접 거리는 0일 수 있다.

선언한 모든 축이 측정됐고 거리가 0이면 선택 범위의 구조 중복이다. 한 축이라도 차이가 측정되면 distinct다. 차이가 확인되지 않았는데 필수 축이 빠지면 unknown이다. 수치 동일성에는 1e-10 허용 오차를 사용한다. 근접 중복은 별도 보정된 임계값을 명시한 경우에만 연구 진단으로 계산한다.

Grouping의 Jaccard 거리는 함께 묶인 역할 쌍 중 달라진 비율을 보고, Rand 불일치는 가능한 모든 역할 쌍 중 달라진 비율을 본다. 분모가 달라 두 값은 함께 읽는다.

## 5. 이미지로 보는 실험 결과

기존 이미지·관찰·적격 판정에 대한 결과를 사용한다. 2026-12-07에 재직증명서와 국소 통제 이미지를 다시 대조하고 통합 계산기의 회귀 체크를 재실행했다. [통합 결과](../../experiments/EVALUATION/m4_gpt_v4/integration_v4_2/results.json)

### 사례 1. 재직증명서 — 같은 내용을 표와 카드로 만들었다

| F · 표형 | R · 카드형 |
| :---: | :---: |
| [![F · 표형](../../legacy/datasets/validation_20261202/candidates/employment_certificate/F.png)](../../legacy/datasets/validation_20261202/candidates/employment_certificate/F.png) | [![R · 카드형](../../legacy/datasets/validation_20261202/candidates/employment_certificate/R.png)](../../legacy/datasets/validation_20261202/candidates/employment_certificate/R.png) |

**볼 곳.** R에서는 발급 정보가 상단으로 이동했고 인적·재직 정보가 카드형으로 분리됐다. 라벨 오른쪽의 값은 아래쪽 배치로 바뀐다.

**잘된 부분.** 두 후보는 기존 잠정 적격 판정을 받았다. F→R 거리는 **LA 0.132, GA_page 0.991, GA_content 0.918, grouping Jaccard 1.000, Rand 0.300, representation 0.600, orientation 1.000**이었다. 표→카드 때문에 LB를 정의하기 어려워도 측정된 표현·그룹·배치 차이가 남는다.

자연 생성 집합 `emp_natural`은 시도 3장 중 적격 2장, 거절 1장이어서 적격 비교는 F↔R 한 쌍이다. 이 집합의 다양성 분포를 일반화하기에는 비교 쌍이 적다.

### 사례 2. 재직증명서 — 성명과 대표이사 값이 바뀌어도 구조 거리는 0이다

| F · 정상 후보 | P_swap · 값 역할 교환 |
| :---: | :---: |
| [![F · 정상 후보](../../legacy/datasets/validation_20261202/candidates/employment_certificate/F.png)](../../legacy/datasets/validation_20261202/candidates/employment_certificate/F.png) | [![P_swap · 값 역할 교환](../../legacy/datasets/validation_20261202/candidates/employment_certificate/P_swap.png)](../../legacy/datasets/validation_20261202/candidates/employment_certificate/P_swap.png) |

**볼 곳.** 인적사항 성명과 하단 대표이사의 이름이 서로 바뀌었지만 표와 영역의 모양은 그대로다.

**거리만 보면 놓치는 부분.** 저장된 구조 거리 축은 모두 **0**이었다. 이 후보는 값·역할 검토에서 rejected로 처리해 적격 집합에서 제외했다. 구조 거리 0만으로 후보의 의미 적격성을 판단하면 이 결함을 통과시키게 된다. P_swap은 의도 통제이므로 자연 생성 시도 분모에서 제외한다.

### 사례 3. 건강보험 — 전역 배치가 같아도 셀은 달라졌다

| 원본 | 셀 병합 |
| :---: | :---: |
| [![원본](../../experiments/EVALUATION/m3_gpt_v4/validation_pack/images/health_ref.png)](../../experiments/EVALUATION/m3_gpt_v4/validation_pack/images/health_ref.png) | [![셀 병합](../../experiments/EVALUATION/m3_gpt_v4/validation_pack/images/health_merge.png)](../../experiments/EVALUATION/m3_gpt_v4/validation_pack/images/health_merge.png) |

**볼 곳.** 표 안의 날짜 칸을 본다. 영역의 위치와 표현 범주는 그대로다.

**잘 안됐던 부분.** GA_content와 GB_content는 모두 **0**, grouping과 representation도 **0**이었다. 이 축만 사용한 탐색적 근접 중복 판정은 duplicate로 분류했다. **LB 거리 0.083**에는 병합이 드러났다. 이 후보의 의미 적격성은 보류 상태여서 적격 집합 통계에는 포함하지 않고 축 반응 진단으로 읽는다. [근접 중복 반례 감사](../../experiments/EVALUATION/m4_gpt_v4/integration_v4_2/README.md)

### 사례 4. 거래내역 — 구조 차이는 보이지만 적격 집합을 만들지 못했다

| F · 유사 재현 | R · 재설계 |
| :---: | :---: |
| [![F · 유사 재현](../../legacy/datasets/validation_20261202/candidates/bank_statement/F.png)](../../legacy/datasets/validation_20261202/candidates/bank_statement/F.png) | [![R · 재설계](../../legacy/datasets/validation_20261202/candidates/bank_statement/R.png)](../../legacy/datasets/validation_20261202/candidates/bank_statement/R.png) |

**볼 곳.** 계좌정보 카드와 거래 표의 입금·출금 표현, 합계 영역의 위치를 본다.

**결과.** 진단 거리는 **GA_content 0.674, grouping Jaccard 1.000, representation 0.600**이었다. 그러나 두 후보의 고정 값과 기록을 전수 검증하지 않아 모두 unverified였다. 적격 후보가 0장이므로 집합 통계는 `insufficient_eligible`이다.

### 사례 5. 같은 이미지를 여러 번 넣으면 평균과 최근접이 다르게 움직인다

이 실험은 기존 후보를 복제해 만든 집합 통제다.

| 구성 | GA_content 평균 | 평균 최근접 | 구조 중복 구성원율 |
| --- | --- | --- | --- |
| 같은 후보 10장 | 0.000 | 0.000 | 1.000 |
| 같은 후보 9장 + 다른 후보 1장 | 0.072 | 0.036 | 0.900 |
| 두 종류를 각각 5장씩 | 0.199 | 0.000 | 1.000 |

두 종류가 각각 반복되면 전체 평균 거리는 생겨도 각 후보의 최근접 거리는 0이다. 중복 구성원율은 선언한 범위에서 같은 구조의 다른 구성원이 있는 비율이다.

## 6. 재현과 다음 검증

```text
node experiments/EVALUATION/m4_gpt_v4/integration_v4_2/test.cjs
node skills/docgen-m4-diversity/scripts/m4_integrated_v4_2.cjs experiments/EVALUATION/m4_gpt_v4/integration_v4_2/observations.json m4_recomputed.json
```

이번 재실행에서 통합 회귀 체크 **43/43 통과**를 확인했다. 현재 실제 자연 생성 중 적격 후보가 두 장 이상인 집합은 재직증명서 한 집합이다. 다음에는 같은 입력에서 충분한 적격 후보를 확보하고, 셀 수준과 전역 배치 축을 함께 선언해 독립 반복 판독의 변동을 측정한다. [활성 스킬](../../skills/docgen-m4-diversity/SKILL.md)

