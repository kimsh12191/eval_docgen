# M1 v4.1 통제 평가셋

20개 서식에서 만든 기준·후보 336쌍이다. 입력 이미지는 익명 ID로 저장했다. 원본이 같은 쌍은 기준 이미지를 공유한다. 각 쌍의 원본과 후보는 pairs.jsonl의 src와 cand 배열 순서대로 읽는다. 감소 실험은 제작 manifest의 source_id를 따른다.

## 실행

저장소 루트 또는 패키지 압축을 해제한 루트에서 실행한다. Python 3.10 이상을 사용한다.

    python pipelines/m1_semantic/datasets/controlled_v41/run_pairs.py --check
    python pipelines/m1_semantic/datasets/controlled_v41/run_pairs.py --pair P0001 --backend openai_compatible --out work/m1_v41/vllm_run1
    python pipelines/m1_semantic/datasets/controlled_v41/run_pairs.py --all --backend openai_compatible --out work/m1_v41/vllm_run1

vLLM 사용 시 M1_VLLM_BASE_URL과 M1_VLLM_MODEL을 먼저 설정한다. Anthropic API와 subagent_relay도 지원한다. 모델이나 설정을 바꾸면 별도 --out 경로를 지정한다. 결과는 <out>/<pair_id>/m1.json에 저장된다. 중단 후 같은 경로로 다시 실행할 수 있다. subagent_relay는 단계별 request.md를 만들며 사용자가 응답 파일을 채운 후 재실행한다.

## 파일

- pairs.jsonl은 pair_id, src, cand를 담은 파이프라인 입력 목록이다. 모든 경로는 이 폴더 기준이다.
- images/는 페이지 순서대로 저장한 PNG다. 원래 긴 이미지의 픽셀을 그대로 보존해 인쇄 페이지 및 의도적으로 추가한 페이지 구분선에서 나눴다. 잘린 후보는 보이는 부분까지 제공한다.
- sha256.json은 입력 PNG 무결성 검사에 사용한다.
- ground_truth/expected.jsonl은 결과의 쌍 ID를 기존 비교 HTML의 조작 ID 및 기대값과 연결한다. ground_truth/forms.json은 서식 정의와 출처다. run_pairs.py는 평가 시 이 폴더를 읽지 않는다.

## 정답 범위

기대값은 79쌍에서 전체 TP를 기재했고 237쌍에서 조작 차이만 기재했다. 잘림 20쌍은 unknown이다. tp=null은 미확정을 뜻한다. B instance에서 기대 invalid가 1 이상인 쌍은 0건이다.

패키지에 동봉한 파이프라인과 프롬프트 참조 파일은 eval_docgen의 exp-a/u2-gpt-followup 브랜치 커밋 8515238cc86d9078a7f88d11a928190f19095f3f에서 가져왔다. 기존 저장소에 추가할 때는 pipelines/m1_semantic/datasets/controlled_v41/ 디렉터리만 복사하면 된다.
