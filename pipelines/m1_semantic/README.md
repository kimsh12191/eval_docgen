# M1 Semantic 파이프라인

`skills/docgen-m1-semantic`과 같은 M1 v4.1 평가를 고정된 단계로 실행하는 코드입니다. 두 방식은 다음과 같이 다릅니다.
- **스킬:** 에이전트가 문서를 읽고 판단 순서를 스스로 정합니다.
- **파이프라인:** 모델이 하는 일을 작은 호출로 나누고, 건수 계산과 점수, 판정은 Python이 합니다.

모델 호출은 한 곳(공통 코드의 [`adapter.py`](../common/adapter.py))에만 있습니다. 그래서 Sonnet, 내부망 vLLM 모델 등 다른 모델로 바꿔도 나머지 코드는 그대로 씁니다.

> **현재 상태:** 실험용입니다. 공식 M1 결과는 아직 스킬로 냅니다. 1차 비교 실험에서 독립 판독마다 필드를 나누는 단위가 달라지는 문제가 확인됐습니다. 판독 단위를 고정하기 전에는 점수를 운영 판단에 쓰지 마세요. 근거는 [실험 결과](../../experiments/EVALUATION/m1_skill_vs_pipeline/RESULTS.md)에 있습니다.

## 처리 순서

실행 방식은 설정의 `m1_semantic.mode`로 고릅니다. 기본값은 `split`입니다.

### split (기본값): 호출 하나가 보는 범위를 작게 나눔

문서 전체를 한 호출에 판독시키면 필드가 많은 문서에서 사고 토큰이 한도를 넘거나 호출이 매우 오래 걸립니다. 그래서 M2처럼 문서를 섹션으로 나눠 호출마다 일부만 보게 합니다.

| 단계 | 호출 폴더 | 하는 일 | 호출 하나가 보는 것 |
|---|---|---|---|
| S 섹션 나누기 | `S_src`, `S_gen` | 페이지를 목적별 섹션(bbox)으로 나눔. 원본 호출은 평가 범위도 정함 | 한 문서의 페이지. 출력은 섹션 목록뿐 |
| R 섹션 판독 | `R_src_<S>`, `R_gen_<S>` | 섹션 crop 하나의 필드, 그룹, 섹션 안 관계, 기록을 판독 | 섹션 하나 (`crops/`) |
| X 섹션 간 관계 | `X_src`, `X_gen` | 서로 다른 섹션에 걸친 관계만 적음 | 노드 라벨 목록과 페이지 |
| P 섹션 짝짓기 | `P_pair` | 같은 내용을 담은 섹션끼리 묶음. 한쪽 섹션이 여러 섹션으로 나뉘었으면 함께 묶음 | 섹션 역할과 라벨 (텍스트만) |
| L 대응·감사 | `L_<원본 섹션>__<생성 섹션>` | 묶음 하나 안에서 필드 대응, 노드 대응표, 기록 점검 | 묶음 하나의 판독과 crop |
| V 재확인 | `V_verify_<k>` | 결함 후보와 일치 항목을 `verify_batch`개씩 나눠 확인 | 명제 묶음 하나, 두 문서 페이지 |
| G 집계 | | 건수, 점수, 판정 계산 | Python |

- 섹션 판독은 `S2.f3`처럼 섹션 이름을 붙인 ID로 합칩니다. 그래서 집계(G)는 whole 방식과 같습니다. 짝이 없는 원본 섹션의 필드는 누락으로, 짝이 없는 생성 섹션의 필드는 추가로 셉니다.
- 같은 단계의 독립 호출은 병렬로 보냅니다(`run.concurrency`). subagent 중계에서는 단계마다 한 번씩 멈추므로, 쌍 하나에 최대 5번 멈춥니다.
- 형식이 틀린 응답은 `format_retries`번까지 다시 묻습니다. 그래도 섹션 나누기, 섹션 판독, 관계, 짝짓기, 대응 중 하나라도 쓸 수 없으면 그 쌍은 오류(`error.txt`)로 끝납니다. 재확인 묶음이 실패하면 그 묶음의 명제는 확인되지 않은 것으로 보고 unknown으로 옮깁니다.
- 지시문 버전은 `p2-<해시>`입니다. 지시문 파일이나 인용한 스킬 문서가 바뀌면 해시가 바뀝니다.

**검증 전입니다.** split은 판독 단위가 바뀌므로 whole과 결과가 다를 수 있습니다. 운영에 쓰기 전에 통제 데이터셋 336쌍에서 정답 대조로 whole과 비교해야 합니다.

### whole: 문서 전체를 네 번의 호출로

1차 비교 실험에서 쓴 방식입니다(지시문 버전 `p1-2026-12-08`).

| 단계 | 하는 일 | 처리 주체 | 입력 |
|---|---|---|---|
| R1 원본 판독 | 원본 이미지의 필드, 그룹, 관계, 기록을 JSON으로 적고 평가 범위를 정함 | 모델 | 원본 이미지 |
| R2 후보 판독 | 후보 이미지를 같은 형식으로 적음 | 모델 | 후보 이미지, R1이 정한 범위 문장 |
| L 대응·감사 | 같은 필드끼리 짝짓고, 역할을 반영한 노드 대응표를 만들고, 후보의 기록이 올바른 곳에 있는지 점검함 | 모델 | 두 판독 결과, 두 이미지 |
| V 재확인 | 결함 후보 전부와 일치 항목 3개를 새 호출에서 참/거짓/모름으로 다시 확인함 | 모델 | 두 이미지, 명제 목록. 이전 점수는 넣지 않음 |
| G 집계 | 건수, 점수, 판정 계산 | Python | 위 결과 |

두 방식 모두 판독, 대응, 재확인 지시문에 스킬의 `references/v4_reader.md`, `v4_alignment.md`, `v4_spec.md` 원문을 잘라 씁니다(`prompts.py`). 스킬 문서를 고치면 파이프라인 프롬프트도 함께 바뀝니다. 바뀐 내용은 결과의 `prompt_version`으로 구분합니다.

## 집계 규칙 (`aggregate.py`)

- **A, B_schema:** `raw = 2TP/(2TP+FP+FN)`, `score = min(raw, 0.95^(FP+FN))`.
- **B_instance:** `raw = valid/(valid+invalid)`, `score = min(raw, 0.95^invalid)`. B는 B_schema와 B_instance 중 작은 값입니다.
- **1:1 대응:** 한 노드가 두 번 짝지어지면 그 짝들은 결함으로 세지 않고 unknown으로 둡니다.
- **B_schema 엣지 비교:** 원본 엣지를 노드 대응표로 옮긴 뒤, 후보에 같은 종류의 관계가 대응 끝점 사이에 있으면 일치로 셉니다.
- **재확인 반영:** 결함 후보가 재확인에서 확인되지 않으면(반박 또는 모름) unknown으로 옮깁니다. 일치 항목이 반박되어도 unknown으로 옮깁니다.
- **null:** 한 성분에 unknown이나 모호한 대응이 하나라도 있으면 그 성분의 점수는 `null`입니다. unknown을 빼고 계산한 값도 `sens_raw`, `sens_score`로 함께 남깁니다.
- **판정:** 확정된 결함(FP, FN, invalid)이 하나라도 있으면 `fail`, 결함은 없고 null인 성분이 있으면 `unknown`, 둘 다 아니면 `pass`입니다.

## 사용법

명령은 하나(`python -m pipelines.m1_semantic run`)입니다. 원본 폴더와 생성 폴더를 주면 이름이 같은 문서끼리 짝지어 측정하고, 끝나면 `<out>/report.html`을 만듭니다. Python 3.10 이상에서 저장소 루트를 기준으로 실행합니다.

### 1. 모델 설정

모델과 실행 옵션은 설정 파일로 정합니다. 기본값은 [pipelines/config.json](../config.json)에 있고, 설정 방법은 [pipelines/README.md의 설정](../README.md#설정-configjson)에 있습니다. 내부망 vLLM이면 예시 파일을 복사해 주소와 모델 이름만 채웁니다.

```bash
cp pipelines/config.internal.example.json pipelines/config.local.json
```

| `backend` | 설정 |
|---|---|
| `openai_compatible` | 내부망 vLLM 등. `openai_compatible.base_url`(…/v1)과 `.model`. 이미지 입력을 받는 모델이어야 합니다. |
| `anthropic_api` | `ANTHROPIC_API_KEY`가 필요합니다. 모델은 `anthropic_api.model`. |
| `subagent_relay` (기본값) | API 없이 에이전트가 중계합니다. 단계마다 `request.md`를 쓰고 멈추며, 에이전트가 지정 경로에 `response.txt`를 쓰면 같은 명령을 다시 실행합니다. |

M1에만 있는 옵션은 `m1_semantic` 아래에 있습니다.

| 키 | 뜻 | 기본값 |
|---|---|---|
| `mode` | `split`(섹션 단위 호출) 또는 `whole`(문서 전체 호출) | `split` |
| `verify_controls` | 재확인 단계에 섞는 일치 항목 수 | 3 |
| `verify_batch` | split에서 재확인 호출 하나에 넣는 명제 수 | 10 |
| `crop_margin`, `crop_min_width`, `crop_max_scale` | split의 섹션 crop: 여백(페이지 대비 비율), 최소 폭(px), 최대 확대 배율 | 0.02, 1600, 4 |
| `format_retries` | split에서 형식이 틀린 응답을 다시 묻는 횟수 | 1 |

내부망에서는 `run.concurrency`를 vLLM 서버가 감당할 수 있는 만큼 올립니다(예시 파일은 4). 결과에는 영향이 없습니다.

### 2. 입력 폴더 준비

원본 폴더(`src`)와 생성 폴더(`gen`)를 하나씩 만듭니다.

```
src/                      gen/
  doc001.png                doc001.html   (또는 doc001.png)
  doc002/                   doc002/
    p01.png                   p01.png
    p02.png                   p02.png
```

- **짝짓기:** 두 폴더에서 이름이 같은 문서끼리 짝입니다(`src/doc001.png` ↔ `gen/doc001.html`). 한쪽에만 있는 이름이 있으면 측정을 시작하지 않고 멈춥니다.
- **문서 하나 = 파일 하나 또는 폴더 하나:** 여러 페이지 문서는 폴더로 두고, 폴더 안 파일 이름 순서가 페이지 순서입니다.
- **원본은 이미지**(PNG, JPEG, WebP)입니다.
- **생성 문서는 이미지 또는 HTML**입니다. 한 문서에 이미지와 HTML이 둘 다 있으면 이미지를 씁니다. 실제로 렌더된 결과가 평가 대상이기 때문입니다. 이미지가 없을 때만 HTML을 렌더합니다.
- 생성 모델이 여러 개면 `gen_modelA/`, `gen_modelB/`처럼 폴더를 나눠 따로 실행합니다.

```bash
python -m pipelines.m1_semantic run --config pipelines/config.local.json --src-dir src/ --gen-dir gen/ --out work/run1
```

일부 문서만 돌리려면 `--ids doc001,doc002` 또는 `--ids-file 목록.txt`(한 줄에 이름 하나)를 붙입니다. 통제 데이터셋은 이렇게 실행합니다. `smoke.txt`는 조작 종류마다 1쌍씩 모은 15쌍으로, 연결과 응답 파싱을 빠르게 확인하는 용도입니다.

```bash
python -m pipelines.m1_semantic run --config pipelines/config.local.json --src-dir datasets/m1_controlled_v41/src --gen-dir datasets/m1_controlled_v41/gen --ids-file datasets/m1_controlled_v41/subsets/smoke.txt --out work/v41_smoke
```

`--out`은 모델, 설정, 반복마다 새 폴더를 씁니다. 중간에 끊겨도 같은 명령을 다시 실행하면 끝난 쌍은 건너뛰고 이어서 진행합니다.

HTML은 측정 전에 headless Chromium으로 PNG로 렌더합니다(기본 폭 1240px, 전체 페이지 한 장). 렌더 설정은 설정 파일의 `render`에 있고, 결과는 `<out>/<pair_id>/rendered/`에 남습니다. 브라우저를 찾지 못하면 `render.chromium_path`(또는 `DOCGEN_CHROMIUM_PATH`)로 실행 파일 경로를 지정합니다.

### 3. 결과 보기

`<out>/report.html`을 브라우저로 엽니다. 보고서만 다시 만들려면 다음 명령을 씁니다.

```bash
python -m pipelines.m1_semantic report --out work/run1
```

| 부분 | 내용 |
|---|---|
| 머리말 | 실행 정보(백엔드, 모델, temperature, 프롬프트 버전), 판정별 쌍 수, 판정 필터 |
| 전체 점수 표 | 쌍마다 판정, A score/raw, A FP/FN, B schema score와 FP/FN, B instance 위반/보류, B score. 열 제목을 누르면 정렬됩니다. |
| 쌍별 상세 | 점수, 확정 결함 목록(누락·추가된 필드, 누락·추가된 관계, 위반 기록), 판단을 보류한 항목, 원본과 생성 이미지를 나란히 표시 |

## 출력 (쌍마다)

`<out>/<pair_id>/` 아래에 다음 파일이 생깁니다.
- `m1.json`: 성분별 TP/FP/FN, valid/invalid/unknown, edit_ops, raw, score, status. 스킬 결과와 같은 키를 씁니다.
- `trace.json`: 재확인 전 건수, 재확인 결과, 노드 대응표, 판독 크기. split이면 섹션 목록, 섹션 짝, 버린 관계, 재확인 묶음도 남습니다. 결과가 어느 단계에서 갈렸는지 추적할 때 봅니다.
- `obs_src.json`, `obs_cand.json`, `align.json`: 집계에 들어간 판독과 대응(split이면 섹션별 결과를 합친 것)
- 단계별 폴더: 요청, 원 응답, 호출 조건과 토큰 사용량(`call_meta.json`). split은 `S_*`, `R_*`, `X_*`, `P_pair`, `L_*`, `V_verify_*`, whole은 `R1_source/`, `R2_candidate/`, `L_align/`, `V_verify/`
- `crops/`: split에서 잘라낸 섹션 이미지
- `rendered/`: HTML 입력을 렌더한 PNG (HTML 입력이 있을 때만)

## 지표 자체를 검증하려면

이 파이프라인은 M1을 측정만 합니다. 측정이 맞는지, 즉 일부러 넣은 결함을 찾아내고 정상 문서를 통과시키는지는 별도로 확인합니다. 조작 내용을 아는 [datasets/m1_controlled_v41](../../datasets/m1_controlled_v41/README.md)을 위 방법으로 돌린 뒤, 결과 폴더를 [experiments/EVALUATION/m1_controlled_validation](../../experiments/EVALUATION/m1_controlled_validation/README.md)의 도구로 정답과 대조합니다.

## 코드 구성

입력 폴더 처리, 모델 호출, HTML 렌더, 쌍 순회, 명령줄은 지표 공통 코드([pipelines/common](../README.md))를 씁니다. 이 폴더에는 M1에만 해당하는 부분이 있습니다.

| 파일 | 역할 |
|---|---|
| `__main__.py` | 명령줄 진입점. 공통 CLI에 M1 측정 함수와 보고서를 넘김 |
| `driver.py` | 쌍 하나의 단계 (split: S→R→X·P→L→V→G, whole: R1→R2→L→V→G) |
| `prompts.py` | 단계별 지시문(스킬 원문 사용) |
| `checks.py` | split 단계 응답 검사 |
| `aggregate.py` | 집계 규칙(위 절). 모델을 호출하지 않습니다. |
| `report.py` | `report.html` 작성 |
| `normalize.py` | 파이프라인과 스킬의 m1.json을 같은 비교 행으로 바꿈 |

## 테스트

```bash
python -m pytest -q pipelines/m1_semantic/tests
```

모델을 호출하지 않고 다음을 검사합니다.
- **집계:** 리포트 점수 20개를 재현하는지, 그리고 위 규칙대로 계산하는지
- **입력:** 이름 짝짓기, 이미지·HTML 우선순위, 이름 불일치 오류, 통제 데이터셋이 두 폴더로 그대로 돌아가는지
- **보고서:** 실제 실행 결과(시험 실행 1쌍)로 점수와 결함 목록(삭제된 "생년월일")이 보고서에 나오는지
- **split:** 준비한 응답으로 섹션 판독 합치기, 섹션 간 관계, 묶음별 대응, 재확인 묶음, 판정까지 이어지는지. 중계가 단계마다 한 번 멈추는지, 형식이 틀린 응답을 다시 묻는지
