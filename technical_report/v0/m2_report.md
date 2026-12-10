# M2 테크니컬 리포트 v0 — 영역 내부 배치와 셀 구획 보존

## 1. M2는 무엇을 평가하는가

원본 표에 필요한 필드가 모두 남아 있어도, 후보가 병합 헤더를 여러 칸으로 나누거나 입력용 빈 칸을 합치면 원본의 서식 구조는 달라진다. M2는 같은 의미의 영역 안에서 **라벨의 위치**와 **빈 칸을 포함한 물리 셀 구획**을 각각 비교한다. 현재 스킬은 v4 A와 v4.2 aligned B를 사용한다.

예를 들어 건강보험 자격내역 표의 사업장·취득일·상실일 라벨이 제자리에 있고 빈 입력칸 하나에 선만 추가됐다면, 의미 라벨의 배치는 유지되지만 표의 물리 구획은 달라진다.

| 성분 | 실제로 읽는 것 | 점수의 의미 |
| --- | --- | --- |
| A · 의미 배치 | 동일 의미 라벨의 중심 위치와 라벨 사이 상대 벡터 | 원본 영역 안의 배치와 비슷할수록 1 |
| B structure · 셀 구획 | 셀이 차지하는 행·열 범위와 오른쪽·아래 이웃 | 구획과 인접 관계가 같을수록 1 |
| B geometry · 셀 기하 | 일대일 대응된 셀의 크기와 위치 | 대응 셀의 원래 기하가 같을수록 1 |
| B detail · 특징 경계 | 중간에서 끊기는 구획선과 T자 접합부 | 해당 경계 특징이 보존될수록 1 |

## 2. 필드 위치와 물리 셀을 기록하는 방법

A에서는 같은 역할의 영역을 먼저 대응시킨다. 예를 들어 원본의 자격내역 표를 후보의 자격내역 표에 연결하고, 두 표에서 동일 의미의 라벨을 찾는다. 라벨 중심은 각 표의 왼쪽 위를 0, 오른쪽 아래를 1로 환산한다. 표 전체가 페이지 아래로 이동해도 내부 배치가 같으면 정규화 좌표는 같다.

B에서는 빈 셀까지 모두 센다. 두 열을 하나로 병합한 셀은 두 최소 격자 칸에 같은 셀 ID를 반복한다. 원본 `[a,b,c]`와 후보 `[a,a,c]`를 비교하면 원본의 두 셀 a·b가 후보의 한 셀로 병합된 것이다. ID는 문서 내부 식별자이므로 반대 문서와 글자가 같을 필요는 없다.

에이전트는 제목과 헤더, 보이는 행 역할과 경계선을 근거로 두 표의 행·열 축을 공통 정수 격자에 대응시킨다. 열 너비가 달라도 같은 업무 열이면 대응할 수 있다. 추가 구획선은 새 축으로 남긴다. 축 대응을 확정할 수 없으면 B를 유보한다. [A 명세](../../skills/docgen-m2-local/references/local_ab_v4.md) · [B 명세](../../skills/docgen-m2-local/references/irregular_aligned_v4.md)

## 3. 원본 이미지와 생성 HTML에서 시작하는 실행 절차

1. **에이전트가 후보를 렌더링한다.** 원본과 후보의 페이지 이미지를 확보하고, 표와 키·값 영역을 목록으로 만든다. 각 영역의 페이지, 경계, 의미 역할과 누락·미확인 상태를 남긴다.
2. **이미지 판독 모델이 한 문서씩 읽는다.** 원본과 후보를 가능하면 별도 컨텍스트에서 읽는다. A용 라벨 중심, B용 x/y 경계와 셀 격자, 판단 근거를 각각 저장한다.
3. **에이전트가 영역과 축 대응을 고정한다.** 같은 역할 영역을 연결하고 행·열의 의미 근거로 B의 공통 축을 정한다. 필요한 경우 M1의 의미 대응을 재사용한다.
4. **계산기를 실행한다.** A 입력에는 영역 프레임, 동일 의미 ID의 중심 좌표와 적용 옵션을 넣는다. B 입력에는 두 격자와 축 대응 근거를 넣는다. 실행 명령은 아래와 같다.
5. **영역별 결과를 기록한다.** A와 B structure, geometry, detail, 대응 수와 미확인 항목을 함께 보고한다. 대표 영역 하나의 결과는 그 영역의 결과로 명시한다.

```text
node skills/docgen-m2-local/scripts/m2_local_ab.cjs a_input.json a_raw.json
node skills/docgen-m2-local/scripts/m2_b_aligned.cjs b_input.json b_raw.json
```

## 4. 계산 방법

A의 node 점수는 같은 의미 라벨의 정규화 x/y 차이 중 큰 값을 1에서 뺀 것이다. 모든 라벨 쌍의 상대 벡터도 같은 방식으로 비교한다. 근거가 확보된 의미 관계의 양 끝 좌표가 있으면 해당 벡터도 비교한다. A는 적용 가능한 node·pair·의미 관계 평균 중 작은 값이다.

B에서는 공통 격자에서 셀이 차지하는 범위가 정확히 같은 셀만 대응시킨다. 셀 F1은 `2×대응 셀 수/(원본 셀 수+후보 셀 수)`, 인접 F1은 `2×대응 인접 수/(원본 인접 수+후보 인접 수)`다. B structure는 두 값 중 적용 가능한 작은 값이다. geometry는 대응 셀들의 정규화 bbox 좌표 오차를 평균해 1에서 뺀다. geometry에는 대응 범위를 병기한다.

예를 들어 두 개의 원본 셀을 후보의 한 개로 합쳤다면, 두 원본 셀 모두 기존 범위를 잃는다. 구조 결과에는 셀 대응 감소와 merge 사건이 남는다. detail은 경계가 끊긴 구간과 T자 접합부를 따로 집계한다. 정상 셀이 많아 전체 F1이 높아지더라도 특징 경계의 손실을 확인할 수 있다.

## 5. 이미지로 보는 실험 결과

아래는 기존 이미지와 고정 관찰의 결과다. 2026-12-07에 대표 이미지를 다시 대조하고 기존 계산 테스트를 실행했다. 수치는 선택한 영역에 대한 값이다. [저장된 판독과 계산](../../experiments/EVALUATION/m2_gpt_v4/irregular_structure/results.json)

### 사례 1. 건강보험 표 — 글자는 그대로인데 빈 칸이 나뉘었다

**볼 곳.** 오른쪽 표에서 텍스트가 없는 입력칸에 추가된 가로선을 본다. 헤더와 업무 라벨은 그대로다.

| 원본 표 | 빈 셀 분할 |
| :---: | :---: |
| [![원본 표](../../experiments/EVALUATION/m2_3_validation_v2/real_html_v3/m2_sensitivity/data/health_insurance_qualification/source.table.png)](../../experiments/EVALUATION/m2_3_validation_v2/real_html_v3/m2_sensitivity/data/health_insurance_qualification/source.table.png) | [![빈 셀 분할](../../experiments/EVALUATION/m2_3_validation_v2/real_html_v3/m2_sensitivity/data/health_insurance_qualification/split_further_horizontal__k1.table.png)](../../experiments/EVALUATION/m2_3_validation_v2/real_html_v3/m2_sensitivity/data/health_insurance_qualification/split_further_horizontal__k1.table.png) |

**결과.** 기존 해당 통제 관찰에서 A는 **1.000**, B 구조는 약 **0.934**였다. A가 읽는 라벨은 움직이지 않았고, B가 읽는 물리 셀은 늘었다. 현재 aligned B의 정확한 수치는 아래 재현 명령으로 저장 격자에서 확인할 수 있다. [기존 통제 기록](../../experiments/EVALUATION/m2_gpt_v4/results/visual_pilot.json)

### 사례 2. 퇴직연금 신청서 — 열 너비 변화가 셀 오대응을 일으켰다

**볼 곳.** 계속성 운용지시 표에서 기업·개인 부담금 구분과 병합된 왼쪽 셀을 본다. 후보는 열 너비와 행 구획이 원본과 다르다.

| 원본 | Sonnet 생성 후보 |
| :---: | :---: |
| [![원본](../../datasets/paired/v9/hana_pension/example_x1.png)](../../datasets/paired/v9/hana_pension/example_x1.png) | [![Sonnet 생성 후보](../../datasets/paired/v9/hana_pension/gen_sonnet_x1.png)](../../datasets/paired/v9/hana_pension/gen_sonnet_x1.png) |

**잘 안됐던 부분.** 초기 위치 겹침 기반 계산은 B를 **0.0952**로 계산했다. 열 너비가 달라져 정상 셀까지 잘못 연결됐기 때문이다.

**대응을 고친 결과.** 같은 14×3 행·열 구조의 근거로 축을 고정한 aligned B는 **0.8381**이었다. 결과에는 병합 셀 하나의 분할 사건이 남았다. A는 **0.9453**이었다. 이 비교에서 점수가 달라진 원인은 셀 대응 방식이며, 두 점수는 각각 초기 방식과 현재 방식으로 표시한다.

### 사례 3. 재직증명서 — 값 칸 이동은 라벨 중심만으로 잡기 어렵다

**볼 곳.** 원본과 생성 후보의 라벨 옆 값 영역을 함께 본다. 같은 라벨이 비슷한 위치에 남아도 값이 차지하는 영역의 변화까지 A에 모두 반영되지는 않는다.

| 원본 | 충실 재현 후보 |
| :---: | :---: |
| [![원본](../../legacy/datasets/validation_20261202/sources/employment_certificate/source.png)](../../legacy/datasets/validation_20261202/sources/employment_certificate/source.png) | [![충실 재현 후보](../../legacy/datasets/validation_20261202/candidates/employment_certificate/F.png)](../../legacy/datasets/validation_20261202/candidates/employment_certificate/F.png) |

**현재 측정의 빈틈.** 활성 A는 라벨 중심을 사용한다. 따라서 값 칸의 위치나 폭 변화가 라벨을 움직이지 않으면 A는 그 차이를 직접 측정하지 못한다. 값 슬롯을 평가하려면 라벨과 별도로 값 영역의 관찰을 추가해야 한다. [실제 생성본의 값 위치 진단](../../experiments/EVALUATION/m2_gpt_v4/GENERATION_REPORT.md)

### 사례 4. 건축물대장 — 표가 카드형 목록으로 바뀌었다

| 가로형 원본 | 카드형 후보 |
| :---: | :---: |
| [![가로형 원본](../../experiments/EVALUATION/m1_gpt_v4/validation_pack/inputs/images/D0021/p01.png)](../../experiments/EVALUATION/m1_gpt_v4/validation_pack/inputs/images/D0021/p01.png) | [![카드형 후보](../../experiments/EVALUATION/m1_gpt_v4/validation_pack/inputs/images/D0022/p01.png)](../../experiments/EVALUATION/m1_gpt_v4/validation_pack/inputs/images/D0022/p01.png) |

**결과를 읽는 방법.** 표와 키·값 목록은 같은 물리 격자로 비교할 수 없는 영역이 생긴다. 해당 영역의 B는 `representation_changed`로 두고 점수를 유보한다. A는 같은 의미 라벨을 대응할 수 있는 범위에서 비교한다. [표현 변경 관찰](../../experiments/EVALUATION/m2_gpt_v4/README.md)

## 6. 검증 결과와 다음 수정 지점

이번 실행에서 비정형 구조 테스트의 대칭성 **76/76**, 셀 ID 변경 불변성 **76/76**, 단계별 변형 **9개 군의 구조 점수 엄격 감소**를 확인했다. 이는 고정 격자와 축 대응을 대상으로 한 계산 검증이다. 이미지 판독의 반복성은 별도 독립 판독으로 측정해야 한다.

```text
node experiments/EVALUATION/m2_gpt_v4/irregular_structure/test.cjs
```

다음 수정의 첫 대상은 값 슬롯 관찰, 판독 근거가 있는 축 대응, 대표 영역을 넘어선 표 목록 완결성이다. 결과를 검토할 때는 structure가 낮아진 셀과 split·merge 사건을 먼저 보고, geometry와 detail을 함께 읽는다. [활성 스킬](../../skills/docgen-m2-local/SKILL.md)

