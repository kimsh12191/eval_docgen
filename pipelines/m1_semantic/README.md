# M1 Semantic 파이프라인

생성 문서가 원본의 업무 필드와 필드 사이의 관계를 보존했는지 측정합니다. 측정하는 것은 다음 세 가지입니다.
- 필드가 빠지거나 생기지 않았는가 (A)
- 필드가 올바른 그룹과 역할에 붙어 있는가 (B schema)
- 실제 기록이 올바른 자리에 있는가 (B instance)

`skills/docgen-m1-semantic`과 같은 M1 v4.1 평가를, 모델 호출 단계를 고정해 실행합니다.

> **현재 상태:** 실험용입니다. 공식 M1 결과는 아직 스킬로 냅니다. 기본 방식(split)은 통제 데이터셋으로 검증하기 전이므로 점수를 운영 판단에 쓰지 마세요.

## 1. 사용 방법

저장소 루트에서 Python 3.10 이상으로 실행합니다. Pillow가 필요하고, 생성 문서가 HTML이면 Playwright(Chromium)도 필요합니다.

### 1) 설정 파일 (처음 한 번)

```bash
cp pipelines/config.internal.example.json pipelines/config.local.json
```

`pipelines/config.local.json`에서 vLLM 주소와 모델 이름을 채웁니다. 적은 키만 기본값([pipelines/config.json](../config.json))을 덮어씁니다.

```json
{
  "backend": "openai_compatible",
  "run": {"concurrency": 4},
  "openai_compatible": {
    "base_url": "http://<vllm-host>:<port>/v1",
    "model": "<served-model-name>",
    "extra_body": {"reasoning_effort": "high"}
  },
  "generation": {"max_tokens": 64000}
}
```

- **API 키:** 필요하면 설정 파일이 아니라 환경변수 `DOCGEN_VLLM_API_KEY`에 넣습니다.
- **`run.concurrency`:** 동시에 보내는 요청 수입니다. 결과에는 영향이 없습니다. 정하는 방법은 4)에 있습니다.
- **나머지 설정:** 전체 목록은 [pipelines/README.md](../README.md#설정-전체)에 있습니다.

### 2) 입력 폴더

원본 폴더와 생성 폴더를 하나씩 둡니다. 이름이 같은 문서끼리 짝입니다.

```
src/                      gen/
  doc001.png                doc001.html   (또는 doc001.png)
  doc002/                   doc002/
    p01.png                   p01.png
    p02.png                   p02.png
```

- **원본:** 이미지(PNG, JPEG, WebP)입니다.
- **생성 문서:** 이미지나 HTML입니다. 둘 다 있으면 이미지를 쓰고, HTML은 이미지가 없을 때만 렌더합니다.
- **여러 페이지:** 문서를 폴더로 둡니다. 파일 이름 순서가 페이지 순서입니다.
- **이름이 한쪽에만 있으면** 시작하기 전에 멈춥니다.
- **생성 모델이 여러 개면** `gen_modelA/`, `gen_modelB/`처럼 나눠 따로 실행합니다.

### 3) 실행

```bash
python -m pipelines.m1_semantic run --config pipelines/config.local.json \
  --src-dir src/ --gen-dir gen/ --out work/m1_run1
```

- **일부만 돌리기:** `--ids doc001,doc002` 또는 `--ids-file 목록.txt`(한 줄에 이름 하나)를 붙입니다.
- **처음 확인용:** 통제 데이터셋의 smoke 15쌍(조작 종류마다 1쌍)으로 연결과 응답을 먼저 확인합니다.
  ```bash
  python -m pipelines.m1_semantic run --config pipelines/config.local.json \
    --src-dir datasets/m1_controlled_v41/src --gen-dir datasets/m1_controlled_v41/gen \
    --ids-file datasets/m1_controlled_v41/subsets/smoke.txt --out work/m1_smoke
  ```
- **이어서 실행:** 중간에 끊겨도 같은 명령을 다시 실행하면 끝난 쌍은 건너뜁니다.
- **새 `--out`이 필요할 때:** 모델, 생성 옵션, 지표 옵션을 바꿨으면 새 폴더를 씁니다. 같은 폴더로 실행하면 설정이 다르다며 멈춥니다.
- **오래 걸리는 실행:** `nohup python -m pipelines.m1_semantic run … > work/m1_run1.log 2>&1 &`로 띄웁니다.

### 4) 진행 확인

실행 로그에는 호출마다 시작과 끝, 쌍이 끝날 때마다 진행 수, 1분마다 지금 돌고 있는 호출이 찍힙니다.

```
14:09:40 P0002 S_src: done 448.2s, in 1566 out 9120 (reasoning 8800), finish stop
14:12:03 P0002: fail in 610s [3/15 pairs: done 2, pending 0, failed 1]
14:13:00 in flight 4: P0004 R_src_S2 2m10s, … [3/15 pairs: …]
```

다른 터미널에서는 언제든 현황을 볼 수 있습니다.

```bash
python -m pipelines.m1_semantic status --out work/m1_run1
```

`status`는 다음을 보여 줍니다.
- 쌍별 진행
- 돌고 있는 호출
- 단계별 평균 시간과 출력 토큰, 토큰 한도에서 끊긴 횟수
- 처리 속도(출력 토큰/초)와 남은 시간
- vLLM 서버의 처리 중 요청, 대기 요청, KV 캐시 사용률

**동시 요청 수 조정:** 서버 줄에서 waiting이 계속 0보다 크거나 KV 캐시가 100% 근처면 `run.concurrency`를 줄입니다.

**`CUT AT MAX_TOKENS`가 찍히면** 그 호출은 토큰 한도에서 끊긴 것입니다. 끊긴 응답은 `<out>/<쌍>/<단계>/response.truncated.txt`에 남습니다. `reasoning_effort`를 낮추거나 `generation.max_tokens`를 올리고, 새 `--out`으로 다시 돌립니다.

### 5) 결과 보기

실행이 끝나면 `<out>/report.html`을 브라우저로 엽니다. 보고서만 다시 만들려면 `python -m pipelines.m1_semantic report --out work/m1_run1`을 실행합니다.

| 항목 | 뜻 |
|---|---|
| 판정 | `fail`: 확정된 결함이 있음 · `unknown`: 결함은 없지만 판단을 보류한 항목이 있음 · `pass`: 둘 다 없음 |
| A | 필드가 보존됐는가. 1이면 빠지거나 생긴 필드가 없음 |
| B schema | 필드가 올바른 그룹·역할에 붙어 있는가 |
| B instance | 실제 기록이 올바른 자리에 있는가 |
| null | 판단을 보류한 항목이 있어 점수를 내지 않음 |

쌍별 상세에는 확정 결함 목록(누락·추가된 필드와 관계, 위반 기록), 판단을 보류한 항목, 원본과 생성 이미지가 나옵니다. 쌍마다 남는 파일은 2-4에 있습니다.

### 6) M1 옵션 (`m1_semantic`)

| 키 | 뜻 | 기본값 |
|---|---|---|
| `mode` | `split`(섹션 단위로 나눠 호출) 또는 `whole`(문서 전체를 한 번에) | `split` |
| `verify_controls` | 재확인 때 함께 확인하는 일치 항목 수 | 3 |
| `verify_batch` | 재확인 호출 하나에 넣는 명제 수 (split) | 10 |
| `crop_margin`, `crop_min_width`, `crop_max_scale` | 섹션 crop의 여백(페이지 대비), 최소 폭(px), 최대 확대 배율 (split) | 0.02, 1600, 4 |
| `format_retries` | 형식이 틀린 응답을 다시 묻는 횟수 (split) | 1 |

## 2. 세부 동작

### 2-1. 단계 (split, 기본값)

문서 전체를 한 호출에 판독시키면 필드가 많은 문서에서 사고 토큰이 한도를 넘거나 호출이 매우 오래 걸립니다. 그래서 문서를 섹션으로 나눠 호출마다 일부만 보게 합니다.

| 단계 | 호출 폴더 | 하는 일 | 호출 하나가 보는 것 |
|---|---|---|---|
| S 섹션 나누기 | `S_src`, `S_gen` | 페이지를 목적별 섹션(bbox)으로 나눔. 원본 호출은 평가 범위도 정함 | 한 문서의 페이지. 출력은 섹션 목록뿐 |
| R 섹션 판독 | `R_src_<S>`, `R_gen_<S>` | 섹션 하나의 필드, 그룹, 섹션 안 관계, 기록을 판독 | 섹션 crop 한 장 |
| X 섹션 간 관계 | `X_src`, `X_gen` | 서로 다른 섹션에 걸친 관계만 적음 | 노드 라벨 목록과 페이지 |
| P 섹션 짝짓기 | `P_pair` | 같은 내용의 섹션끼리 묶음. 한쪽이 여러 섹션으로 나뉘었으면 함께 묶음 | 섹션 역할과 라벨 (텍스트만) |
| L 대응·감사 | `L_<원본 섹션>__<생성 섹션>` | 묶음 하나 안에서 필드 대응, 노드 대응표, 기록 점검 | 묶음 하나의 판독과 crop |
| V 재확인 | `V_verify_<k>` | 결함 후보와 일치 항목을 `verify_batch`개씩 새 호출로 참/거짓/모름 확인. 이전 점수는 주지 않음 | 명제 묶음 하나와 두 문서 페이지 |
| G 집계 | | 건수, 점수, 판정 계산 | Python |

- **섹션 판독 합치기:** `S2.f3`처럼 섹션 이름을 붙인 ID로 합칩니다. 그래서 집계는 whole 방식과 같습니다.
- **짝 없는 섹션:** 짝 없는 원본 섹션의 필드는 누락, 짝 없는 생성 섹션의 필드는 추가로 셉니다.
- **병렬 호출:** 같은 단계의 독립 호출은 병렬로 보냅니다. subagent 중계에서는 단계마다 한 번씩, 쌍 하나에 최대 5번 멈춥니다.
- **응답 실패 처리:** 형식이 틀린 응답은 `format_retries`번까지 다시 묻습니다.
  - S, R, X, P, L 중 하나라도 끝내 쓸 수 없으면 그 쌍은 오류(`error.txt`)로 끝납니다.
  - 재확인 묶음이 실패하면 그 묶음의 명제는 unknown으로 옮깁니다.
- **지시문:** 판독, 대응, 재확인 지시문은 스킬의 `references/v4_reader.md`, `v4_alignment.md`, `v4_spec.md` 원문을 잘라 씁니다. 지시문 버전은 `p2-<해시>`이고, 지시문이나 인용한 스킬 문서가 바뀌면 해시가 바뀝니다.

**whole 방식**(`mode: whole`, 지시문 `p1-2026-12-08`)은 1차 비교 실험에서 쓴 방식입니다. 원본 판독(R1), 생성 판독(R2), 대응(L), 재확인(V)을 문서 전체 단위로 한 번씩 호출합니다. split과 결과를 비교하려고 남겨 두었습니다.

### 2-2. 점수 계산 (`aggregate.py`)

- **A, B_schema:**
  - `raw = 2TP/(2TP+FP+FN)`
  - `score = min(raw, 0.95^(FP+FN))`
- **B_instance:**
  - `raw = valid/(valid+invalid)`
  - `score = min(raw, 0.95^invalid)`
  - B는 B_schema와 B_instance 중 작은 값입니다.
- **1:1 대응:** 한 노드가 두 번 짝지어지면 그 짝들은 결함으로 세지 않고 unknown으로 둡니다.
- **B_schema 엣지 비교:** 원본 엣지를 노드 대응표로 옮긴 뒤, 생성에 같은 종류의 관계가 대응 끝점 사이에 있으면 일치로 셉니다.
- **재확인 반영:** 결함 후보가 재확인에서 확인되지 않으면(반박 또는 모름) unknown으로 옮깁니다. 일치 항목이 반박되어도 unknown으로 옮깁니다.
- **null:** 한 성분에 unknown이나 모호한 대응이 하나라도 있으면 그 성분의 점수는 null입니다. unknown을 뺀 값은 `sens_raw`, `sens_score`로 남깁니다.
- **판정:** 확정된 결함(FP, FN, invalid)이 있으면 `fail`, 결함은 없고 null 성분이 있으면 `unknown`, 둘 다 아니면 `pass`입니다.

### 2-3. 알려진 한계

- **검증 전:** split은 판독 단위가 whole과 다르므로 결과가 다를 수 있습니다. 운영에 쓰기 전에 통제 데이터셋 336쌍에서 두 방식을 정답과 대조해야 합니다.
  - 대조 방법: [datasets/m1_controlled_v41](../../datasets/m1_controlled_v41/README.md)을 돌린 뒤 [experiments/EVALUATION/m1_controlled_validation](../../experiments/EVALUATION/m1_controlled_validation/README.md)의 도구를 씁니다.
- **섹션 짝짓기 오류:** 짝짓기가 틀리면 같은 내용이 누락과 추가로 잡힐 수 있습니다. 재확인이 두 문서 전체 페이지를 보므로 일부는 걸러집니다.
- **사고 토큰:** 내부망 모델은 출력이 작은 단계(섹션 나누기)에서도 사고 토큰을 한도까지 쓴 적이 있습니다. `reasoning_effort`를 조정해야 할 수 있습니다.

### 2-4. 쌍마다 남는 파일 (`<out>/<pair_id>/`)

| 파일 | 내용 |
|---|---|
| `m1.json` | 성분별 TP/FP/FN, valid/invalid/unknown, edit_ops, raw, score, status. 스킬 결과와 같은 키 |
| `trace.json` | 재확인 전 건수, 재확인 결과, 노드 대응표, 판독 크기, 섹션 목록, 섹션 짝, 버린 관계, 재확인 묶음 |
| `obs_src.json`, `obs_cand.json`, `align.json` | 집계에 들어간 판독과 대응 (섹션별 결과를 합친 것) |
| 단계 폴더 (`S_*`, `R_*`, `X_*`, `P_pair`, `L_*`, `V_verify_*`) | 요청(`request.md`), 응답(`response.txt`), 호출 조건과 토큰 사용량(`call_meta.json`). 끊긴 응답은 `response.truncated.txt` |
| `crops/` | 잘라낸 섹션 이미지 |
| `rendered/` | HTML 입력을 렌더한 PNG |

`<out>/calls.jsonl`에는 모든 호출의 시작과 끝(시간, 토큰, finish_reason)이 쌓입니다.

### 2-5. 코드 구성

입력 폴더, 모델 호출, 렌더, 쌍 순회, 명령줄은 공통 코드([pipelines/README.md](../README.md#공통-코드-common))를 씁니다.

| 파일 | 역할 |
|---|---|
| `__main__.py` | 명령줄 진입점 |
| `driver.py` | 쌍 하나의 단계 (split: S→R→X·P→L→V→G, whole: R1→R2→L→V→G) |
| `prompts.py` | 단계별 지시문 (스킬 원문 사용) |
| `checks.py` | split 단계 응답 검사 |
| `aggregate.py` | 점수 계산. 모델을 호출하지 않음 |
| `report.py` | `report.html` 작성 |
| `normalize.py` | 파이프라인과 스킬의 m1.json을 같은 비교 행으로 바꿈 |

### 2-6. 테스트

```bash
python -m pytest -q pipelines/m1_semantic
```

모델을 호출하지 않고 다음을 검사합니다.
- **집계:** 리포트 점수 20개를 재현하는지, 그리고 위 규칙대로 계산하는지
- **입력:** 이름 짝짓기, 이미지·HTML 우선순위, 이름 불일치 오류, 통제 데이터셋이 그대로 돌아가는지
- **보고서:** 시험 실행 1쌍의 점수와 결함 목록(삭제된 "생년월일")이 나오는지
- **split:** 준비한 응답으로 다음을 확인합니다.
  - 섹션 판독 합치기, 섹션 간 관계, 묶음별 대응, 재확인 묶음, 판정까지 이어지는지
  - 중계가 단계마다 한 번 멈추는지
  - 형식이 틀린 응답을 다시 묻는지
