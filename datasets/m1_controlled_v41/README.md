# M1 v4.1 통제 평가셋

20개 서식에서 만든 기준·후보 336쌍이다. 쌍 하나가 `src/<쌍 ID>/`와 `gen/<쌍 ID>/` 폴더 한 쌍이다. 쌍 ID(P0001…)는 익명이라 조작 종류가 드러나지 않는다.

## 사용

M1 파이프라인에 두 폴더를 그대로 넣는다.

    python -m pipelines.m1_semantic run --src-dir datasets/m1_controlled_v41/src --gen-dir datasets/m1_controlled_v41/gen --config pipelines/config.local.json --out work/v41_run1
    python -m pipelines.m1_semantic run --src-dir datasets/m1_controlled_v41/src --gen-dir datasets/m1_controlled_v41/gen --ids-file datasets/m1_controlled_v41/subsets/smoke.txt --config pipelines/config.local.json --out work/v41_smoke

측정 결과는 `<out>/report.html`에서 쌍별 점수와 이미지로 본다. 정답과 대조해 지표가 맞게 측정하는지 확인하려면 [experiments/EVALUATION/m1_controlled_validation](../../experiments/EVALUATION/m1_controlled_validation/README.md)을 쓴다.

`subsets/smoke.txt`는 조작 종류마다 첫 번째 쌍 1개씩 모은 15쌍이다. 새 모델을 붙였을 때 연결과 응답 파싱을 빠르게 확인하는 용도이고, 성능을 판단하기에는 표본이 작다.

## 파일

| 경로 | 내용 | 모델 입력 |
|---|---|---|
| `src/<쌍 ID>/p01.png …` | 원본 페이지 이미지 | 예 |
| `gen/<쌍 ID>/p01.png …` | 생성(후보) 페이지 이미지 | 예 |
| `subsets/smoke.txt` | 부분 실행용 쌍 ID 목록(`--ids-file`). 조작 종류는 적지 않는다 | 아니요 |
| `ground_truth/expected.jsonl` | 쌍 ID별 조작 내용과 기대 FP/FN. 정답 대조 도구만 읽는다 | 아니요 |
| `ground_truth/forms.json` | 서식 정의와 출처 | 아니요 |
| `comparison.html`, `review/` | 사람이 보는 원본·후보 비교 화면과 원래 HTML·글꼴 | 아니요 |
| `sha256.json` | `src/`, `gen/` 이미지 무결성 검사용 | 아니요 |

- 같은 서식에서 나온 쌍들은 같은 원본을 쓴다. 원본 이미지는 쌍마다 복사해 두었다(원본 30종). 내용이 같은 파일이라 git 저장소 크기는 늘지 않는다.
- 이미지는 페이지 순서대로 저장한 PNG다. 원래 긴 이미지의 픽셀을 그대로 보존해 인쇄 페이지 및 의도적으로 추가한 페이지 구분선에서 나눴다. 잘린 후보는 보이는 부분까지 제공한다.
- `review/html`의 파일 이름(예: `F01_add1c.html`)에 조작 종류가 드러나므로 모델 입력으로 쓰지 않는다.

## 정답 범위

기대값은 79쌍에서 전체 TP를 기재했고 237쌍에서 조작 차이만 기재했다. 잘림 20쌍은 unknown이다. tp=null은 미확정을 뜻한다. B instance에서 기대 invalid가 1 이상인 쌍은 0건이다.

패키지에 동봉한 파이프라인과 프롬프트 참조 파일은 eval_docgen의 exp-a/u2-gpt-followup 브랜치 커밋 8515238cc86d9078a7f88d11a928190f19095f3f에서 가져왔다. 저장소에서의 위치는 datasets/m1_controlled_v41/이다.

## 원본과 후보 비교

[comparison.html](comparison.html)을 로컬 브라우저에서 열면 평가에 쓰는 원본·후보 PNG를 쪽 순서대로 비교하고, 쌍마다 기대 조작 내용을 볼 수 있다. GitHub에서 보려면 저장소를 내려받아 이 폴더에서 연다. P0001 같은 쌍 ID 또는 기존 조작 ID로 검색할 수 있고 `comparison.html#P0001`처럼 특정 쌍으로 바로 이동할 수 있다.

각 패널의 HTML 링크는 해당 이미지를 만든 문서를 연다. 하단 잘림은 렌더 시 적용되므로 잘림 범위는 PNG에서 확인한다. 로컬 열람용 HTML의 글꼴 경로는 `review/fonts/`를 가리킨다.
