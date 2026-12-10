# M1 v4.1 통제 평가셋

20개 서식에서 만든 기준·후보 336쌍이다. 입력 이미지는 익명 ID로 저장했다. 원본이 같은 쌍은 기준 이미지를 공유한다. 각 쌍의 원본과 후보는 pairs.jsonl의 src와 cand 배열 순서대로 읽는다. 감소 실험은 제작 manifest의 source_id를 따른다.

## 사용

이 폴더는 M1 파이프라인에 넣을 수 있는 쌍 목록(`pairs.jsonl`)과 이미지, 그리고 지표 검증용 정답으로 이루어져 있다.

    python -m pipelines.m1_semantic run --pairs datasets/m1_controlled_v41/pairs.jsonl --backend openai_compatible --out work/v41_run1
    python -m pipelines.m1_semantic run --pairs datasets/m1_controlled_v41/pairs.jsonl --ids-file datasets/m1_controlled_v41/subsets/smoke.txt --backend openai_compatible --out work/v41_smoke

측정 결과는 `<out>/report.html`에서 쌍별 점수와 이미지로 본다. 정답과 대조해 지표가 맞게 측정하는지 확인하려면 [experiments/EVALUATION/m1_controlled_validation](../../experiments/EVALUATION/m1_controlled_validation/README.md)을 쓴다. `subsets/smoke.txt`는 조작 종류마다 1쌍씩 모은 15쌍이다. 동작 확인용이며, 성능을 판단하기에는 표본이 작다.

## 파일

- pairs.jsonl은 pair_id, src, cand를 담은 파이프라인 입력 목록이다. 모든 경로는 이 폴더 기준이다.
- images/는 페이지 순서대로 저장한 PNG다. 원래 긴 이미지의 픽셀을 그대로 보존해 인쇄 페이지 및 의도적으로 추가한 페이지 구분선에서 나눴다. 잘린 후보는 보이는 부분까지 제공한다.
- ground_truth/는 지표 검증 도구만 읽는다. 파이프라인은 읽지 않는다.
- subsets/는 부분 실행용 쌍 ID 목록이다(`--ids-file`). ID만 들어 있고 조작 종류는 적지 않는다.
- sha256.json은 입력 PNG 무결성 검사에 사용한다.
- ground_truth/expected.jsonl은 결과의 쌍 ID를 기존 비교 HTML의 조작 ID 및 기대값과 연결한다. ground_truth/forms.json은 서식 정의와 출처다.
- review/와 comparison.html은 사람이 보는 자료다. review/html의 파일 이름(예: F01_add1c.html)에 조작 종류가 드러나므로 모델 입력으로 쓰지 않는다. 측정에는 pairs.jsonl과 images/만 쓴다.

## 정답 범위

기대값은 79쌍에서 전체 TP를 기재했고 237쌍에서 조작 차이만 기재했다. 잘림 20쌍은 unknown이다. tp=null은 미확정을 뜻한다. B instance에서 기대 invalid가 1 이상인 쌍은 0건이다.

패키지에 동봉한 파이프라인과 프롬프트 참조 파일은 eval_docgen의 exp-a/u2-gpt-followup 브랜치 커밋 8515238cc86d9078a7f88d11a928190f19095f3f에서 가져왔다. 저장소에서의 위치는 datasets/m1_controlled_v41/이다.

## 원본과 후보 비교

[comparison.html](comparison.html)을 로컬 브라우저에서 열면 평가에 쓰는 원본·후보 PNG를 쪽 순서대로 비교할 수 있다. GitHub에서 보려면 저장소를 내려받아 images/와 review/가 있는 폴더에서 연다. P0001 같은 평가 쌍 ID 또는 기존 조작 ID로 검색할 수 있고 comparison.html#P0001처럼 특정 쌍으로 바로 이동할 수 있다.

각 패널의 HTML 링크는 해당 이미지를 만든 문서를 연다. 하단 잘림은 렌더 시 적용되므로 잘림 범위는 PNG에서 확인한다. 로컬 열람용 HTML의 글꼴 경로는 review/fonts/를 가리킨다. 모델 실행용 입력은 pairs.jsonl과 images/에 있다.
