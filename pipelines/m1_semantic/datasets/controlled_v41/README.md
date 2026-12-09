# M1 v4.1 통제 평가셋

20개 서식에서 만든 기준·후보 336쌍이다. 입력 이미지는 익명 ID로 저장했다. 원본이 같은 쌍은 기준 이미지를 공유한다. 각 쌍의 원본과 후보는 pairs.jsonl의 src와 cand 배열 순서대로 읽는다. 감소 실험은 제작 manifest의 source_id를 따른다.

## 실행과 채점

실행, 부분 실행, 채점, 보고서 작성은 모두 파이프라인 명령 하나로 합니다. 방법은 [pipelines/m1_semantic/README.md의 "통제 데이터로 검증"](../../README.md#3-통제-데이터로-검증)에 있다. 요약하면 다음과 같다.

    python -m pipelines.m1_semantic check --dataset pipelines/m1_semantic/datasets/controlled_v41
    python -m pipelines.m1_semantic run   --dataset pipelines/m1_semantic/datasets/controlled_v41 --subset smoke --backend openai_compatible --out work/v41_smoke
    python -m pipelines.m1_semantic run   --dataset pipelines/m1_semantic/datasets/controlled_v41 --backend openai_compatible --out work/v41_run1
    python -m pipelines.m1_semantic score --dataset pipelines/m1_semantic/datasets/controlled_v41 work/v41_run1 [work/v41_run2 ...] --report work/v41_report.md

각 쌍의 기대 판정은 정답에서 정한다. A나 B에 결함이 있으면 fail, 잘림처럼 판단할 수 없으면 unknown, 그 밖에는 pass다. 잘림 쌍과 판단 불가 쌍은 A/B 정답 건수가 없으므로, 결함 탐지율과 건수 비교에서는 빠지고 판정 일치에서만 쓴다. `subsets/smoke.txt`는 조작 종류마다 1쌍씩 모은 15쌍이다. 동작 확인용이며, 성능을 판단하기에는 표본이 작다.

## 파일

- pairs.jsonl은 pair_id, src, cand를 담은 파이프라인 입력 목록이다. 모든 경로는 이 폴더 기준이다.
- images/는 페이지 순서대로 저장한 PNG다. 원래 긴 이미지의 픽셀을 그대로 보존해 인쇄 페이지 및 의도적으로 추가한 페이지 구분선에서 나눴다. 잘린 후보는 보이는 부분까지 제공한다.
- ground_truth/는 채점(`score`)만 읽는다. 실행(`run`)은 읽지 않는다.
- subsets/는 부분 실행용 쌍 ID 목록이다(`--subset <파일 이름>`). ID만 들어 있고 조작 종류는 적지 않는다.
- sha256.json은 입력 PNG 무결성 검사에 사용한다.
- ground_truth/expected.jsonl은 결과의 쌍 ID를 기존 비교 HTML의 조작 ID 및 기대값과 연결한다. ground_truth/forms.json은 서식 정의와 출처다.

## 정답 범위

기대값은 79쌍에서 전체 TP를 기재했고 237쌍에서 조작 차이만 기재했다. 잘림 20쌍은 unknown이다. tp=null은 미확정을 뜻한다. B instance에서 기대 invalid가 1 이상인 쌍은 0건이다.

패키지에 동봉한 파이프라인과 프롬프트 참조 파일은 eval_docgen의 exp-a/u2-gpt-followup 브랜치 커밋 8515238cc86d9078a7f88d11a928190f19095f3f에서 가져왔다. 기존 저장소에 추가할 때는 pipelines/m1_semantic/datasets/controlled_v41/ 디렉터리만 복사하면 된다.

## 원본과 후보 비교

[comparison.html](comparison.html)을 로컬 브라우저에서 열면 평가에 쓰는 원본·후보 PNG를 쪽 순서대로 비교할 수 있다. GitHub에서 보려면 저장소를 내려받아 images/와 review/가 있는 폴더에서 연다. P0001 같은 평가 쌍 ID 또는 기존 조작 ID로 검색할 수 있고 comparison.html#P0001처럼 특정 쌍으로 바로 이동할 수 있다.

각 패널의 HTML 링크는 해당 이미지를 만든 문서를 연다. 하단 잘림은 렌더 시 적용되므로 잘림 범위는 PNG에서 확인한다. 로컬 열람용 HTML의 글꼴 경로는 review/fonts/를 가리킨다. 모델 실행용 입력은 pairs.jsonl과 images/에 있다.
