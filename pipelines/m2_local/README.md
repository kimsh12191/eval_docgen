# M2 Local 파이프라인 (작업 중)

`skills/docgen-m2-local`의 M2 평가를 고정된 단계로 실행하는 파이프라인입니다. 표·KV 영역 안에서 같은 의미 요소의 위치(A)와 물리 셀 구획(B)이 원본과 얼마나 같은지 봅니다.

> **현재 상태:** 계산기만 있습니다. 판독·대응 단계와 명령줄은 아직 없습니다.

## 계획된 단계

| 단계 | 하는 일 | 주체 | 상태 |
|---|---|---|---|
| 레이아웃 판독 | 페이지 전체에서 표·KV 영역 묶음, bbox, 역할 | 모델 | 예정 |
| 영역 판독 | 영역을 잘라 확대한 이미지에서 라벨 위치와 물리 격자 | 모델 | 예정 |
| 대응 | 영역 짝짓기, 라벨 짝짓기, 행·열 축 대응과 근거 | 모델 | 예정 |
| 재확인 | 축 대응과 분할·병합 후보를 새 호출에서 확인 | 모델 | 예정 |
| 계산 | 영역별 A·B와 문서 점수 | Python | **A·B 계산기 완료**, 문서 점수 예정 |

## 계산기 (`calc.py`)

연구용 JavaScript 엔진을 Python으로 옮겼습니다. 출력 형식과 값이 원본과 같습니다.

| 함수 | 원본 | 지표 ID | 점수 |
|---|---|---|---|
| `semantic(a, b, ...)` | `m2_local_ab.cjs`의 `semantic` | `M2_local_ab_v1` (A) | 영역 기준 정규화 위치의 노드 점수, 모든 쌍의 상대 벡터 점수, 관계 엣지 점수 중 최솟값. 노드 점수 = 1 − 체비쇼프 거리 |
| `compare(a, b, alignment)` | `m2_b_aligned.cjs`의 `compare` | `M2_B_aligned_detail_v1` (B) | 근거 있는 공통 격자 위에서 셀 F1과 인접 F1 중 최솟값. geometry, 분할·병합, 부분 구분선, T자 교차는 따로 보고 |

- 축 대응이 없거나 근거 문장이 비면 B는 `axis_correspondence_unresolved`, 점수 null입니다.
- 한쪽만 격자가 아니면(`non_grid`) `representation_changed`, 점수 0입니다. 판독 불가(`unknown`)나 미완료는 `partial`입니다.
- `m2_local_ab.cjs`에 있는 옛 overlap 방식 B와 GriTS v1, physical v2 같은 비교용 구 엔진은 옮기지 않았습니다.

## 테스트

```bash
python -m pytest -q pipelines/m2_local
```

연구 실행이 저장한 입력과 결과(`experiments/EVALUATION/m2_gpt_v4`)를 그대로 다시 계산해 값이 같은지 봅니다(허용 오차 1e-12).

| 성분 | 사례 | 출처 |
|---|---:|---|
| A | 39 | 실제 영역 13, 구성 fixture 6 중 A 입력이 있는 것, 생성본 24 중 A 입력이 있는 것 |
| B | 81 | 통제 조작 25, 생성본 24, 구조 조작 31, 규칙 격자 1 |
