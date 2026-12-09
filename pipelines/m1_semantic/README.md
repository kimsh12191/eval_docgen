# M1 Semantic 파이프라인

`skills/docgen-m1-semantic`과 같은 M1 v4.1 평가를 고정된 단계로 실행하는 코드입니다. 두 방식은 다음과 같이 다릅니다.
- **스킬:** 에이전트가 문서를 읽고 판단 순서를 스스로 정합니다.
- **파이프라인:** 모델이 하는 일을 네 번의 호출로 나누고, 건수 계산과 점수, 판정은 Python이 합니다.

모델 호출은 한 곳(`adapter.py`)에만 있습니다. 그래서 Sonnet, 내부망 vLLM 모델 등 다른 모델로 바꿔도 나머지 코드는 그대로 씁니다.

> **현재 상태:** 실험용입니다. 공식 M1 결과는 아직 스킬로 냅니다. 1차 비교 실험에서 독립 판독마다 필드를 나누는 단위가 달라지는 문제가 확인됐습니다. 판독 단위를 고정하기 전에는 점수를 운영 판단에 쓰지 마세요. 근거는 [실험 결과](../../experiments/EVALUATION/m1_skill_vs_pipeline/RESULTS.md)에 있습니다.

## 처리 순서

| 단계 | 하는 일 | 처리 주체 | 입력 |
|---|---|---|---|
| R1 원본 판독 | 원본 이미지의 필드, 그룹, 관계, 기록을 JSON으로 적고 평가 범위를 정함 | 모델 | 원본 이미지 |
| R2 후보 판독 | 후보 이미지를 같은 형식으로 적음 | 모델 | 후보 이미지, R1이 정한 범위 문장 |
| L 대응·감사 | 같은 필드끼리 짝짓고, 역할을 반영한 노드 대응표를 만들고, 후보의 기록이 올바른 곳에 있는지 점검함 | 모델 | 두 판독 결과, 두 이미지 |
| V 재확인 | 결함 후보 전부와 일치 항목 3개를 새 호출에서 참/거짓/모름으로 다시 확인함 | 모델 | 두 이미지, 명제 목록. 이전 점수는 넣지 않음 |
| G 집계 | 건수, 점수, 판정 계산 | Python | 위 결과 |

각 단계의 지시문은 스킬의 `references/v4_reader.md`, `v4_alignment.md`, `v4_spec.md` 원문을 잘라 씁니다(`prompts.py`). 스킬 문서를 고치면 파이프라인 프롬프트도 함께 바뀝니다. 바뀐 내용은 결과의 `prompt_version`으로 구분합니다.

## 집계 규칙 (`aggregate.py`)

- **A, B_schema:** `raw = 2TP/(2TP+FP+FN)`, `score = min(raw, 0.95^(FP+FN))`.
- **B_instance:** `raw = valid/(valid+invalid)`, `score = min(raw, 0.95^invalid)`. B는 B_schema와 B_instance 중 작은 값입니다.
- **1:1 대응:** 한 노드가 두 번 짝지어지면 그 짝들은 결함으로 세지 않고 unknown으로 둡니다.
- **B_schema 엣지 비교:** 원본 엣지를 노드 대응표로 옮긴 뒤, 후보에 같은 종류의 관계가 대응 끝점 사이에 있으면 일치로 셉니다.
- **재확인 반영:** 결함 후보가 재확인에서 확인되지 않으면(반박 또는 모름) unknown으로 옮깁니다. 일치 항목이 반박되어도 unknown으로 옮깁니다.
- **null:** 한 성분에 unknown이나 모호한 대응이 하나라도 있으면 그 성분의 점수는 `null`입니다. unknown을 빼고 계산한 값도 `sens_raw`, `sens_score`로 함께 남깁니다.
- **판정:** 확정된 결함(FP, FN, invalid)이 하나라도 있으면 `fail`, 결함은 없고 null인 성분이 있으면 `unknown`, 둘 다 아니면 `pass`입니다.

## 실행

Python 3.10 이상에서 저장소 루트를 기준으로 실행합니다. 쌍 하나는 폴더 하나에 저장하고, 단계별 요청과 응답이 그 안에 쌓입니다. 중간에 끊겨도 같은 명령을 다시 실행하면 이어서 진행합니다.

### 내부망 vLLM (OpenAI 호환 API)

이미지 입력을 받는 모델이어야 합니다. 텍스트 전용 모델에서는 판독 단계가 동작하지 않습니다.

```bash
export M1_VLLM_BASE_URL=http://<vllm-host>:<port>/v1
```

```bash
export M1_VLLM_MODEL=<model-name>
```

```bash
python pipelines/m1_semantic/driver.py work/pair01 --backend openai_compatible --src original/p01.png --cand generated/p01.png
```

### Anthropic API

`ANTHROPIC_API_KEY`가 있으면 사용합니다. 모델은 `M1_ANTHROPIC_MODEL`로 바꿀 수 있습니다.

```bash
python pipelines/m1_semantic/driver.py work/pair01 --backend anthropic_api --src original/p01.png --cand generated/p01.png
```

### API 키 없이 에이전트로 중계 (`subagent_relay`, 기본값)

코드가 단계별 `request.md`를 쓰고 `PENDING <경로>`를 출력한 뒤 멈춥니다. 에이전트(예: Claude Code 서브에이전트)가 그 파일을 읽고 지정된 경로에 `response.txt`를 쓰면, 같은 명령을 다시 실행해 다음 단계로 넘어갑니다.

## 통제 데이터로 검증하기

`datasets/controlled_v41/`에는 20개 서식에서 만든 원본·후보 336쌍과 정답이 있습니다. 정답에는 쌍마다 어떤 조작을 했고 FP/FN이 몇 건이어야 하는지가 들어 있습니다. 순서는 다음과 같습니다.

1. **입력 확인:** `run_pairs.py --check`로 이미지 해시를 확인합니다.
2. **동작 확인:** `--pair-list subsets/smoke.txt`로 15쌍만 돌려 백엔드가 끝까지 동작하는지 봅니다.
3. **전체 실행:** `--all`로 336쌍을 돌립니다. 반복 측정은 `--out`을 바꿔 다시 실행합니다.
4. **채점:** `score_runs.py <실행 폴더...>`로 정답과 대조합니다. 판정 일치율, 결함 탐지율, 정상 쌍 오탐률, 건수 일치율, 반복 일치도가 나옵니다.

명령과 출력 항목의 뜻은 [datasets/controlled_v41/README.md](datasets/controlled_v41/README.md)에 있습니다. 평가 중에는 파이프라인이 정답 폴더를 읽지 않습니다. 정답은 채점 단계에서만 읽습니다.

## 출력

`work/pair01/` 아래에 다음 파일이 생깁니다.
- `m1.json`: 성분별 TP/FP/FN, valid/invalid/unknown, edit_ops, raw, score, status. 형식은 스킬 결과와 같은 키를 씁니다.
- `trace.json`: 재확인 전 건수, 재확인 결과, 노드 대응표, 판독 크기. 결과가 어느 단계에서 갈렸는지 추적할 때 씁니다.
- `R1_source/`, `R2_candidate/`, `L_align/`, `V_verify/`: 단계별 요청, 원 응답, 호출 조건(`call_meta.json`)

`normalize.py`는 파이프라인과 스킬의 m1.json을 같은 비교 행으로 바꿉니다.

## 테스트

```bash
python -m pytest -q pipelines/m1_semantic/tests
```

다음 두 가지를 검사합니다. 모델은 호출하지 않습니다.
- **집계 코드:** 리포트 점수 20개를 재현하는지, 그리고 위 규칙대로 계산하는지 봅니다.
- **채점 코드:** 가짜 실행 결과 세 가지를 넣어 채점 결과가 맞게 나오는지 본다. 정답과 같은 결과면 탐지율 1·오탐률 0, 모두 pass면 탐지율 0, 모두 fail이면 오탐률 1이어야 합니다.
