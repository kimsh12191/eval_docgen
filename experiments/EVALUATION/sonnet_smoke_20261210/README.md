# Sonnet 시험 실행 (2026-12-10) — 중단된 기록

M1·M2 파이프라인을 통제 데이터셋 smoke 15쌍으로 Sonnet을 모델로 돌린 실행이다. **사용 한도(5시간 제한)에 걸려 중단됐고, 최종 점수가 나온 쌍이 하나도 없다.** 이 폴더는 중단 시점까지의 중간 산출물과 이어서 실행하는 방법을 기록한다. 점수나 지표의 타당성에 대한 결론으로 읽으면 안 된다.

## 실행 조건

| 항목 | 내용 |
|---|---|
| 데이터 | [datasets/m1_controlled_v41](../../../datasets/m1_controlled_v41/README.md)의 `subsets/smoke.txt` 15쌍 (조작 종류마다 1쌍) |
| 모델 | Sonnet. `subagent_relay` 방식: 파이프라인이 단계마다 `request.md`를 쓰고 멈추면, 에이전트가 요청을 읽고 `response.txt`를 씀. 온도·시드·토큰 수는 통제되지 않음 (`call_meta.json`에 `uncontrolled`로 기록) |
| 코드 | 커밋 `cd5f71d` (M2 파이프라인 조립 직후). 이후 코드 변경 없음 |
| 지시문 버전 | M1 `p1-2026-12-08`, M2 `m2p-c39059076d` |
| 폴더 | `m1_semantic/`, `m2_local/` (쌍마다 `P####/` 폴더, 단계별 `request.md`·`response.txt`), `relay_tools/` |

## 진행 상태

| 지표 | 단계 | 응답 / 요청 |
|---|---|---|
| M1 | R1 원본 판독 | 15 / 15 |
| M1 | R2 후보 판독 | 15 / 15 |
| M1 | L 대응·감사 | 0 / 15 |
| M1 | V 재확인, 집계 | 시작 전 |
| M2 | 레이아웃 판독 (원본·생성) | 30 / 30 |
| M2 | 영역 판독 (원본) | 54 / 74 |
| M2 | 영역 판독 (생성) | 62 / 76 |
| M2 | 영역 짝짓기 | 0 / 9 (영역 판독이 끝난 쌍의 요청만 생성됨) |
| M2 | 영역 안 대응, 재확인, 점수 | 시작 전 |

`m1.json`, `m2.json`은 하나도 없다. 두 폴더의 `report.html`은 열리지만 모든 쌍이 `pending`으로 보인다.

## 중간 관찰

완료된 답을 파이프라인 자체의 형식 검사(`pipelines/m2_local/checks.py`, `parse_json`)로 다시 확인한 결과다. 모델 호출 없이 한 검사이고, **판독이 맞는지는 확인하지 않았다.** 형식이 맞는지만 본 것이다.

- **M1:** R1·R2 응답 30개가 모두 JSON으로 읽힌다. 필드 수는 원본 10~112개(중앙값 35), 후보 8~121개(중앙값 53).
- **M2 레이아웃:** 30개 모두 형식이 맞다. 영역은 모두 150개(표 139, 키-값 11).
- **M2 영역 판독:** 완료된 116개가 모두 형식이 맞다. 격자 103개, 잘림(`truncated`) 표시 10개, `non_grid` 3개.
- **형식 오류 1건:** `m2_local/P0006/R_src_R2`의 첫 답이 JSON 문법 오류(1143번째 글자 부근)로 거부됐다(`response.rejected1.txt`). 재시도 요청은 만들어졌지만 한도 때문에 답이 오지 않았다.
- **잘림 10건은 따져볼 만하다.** 영역 판독 116건 중 10건이 영역이 crop 가장자리에서 잘렸다고 답했다. 레이아웃 단계의 bbox가 작거나 `m2_local.crop_margin`(기본 0.03)이 좁다는 뜻일 수 있다. 이런 영역은 점수에서 빠지고 coverage가 줄어 문서 판정이 `unknown`이 된다. 원인은 아직 확인하지 않았다.

## 중단 원인

사용 한도에 도달해 2:20pm(Asia/Seoul)까지 에이전트 호출이 모두 거부됐다. 이 실행에서 에이전트를 모두 약 110개 띄웠다(1차 45, 2차 45, 3차 20). 한도에 걸린 에이전트가 처리하던 요청은 응답 없이 남아 있고, 이미 쓰인 응답은 그대로 유효하다. 한도에 걸린 시각 이후의 요청은 하나도 처리되지 않았다.

## 이어서 실행하기

한도가 풀린 뒤, 저장소 루트에서 두 명령을 다시 실행하면 끝난 쌍·단계는 건너뛰고 다음 요청만 새로 만든다. 같은 `--out`을 써야 한다. 다른 설정이나 지시문으로 바꾸면 거부된다.

```bash
python -m pipelines.m1_semantic run --backend subagent_relay --src-dir datasets/m1_controlled_v41/src --gen-dir datasets/m1_controlled_v41/gen --ids-file datasets/m1_controlled_v41/subsets/smoke.txt --out experiments/EVALUATION/sonnet_smoke_20261210/m1_semantic
python -m pipelines.m2_local run --backend subagent_relay --src-dir datasets/m1_controlled_v41/src --gen-dir datasets/m1_controlled_v41/gen --ids-file datasets/m1_controlled_v41/subsets/smoke.txt --out experiments/EVALUATION/sonnet_smoke_20261210/m2_local
```

응답이 없는 요청은 `response.txt`가 없는 `request.md`로 찾는다. `relay_tools/`에 이 실행에서 쓴 보조 스크립트를 그대로 보관했다(`pending.py`: 응답 없는 요청 나열, `next.py`: 새 요청만 골라 표시, `batch.py`: 요청을 에이전트 한 개가 처리할 묶음으로 나눔, `wave.sh`: 위 과정을 한 번에). 이 스크립트들은 임시 폴더(`$TEMP`)의 경로를 가정하므로 쓰기 전에 경로를 맞춰야 한다.

남은 단계는 M1이 L 대응·V 재확인·집계, M2가 영역 판독 마무리·짝짓기·영역 안 대응·재확인·점수다. 모델 호출이 필요한 단계마다 실행을 한 번씩 이어서 해야 하므로 여러 차례 더 돌려야 한다.

## 이 실행의 한계

- 모델 설정(온도, 시드)이 통제되지 않아 같은 입력을 다시 돌리면 다른 답이 나올 수 있다.
- smoke 15쌍은 연결과 형식을 확인하는 용도다. 성능을 판단하기에는 표본이 작다.
- 정답 대조(`experiments/EVALUATION/m1_controlled_validation`)는 최종 점수가 있어야 하므로 아직 하지 않았다. M2는 대조 도구가 아직 없다.
