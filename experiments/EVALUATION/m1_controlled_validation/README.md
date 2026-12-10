# M1 지표 검증 — 통제 데이터 정답 대조

M1 파이프라인은 원본–생성 쌍을 측정만 하고 정답을 쓰지 않는다. 이 폴더의 도구는 다른 질문에 답한다. **측정이 맞는가**, 즉 일부러 넣은 결함을 찾아내고 정상 문서를 통과시키는가를 본다. 조작 내용과 기대 FP/FN을 아는 데이터(`pipelines/m1_semantic/datasets/controlled_v41/`)에서만 쓸 수 있다.

## 순서

1. 파이프라인으로 측정한다. 반복이 필요하면 `--out`만 바꿔 다시 실행한다.

```bash
python -m pipelines.m1_semantic run --backend openai_compatible --pairs pipelines/m1_semantic/datasets/controlled_v41/pairs.jsonl --out work/v41_run1
```

2. 결과 폴더를 정답과 대조한다.

```bash
python experiments/EVALUATION/m1_controlled_validation/score_against_truth.py --truth pipelines/m1_semantic/datasets/controlled_v41/ground_truth/expected.jsonl work/v41_run1 work/v41_run2 --out work/v41_validation.json
```

## 출력 항목

| 항목 | 뜻 |
|---|---|
| `status_agreement`, `status_confusion` | 기대 판정과 실제 판정이 같은 비율, 그리고 기대→실제 조합별 건수. 기대 판정은 정답에 결함이 있으면 fail, 잘림이면 unknown, 그 밖에는 pass |
| `sensitivity` (A, B_schema) | 결함이 있는 쌍 중 결함을 1건 이상 확정한 비율 |
| `false_alarm_rate` | 결함이 없는 쌍(동일 PNG, 재렌더, 페이지 분할, 카드형, 행 수 변화 등) 중 결함을 확정한 비율 |
| `exact_count_rate`, `median_abs_edit_ops_diff` | FP와 FN이 정답과 정확히 같은 비율, 편집 수 차이의 중앙값 |
| `null_rate` | 점수가 null로 나온 비율 |
| `by_op` | 조작 종류별 판정 일치율 |
| `consistency` | 2회 이상 실행했을 때 판정이 같은 쌍의 비율과 편집 수 차이 |

잘림 쌍과 판단 불가 쌍은 정답 건수가 없어서 탐지율과 건수 비교에서는 빠지고, 판정 일치에서만 쓰인다. 합격 기준은 이 도구가 정하지 않는다. 실행 전에 사전 등록 문서에 적는다.

```bash
python -m pytest -q experiments/EVALUATION/m1_controlled_validation
```
