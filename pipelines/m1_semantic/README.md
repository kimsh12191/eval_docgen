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

## 사용법

명령은 하나(`python -m pipelines.m1_semantic`)이고, 쌍 하나를 돌릴 때와 데이터셋 전체를 돌릴 때 같은 코드를 씁니다. 쌍 하나는 크기 1인 데이터셋으로 취급합니다. Python 3.10 이상에서 저장소 루트를 기준으로 실행합니다.

| 하위 명령 | 하는 일 |
|---|---|
| `run` | 파이프라인을 실행합니다. 대상은 `--src/--cand`로 지정한 쌍 하나, 또는 `--dataset`으로 지정한 데이터셋(전체, `--subset`, `--ids`)입니다. 결과는 `<out>/<pair_id>/`에 쌓입니다. |
| `check` | 데이터셋 이미지가 모두 있는지, 해시가 맞는지 확인합니다. |
| `score` | 실행 폴더를 데이터셋 정답과 대조해 `report.md`(사람이 읽는 보고서)와 `score.json`(전체 수치)을 씁니다. |

`--out`은 모델·설정·반복마다 새 폴더를 씁니다. 중간에 끊겨도 같은 명령을 다시 실행하면 끝난 쌍은 건너뛰고 이어서 진행합니다.

### 1. 백엔드 정하기

| `--backend` | 설정 |
|---|---|
| `openai_compatible` | 내부망 vLLM 등. `M1_VLLM_BASE_URL`(…/v1)과 `M1_VLLM_MODEL`을 설정합니다. 이미지 입력을 받는 모델이어야 합니다. |
| `anthropic_api` | `ANTHROPIC_API_KEY`가 필요합니다. 모델은 `M1_ANTHROPIC_MODEL`로 바꿀 수 있습니다. |
| `subagent_relay` (기본값) | API 없이 에이전트가 중계합니다. 단계마다 `request.md`를 쓰고 멈추며, 에이전트가 지정 경로에 `response.txt`를 쓰면 같은 명령을 다시 실행합니다. |

```bash
export M1_VLLM_BASE_URL=http://<vllm-host>:<port>/v1
```

```bash
export M1_VLLM_MODEL=<model-name>
```

### 2. 쌍 하나 평가

```bash
python -m pipelines.m1_semantic run --backend openai_compatible --src original/p01.png --cand generated/p01.png generated/p02.png --out work/one
```

결과는 `work/one/pair/m1.json`에 생깁니다. `--pair-id`로 폴더 이름을 바꿀 수 있습니다.

### 3. 통제 데이터로 검증

`datasets/controlled_v41/`에는 20개 서식에서 만든 원본·후보 336쌍과 정답(쌍마다 어떤 조작을 했고 FP/FN이 몇 건이어야 하는지)이 있습니다. 데이터 설명은 [datasets/controlled_v41/README.md](datasets/controlled_v41/README.md)에 있습니다.

입력을 확인합니다.

```bash
python -m pipelines.m1_semantic check --dataset pipelines/m1_semantic/datasets/controlled_v41
```

15쌍(조작 종류마다 1쌍)으로 끝까지 동작하는지 먼저 봅니다.

```bash
python -m pipelines.m1_semantic run --backend openai_compatible --dataset pipelines/m1_semantic/datasets/controlled_v41 --subset smoke --out work/v41_smoke
```

336쌍 전체를 돌립니다. 반복 측정을 하려면 `--out`만 바꿔(`run2`, `run3` …) 다시 실행합니다.

```bash
python -m pipelines.m1_semantic run --backend openai_compatible --dataset pipelines/m1_semantic/datasets/controlled_v41 --out work/v41_run1
```

채점하고 보고서를 만듭니다. 반복한 폴더를 모두 넘기면 반복 일치도도 함께 계산합니다.

```bash
python -m pipelines.m1_semantic score --dataset pipelines/m1_semantic/datasets/controlled_v41 work/v41_run1 work/v41_run2 --report work/v41_report.md
```

보고서(`report.md`)는 다음 순서로 구성됩니다.
1. 실행 정보: 백엔드, 모델, temperature, 프롬프트 버전, 실행된 쌍 수
2. 요약 표: 판정 일치율, A/B 결함 탐지율, 정상 쌍 오탐률, 건수 정확도, null 비율
3. 기대 판정 × 실제 판정 표
4. 조작 종류별 판정 일치율
5. 반복 일치도
6. 사례 목록: 정상 쌍인데 결함이 나온 경우, 결함을 놓친 경우, 건수가 다른 경우. 쌍 ID를 누르면 데이터셋의 `comparison.html`에서 원본과 후보 이미지를 나란히 볼 수 있습니다.

합격 기준은 보고서가 정하지 않습니다. 실행 전에 사전 등록 문서에 기준을 적고, 그 기준으로 판정합니다. 파이프라인은 실행 중에 정답 폴더를 읽지 않으며, 정답은 `score`만 읽습니다.

### 다른 데이터셋을 쓰려면

같은 형식의 폴더를 만들면 `--dataset`으로 바로 쓸 수 있습니다.

| 파일 | 필수 | 내용 |
|---|---|---|
| `pairs.jsonl` | 예 | 한 줄에 `{"pair_id", "src": [...], "cand": [...]}`. 경로는 이 폴더 기준이고 페이지 순서대로 적습니다. |
| `ground_truth/expected.jsonl` | `score`에 필요 | 쌍별 기대 FP/FN과 조작 종류. 형식은 controlled_v41을 참고합니다. |
| `sha256.json` | 아니오 | 이미지 해시. 있으면 `check`가 대조합니다. |
| `subsets/<이름>.txt` | 아니오 | 부분 실행용 쌍 ID 목록. `--subset <이름>`으로 씁니다. |
| `comparison.html` | 아니오 | 이미지 비교 화면. 있으면 보고서가 쌍마다 링크를 겁니다. |

## 출력 (쌍마다)

`<out>/<pair_id>/` 아래에 다음 파일이 생깁니다.
- `m1.json`: 성분별 TP/FP/FN, valid/invalid/unknown, edit_ops, raw, score, status. 스킬 결과와 같은 키를 씁니다.
- `trace.json`: 재확인 전 건수, 재확인 결과, 노드 대응표, 판독 크기. 결과가 어느 단계에서 갈렸는지 추적할 때 봅니다.
- `R1_source/`, `R2_candidate/`, `L_align/`, `V_verify/`: 단계별 요청, 원 응답, 호출 조건(`call_meta.json`)

## 코드 구성

| 파일 | 역할 |
|---|---|
| `__main__.py` | 명령줄 진입점 (`run`, `check`, `score`) |
| `dataset.py` | 쌍 목록, 부분집합 선택, 해시 확인, 정답 읽기. 쌍 하나도 같은 객체로 다룹니다. |
| `runner.py` | 데이터셋의 쌍을 차례로 실행하고, 이어서 실행할 수 있게 상태를 관리합니다. |
| `driver.py` | 쌍 하나의 R1→R2→L→V→G 단계 |
| `prompts.py` | 단계별 지시문(스킬 원문 사용) |
| `adapter.py` | 모델 호출. 백엔드 교체는 이 파일만 고칩니다. |
| `aggregate.py` | 집계 규칙(위 절). 모델을 호출하지 않습니다. |
| `scoring.py`, `report.py` | 정답 대조, 보고서 작성 |
| `normalize.py` | 파이프라인과 스킬의 m1.json을 같은 비교 행으로 바꿉니다. |

## 테스트

```bash
python -m pytest -q pipelines/m1_semantic/tests
```

모델을 호출하지 않고 다음을 검사합니다.
- **집계:** 리포트 점수 20개를 재현하는지, 그리고 위 규칙대로 계산하는지
- **채점:** 정답과 같은 가짜 결과면 탐지율 1·오탐률 0, 모두 pass면 탐지율 0, 모두 fail이면 오탐률 1이 나오는지
- **실행:** 쌍 하나 실행과 데이터셋 실행이 같은 입력 설정과 폴더 구조를 만드는지
- **보고서:** `score`가 보고서와 score.json을 쓰는지
