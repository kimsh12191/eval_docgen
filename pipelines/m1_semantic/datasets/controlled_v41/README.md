# M1 v4.1 통제 평가셋

20개 서식에서 만든 기준·후보 336쌍이다. 입력 이미지는 익명 ID로 저장했다. 원본이 같은 쌍은 기준 이미지를 공유한다. 각 쌍의 원본과 후보는 pairs.jsonl의 src와 cand 배열 순서대로 읽는다. 감소 실험은 제작 manifest의 source_id를 따른다.

## 실행

저장소 루트 또는 패키지 압축을 해제한 루트에서 실행한다. Python 3.10 이상을 사용한다.

    python pipelines/m1_semantic/datasets/controlled_v41/run_pairs.py --check
    python pipelines/m1_semantic/datasets/controlled_v41/run_pairs.py --pair P0001 --backend openai_compatible --out work/m1_v41/vllm_run1
    python pipelines/m1_semantic/datasets/controlled_v41/run_pairs.py --all --backend openai_compatible --out work/m1_v41/vllm_run1
    python pipelines/m1_semantic/datasets/controlled_v41/run_pairs.py --pair-list pipelines/m1_semantic/datasets/controlled_v41/subsets/smoke.txt --backend openai_compatible --out work/m1_v41/vllm_smoke

vLLM 사용 시 M1_VLLM_BASE_URL과 M1_VLLM_MODEL을 먼저 설정한다. Anthropic API와 subagent_relay도 지원한다. 모델이나 설정을 바꾸면 별도 --out 경로를 지정한다. 결과는 <out>/<pair_id>/m1.json에 저장된다. 중단 후 같은 경로로 다시 실행할 수 있다. subagent_relay는 단계별 request.md를 만들며 사용자가 응답 파일을 채운 후 재실행한다.

## 결과 채점

실행이 끝난 폴더를 정답과 대조한다. 모델은 호출하지 않는다. 같은 설정으로 여러 번 실행했다면 폴더를 모두 넘긴다. 그러면 반복 간 일치도도 함께 계산한다.

    python pipelines/m1_semantic/datasets/controlled_v41/score_runs.py work/m1_v41/vllm_run1 work/m1_v41/vllm_run2 --out work/m1_v41/score.json

각 쌍의 기대 판정은 정답에서 정한다. A나 B에 결함이 있으면 fail, 잘림처럼 판단할 수 없으면 unknown, 그 밖에는 pass다. 출력 항목은 다음과 같다.

| 항목 | 뜻 |
|---|---|
| `status_agreement`, `status_confusion` | 기대 판정과 실제 판정이 일치한 비율, 그리고 기대→실제 조합별 건수 |
| `sensitivity` (A, B_schema) | 정답에 결함이 있는 쌍 중 결함을 1건 이상 확정한 비율 |
| `false_alarm_rate` | 결함이 없는 쌍(동일 PNG, 재렌더, 페이지 분할, 카드형, 행 수 변화 등) 중 결함을 확정한 비율 |
| `exact_count_rate` | FP와 FN 건수가 정답과 정확히 같은 비율 |
| `median_abs_edit_ops_diff` | 편집 수(FP+FN)와 정답의 차이 중앙값 |
| `null_rate` | 점수가 null로 나온 비율 |
| `by_op` (score.json) | 조작 종류별 판정 일치율 |
| `consistency` | 2회 이상 실행했을 때 판정이 모두 같은 쌍의 비율과 편집 수의 차이 |

잘림 쌍과 판단 불가 쌍은 A/B 정답 건수가 없다. 그래서 탐지율 계산에서는 빠지고, 판정 일치에서만 쓴다. 채점 코드는 합격 기준을 정하지 않는다. 기준은 실행 전에 사전 등록 문서에 적는다.

## 부분 실행

`subsets/smoke.txt`에는 조작 종류마다 1쌍씩, 모두 15쌍이 들어 있다. 새 모델이나 백엔드가 끝까지 동작하는지 먼저 확인할 때 쓴다. 이 결과는 성능 판단에 쓰기에는 표본이 너무 작다.

## 파일

- pairs.jsonl은 pair_id, src, cand를 담은 파이프라인 입력 목록이다. 모든 경로는 이 폴더 기준이다.
- images/는 페이지 순서대로 저장한 PNG다. 원래 긴 이미지의 픽셀을 그대로 보존해 인쇄 페이지 및 의도적으로 추가한 페이지 구분선에서 나눴다. 잘린 후보는 보이는 부분까지 제공한다.
- score_runs.py는 실행 결과를 정답과 대조한다. ground_truth/는 이 스크립트만 읽는다.
- subsets/는 부분 실행용 쌍 ID 목록이다. ID만 들어 있고 조작 종류는 적지 않는다.
- sha256.json은 입력 PNG 무결성 검사에 사용한다.
- ground_truth/expected.jsonl은 결과의 쌍 ID를 기존 비교 HTML의 조작 ID 및 기대값과 연결한다. ground_truth/forms.json은 서식 정의와 출처다. run_pairs.py는 평가 시 이 폴더를 읽지 않는다.

## 정답 범위

기대값은 79쌍에서 전체 TP를 기재했고 237쌍에서 조작 차이만 기재했다. 잘림 20쌍은 unknown이다. tp=null은 미확정을 뜻한다. B instance에서 기대 invalid가 1 이상인 쌍은 0건이다.

패키지에 동봉한 파이프라인과 프롬프트 참조 파일은 eval_docgen의 exp-a/u2-gpt-followup 브랜치 커밋 8515238cc86d9078a7f88d11a928190f19095f3f에서 가져왔다. 기존 저장소에 추가할 때는 pipelines/m1_semantic/datasets/controlled_v41/ 디렉터리만 복사하면 된다.

## 원본과 후보 비교

[comparison.html](comparison.html)을 로컬 브라우저에서 열면 평가에 쓰는 원본·후보 PNG를 쪽 순서대로 비교할 수 있다. GitHub에서 보려면 저장소를 내려받아 images/와 review/가 있는 폴더에서 연다. P0001 같은 평가 쌍 ID 또는 기존 조작 ID로 검색할 수 있고 comparison.html#P0001처럼 특정 쌍으로 바로 이동할 수 있다.

각 패널의 HTML 링크는 해당 이미지를 만든 문서를 연다. 하단 잘림은 렌더 시 적용되므로 잘림 범위는 PNG에서 확인한다. 로컬 열람용 HTML의 글꼴 경로는 review/fonts/를 가리킨다. 모델 실행용 입력은 pairs.jsonl과 images/에 있다.
