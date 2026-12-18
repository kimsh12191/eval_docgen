# 지표 파이프라인

원본 문서와 생성 문서의 쌍마다 지표를 잽니다. 모델은 정해진 질문(호출)에만 답하고, 점수는 Python이 계산합니다. 세 지표가 같은 입력 폴더, 같은 명령, 같은 설정 파일을 씁니다.

| 지표 | 측정하는 것 | 설명 |
|---|---|---|
| M1 추출 스키마 | 업무 필드와 필드 사이 관계가 보존됐는가 | [m1_semantic/README.md](m1_semantic/README.md) |
| M2 Local | 표·키-값 영역 안의 라벨 위치와 셀 구획이 같은가 | [m2_local/README.md](m2_local/README.md) |
| M3 Global | 문서 전체에서 덩어리의 대략적 위치와 배치가 같은가 | [m3_global/README.md](m3_global/README.md) |

세 지표를 한 번에 돌리고 문서별 결과를 한 화면에서 보려면 [combined/README.md](combined/README.md)를 봅니다.

이 문서는 세 지표에 공통인 내용(준비, 설정, 입력, 실행, 진행 확인)을 다룹니다. 지표별 README에는 그 지표의 결과 읽는 법, 옵션, 단계, 점수 계산이 있습니다.

[여섯 항목의 실제 이미지 사례](../docs/index.html)와 [이전 M1 v6](../work/validation_v2/m1/report.html), [M2](../work/validation_v3/m2/report.html), [M3](../work/validation_v2/m3/report.html) 보고서는 저장소 전체에서 볼 수 있습니다.

## 1. 처음 실행하기

### 1) 준비

- Python 3.10 이상, Pillow
- 생성 문서가 HTML이면 Playwright와 Chromium (이미지만 쓰면 필요 없음)
- 모델 서버: 이미지 입력을 받는 OpenAI 호환 서버(vLLM 등)

명령은 모두 저장소 루트(이 `pipelines/` 폴더가 있는 곳)에서 실행합니다. `pipelines/` 밖의 파일은 읽지 않으므로 `pipelines/` 폴더만 옮겨도 됩니다.

### 2) 내 설정 파일 만들기 (처음 한 번)

```bash
cp pipelines/config.local.example.json pipelines/config.local.json
```

`config.local.json`은 기본값 파일 [config.json](config.json)과 같은 항목을 모두 가진 내 설정 파일입니다. 복사한 뒤 서버 주소와 모델 이름만 채우면 됩니다.

```json
  "openai_compatible": {
    "base_url": "http://<서버 주소>:<포트>/v1",
    "model": "<서버에 올린 모델 이름>",
    ...
```

- 예시 파일은 `backend`가 `openai_compatible`, 동시 요청 수(`run.max_concurrent_requests`)가 4이고, 나머지 값은 모두 `config.json`과 같습니다.
- 이미 `config.local.json`이 있으면 복사하지 마세요. 덮어쓰게 됩니다.
- 각 항목의 뜻은 2장의 전체 설정 목록에 있습니다.

### 3) 입력 폴더

원본 폴더와 생성 폴더를 하나씩 둡니다. 이름이 같은 문서끼리 한 쌍입니다.

```
src/                      gen/
  doc001.png                doc001.html   (또는 doc001.png)
  doc002/                   doc002/
    p01.png                   p01.png
    p02.png                   p02.png
```

- **원본:** 이미지(PNG, JPEG, WebP).
- **생성 문서:** 이미지 또는 HTML. 같은 이름으로 둘 다 있으면 이미지를 씁니다. HTML은 이미지가 없을 때만 Chromium으로 렌더합니다.
- **여러 페이지:** 문서를 폴더 하나로 두고 페이지를 그 안에 넣습니다. 페이지 순서는 파일 이름 순서이므로 `p01`, `p02`, … `p10`처럼 자릿수를 맞춥니다(`p10`이 `p2`보다 앞에 옵니다).
- **이름이 한쪽에만 있으면** 측정을 시작하기 전에 멈춥니다. `--ids`로 일부만 고를 때도 두 폴더의 이름은 모두 짝이 맞아야 합니다.
- **생성 모델이 여러 개면** `gen_modelA/`, `gen_modelB/`처럼 폴더를 나누고 따로 실행합니다.

### 4) 실행

```bash
python -m pipelines.<지표> run --config pipelines/config.local.json \
  --src-dir src/ --gen-dir gen/ --out work/run1
```

`<지표>`는 `m1_semantic`, `m2_local`, `m3_global` 중 하나입니다.

| 옵션 | 뜻 |
|---|---|
| `--config 파일` | 내 설정 파일. 빼면 기본값 파일만 쓰고, 기본 `backend`가 `subagent_relay`라 모델 서버를 부르지 않습니다 |
| `--src-dir`, `--gen-dir` | 원본 폴더, 생성 폴더 |
| `--out 폴더` | 결과 폴더. 모델이나 설정을 바꿀 때마다 새 폴더를 씁니다 |
| `--ids doc001,doc002` | 이 이름의 쌍만 실행 |
| `--ids-file 목록.txt` | 파일에 적힌 이름의 쌍만 실행(한 줄에 하나, `#`로 시작하는 줄은 무시) |
| `--backend 이름` | 설정의 `backend`를 이번 실행에서만 바꿈 |

- **처음에는 몇 쌍만** `--ids`나 `--ids-file`로 돌려 서버 연결과 응답 형식을 확인합니다.
- **오래 걸리는 실행:** `nohup python -m pipelines.<지표> run … > work/run1.log 2>&1 &`로 띄우고 로그를 봅니다.
- **끝나면** `<out>/report.html`이 만들어집니다. 실패한 쌍이 있으면 명령의 종료 코드가 1입니다.

#### 세 지표를 한 번에: `pipelines.combined`

```bash
python -m pipelines.combined run --config pipelines/config.local.json \
  --src-dir dataset_v3/src --gen-dir dataset_v3/gen --ids-file dataset_v3/subsets/smoke.txt \
  --truth dataset_v3/comparison.html --out work/combined_smoke
```

명령 한 번으로 M1, M2, M3를 동시에 평가하고(서버로 나가는 요청 수는 합쳐서 `run.max_concurrent_requests` 이하) 다음 파일을 만듭니다. 화면 읽는 법과 옵션 전체는 [combined/README.md](combined/README.md)에 있습니다.

| 경로 | 내용 |
|---|---|
| `<out>/m1/`, `<out>/m2/`, `<out>/m3/` | 지표별 결과 폴더. 단독 실행 결과와 구조가 같고, 각 폴더에 `report.html`이 있음 |
| `<out>/combined.html` | 통합 리포트. 문서마다 원본·생성 페이지 위에 세 지표의 결함 위치를 색으로 구분해 그리고, 점수·세부점수와 지표별 `report.html#문서ID` 링크를 둠 |
| `<out>/combined.json` | 실행한 지표 목록과 `--truth` 경로. `report`가 다시 읽음 |

- 옵션은 단독 실행과 같습니다. 여기에 `--metrics m1,m3`(실행할 지표와 순서, 기본은 셋 모두)와 `--truth`가 더해집니다.
- `--truth`에는 `comparison.html`을 그대로 넘깁니다. 정답 변경 위치를 함께 그리고, 세부점수마다 예상(하락·조건부·유지)과 측정 결함 수를 비교해 맞음, 놓침, 과잉을 표시합니다. 판정 규칙은 `common/validate.py`와 같습니다. 원본·생성 폴더와 같은 데이터셋의 정답을 넘겨야 합니다. ID만 맞춰 보므로 다른 데이터셋의 정답을 넘겨도 오류가 나지 않습니다.
- 지표 하나가 끝날 때마다 `combined.html`을 다시 만듭니다. 실행 중에 열 수 있고, 아직 돌지 않은 지표는 "대기"로 표시됩니다.
- 이어 실행은 단독 실행과 같습니다. 같은 명령을 다시 실행하면 결과가 있는 쌍은 건너뜁니다.
- `python -m pipelines.combined report --out <out>`는 리포트 네 개를 다시 만들고, `status --out <out>`은 지표별 진행 상황을 보여줍니다. 지표 하나만 다시 만들 때는 `python -m pipelines.m2_local report --out <out>/m2`처럼 단독 명령을 써도 됩니다.

### 5) 이어서 실행하기

중간에 끊기거나 실패한 쌍이 있으면 **같은 명령을 같은 `--out`으로 다시 실행**합니다.

- 결과 파일(`m1.json` 등)이 있는 쌍은 건너뜁니다.
- 실패한 쌍은 다시 측정하되, 이미 받은 응답은 다시 묻지 않습니다. 호출마다 응답을 파일로 남기기 때문입니다.
- 결과에 영향을 주는 설정(2장 표의 "결과 영향" 열)이 처음 실행과 다르면 "was run with different settings"라며 멈춥니다. 이때는 새 `--out`을 씁니다.
- 한 쌍의 입력 파일 목록(경로)이 처음 실행과 다르면 그 쌍은 오류가 됩니다. 같은 경로의 파일 내용이 바뀐 것은 알아채지 못하므로, 입력을 바꿨으면 새 `--out`을 씁니다.

## 2. 설정

### 설정 파일

| 파일 | 무엇인가 | 고치나 |
|---|---|---|
| [config.json](config.json) | 모든 설정의 기본값. 저장소에 들어 있음 | 고치지 않음. 기본값을 바꾸는 것은 모두에게 영향 |
| [config.local.example.json](config.local.example.json) | 내 설정 파일을 만들 때 복사하는 예시. `config.json` 전체에서 서버 항목만 채울 자리로 바꾼 것 | `config.json`에 항목을 더하거나 뺄 때 같이 고침(테스트가 확인) |
| `config.local.json` | 내 설정. `config.json`과 같은 항목을 모두 가짐. git이 무시하므로 서버 주소 등을 적어도 저장소에 올라가지 않음 | 여기를 고침. 실행할 때 `--config`로 지정 |

**내 설정 파일은 `config.json` 전체를 복사한 것입니다.** 실행할 때 쓰는 값이 모두 한 파일에 보이도록 하기 위해서입니다.

- 기본값 파일(`config.json`)에 새 항목이 생기거나 기본값이 바뀌면 내 `config.local.json`에도 직접 옮겨야 합니다. 예시 파일(`config.local.example.json`)은 테스트가 `config.json`과 항목 구성이 같은지 확인하므로 늘 최신입니다. 내 파일과 예시 파일을 비교해 빠진 항목을 채웁니다.
- 내 파일에서 빠진 항목은 `config.json`의 값을 씁니다. 그래서 오래된 파일도 실행은 되지만, 무엇이 기본값으로 채워졌는지는 `<out>/config.json`을 봐야 압니다.
- `config.json`에 없는 항목을 적으면(오타, 없어진 항목 포함) 실행 전에 "unknown config key"로 멈춥니다. 예: 없어진 `m1_semantic.mode`.
- 실제로 쓴 설정 전체는 `<out>/config.json`에 남습니다.

**읽는 순서:** `config.json`을 먼저 읽고, `--config` 파일의 값을 그 위에 덮어씁니다. 그다음 환경변수, 마지막으로 명령줄 `--backend`가 덮어씁니다. `extra_body`는 항목 단위가 아니라 통째로 바뀝니다.

### 전체 설정 목록

| 키 | 뜻 | 기본값 | 결과 영향 |
|---|---|---|---|
| `backend` | 모델을 부르는 방법. `openai_compatible`(vLLM 등 OpenAI 호환 서버), `anthropic_api`(Anthropic API, 환경변수 `ANTHROPIC_API_KEY` 필요), `subagent_relay`(서버 없이 Claude Code 에이전트가 요청 파일을 읽고 응답 파일을 씀) | `subagent_relay` | 있음 |
| `run.max_concurrent_requests` | 서버에 동시에 보낼 최대 요청 수. 여러 쌍, 한 단계의 여러 호출, 통합 실행의 세 지표가 모두 이 한도 하나를 함께 씀. 병렬로 처리할 일이 아무리 많아도 서버로 나가는 요청은 이 값을 넘지 않으므로, 1이면 모든 호출이 하나씩 나감. 명령을 프로세스 여러 개로 따로 띄우면 한도도 프로세스마다 따로 생김(3개 × 5 = 최대 15). 예전 이름 `run.concurrency`도 읽음 | 1 (DeepSeek 설정은 10) | 없음 |
| `openai_compatible.base_url` | 서버 주소. `/v1`까지 적음 | 비어 있음 | 있음 |
| `openai_compatible.model` | 서버에 올린 모델 이름 | 비어 있음 | 있음 |
| `openai_compatible.api_key_env` | API 키가 든 **환경변수의 이름**. 그 변수가 있으면 Bearer 토큰으로 보냄. 키 자체는 파일에 적지 않음 | `DOCGEN_VLLM_API_KEY` | 없음 |
| `openai_compatible.timeout_s` | 서버가 아무것도 보내지 않을 때 기다리는 최대 시간(초). 응답을 스트리밍으로 받으므로 대기열에서 기다리는 시간이나 조각 사이 간격에 걸리고, 답 전체 길이에는 걸리지 않음(그것은 `max_tokens`, `stop_on_repeat`, `max_thinking_tokens`가 막음) | 600 | 없음 |
| `openai_compatible.stop_on_repeat` | 사고나 답이 같은 문장을 되풀이하면(마지막 256자가 최근 5만 자 안에 10번 이상) 연결을 끊고 그 호출을 `max_tokens`에서 끊긴 것처럼 처리 | `true` | 있음 |
| `openai_compatible.max_thinking_tokens` | 사고가 이 토큰 수를 넘으면 연결을 끊고 `thinking_too_long`으로 다시 물음. 표현을 바꿔 가며 같은 확인을 되풀이하는 사고는 `stop_on_repeat`에 걸리지 않아 `max_tokens`까지 가므로 이것으로 막음. 0이면 끄기. 스트리밍 조각 수로 세므로 실제 토큰보다 늦게 걸릴 수는 있어도 일찍 걸리지는 않음 | 0 (DeepSeek 설정은 16000) | 있음 |
| `openai_compatible.extra_body` | 모든 요청에 그대로 덧붙일 파라미터. 사고 설정도 여기에 적음(아래) | `{}` | 있음 |
| `anthropic_api.model` | Anthropic 모델 이름 | `claude-sonnet-5-5` | 있음 |
| `generation.temperature`, `.seed` | 생성 옵션. `seed`는 openai_compatible에서만 보냄 | 0, 0 | 있음 |
| `generation.max_tokens` | 응답(사고 포함) 최대 토큰. 서버의 최대 길이는 입력 토큰 + 이 값보다 커야 함 | 16000 | 있음 |
| `generation.recovery` | 실패한 호출을 원인별로 어떻게 다시 물을지(아래 "실패한 호출 다시 묻기"). `extra_body`처럼 통째로 바뀜 | 아래 표 | 있음 |
| `render.viewport_width`, `.viewport_height`, `.device_scale_factor` | HTML을 렌더할 창 크기(px)와 배율 | 1240, 1754, 1 | 있음 |
| `render.full_page`, `.wait` | 페이지 전체를 찍을지, 어느 시점까지 기다릴지(Playwright `wait_until`) | `true`, `networkidle` | 있음 |
| `render.chromium_path` | 쓸 Chromium 실행 파일. 비우면 Playwright 기본 | 비어 있음 | 없음 |
| `m1_semantic.*`, `m2_local.*`, `m3_global.*` | 지표별 옵션. 각 지표 README의 구현 참고 부분에 설정별 설명이 있습니다 | | 있음 |

환경변수로도 몇 가지를 바꿀 수 있습니다. 설정 파일보다 우선합니다. 예전 이름인 `M1_*`도 읽습니다.

| 환경변수 | 바꾸는 설정 |
|---|---|
| `DOCGEN_VLLM_BASE_URL`, `DOCGEN_VLLM_MODEL` | `openai_compatible.base_url`, `.model` |
| `DOCGEN_ANTHROPIC_MODEL` | `anthropic_api.model` |
| `DOCGEN_CHROMIUM_PATH` | `render.chromium_path` |

### 실패한 호출 다시 묻기

호출 하나가 실패하면 쌍 전체가 평가 오류가 되고, 그 쌍은 점수 평균에서 빠집니다. 루프에 빠지기 쉬운 것은 길고 복잡한 문서이므로, 그대로 두면 어려운 문서만 빠져 점수가 좋게 나옵니다. 그래서 실패한 호출은 **실패 원인을 보고** 설정을 바꿔 다시 묻습니다. 다시 묻는 것은 실패한 그 호출 하나뿐이고, 다른 호출은 원래 설정 그대로입니다.

| 원인 | 판단 기준 | 다시 물을 때 바꾸는 것(기본값) | 이유 |
|---|---|---|---|
| `repeating` | 같은 문장을 되풀이해서 끊음(`stop_on_repeat`) | `temperature` 0.6 | temperature 0(greedy)에서 생긴 루프는 샘플링을 바꿔야 빠져나옴 |
| `thinking_too_long` | `max_tokens`에서 끊겼고 아직 사고 중(답이 비어 있거나 `</think>` 전), 또는 사고가 `max_thinking_tokens`를 넘어 끊음 | `temperature` 0.6 (DeepSeek 설정은 `reasoning_effort` low도. 이 서버는 low, high, xhigh, max, 1~100만 받고 medium은 HTTP 400으로 거부) | 사고가 끝없이 길어지는 것. 토큰을 늘려도 소용없고 사고를 줄여야 함 |
| `answer_too_long` | `max_tokens`에서 끊겼고 답을 쓰던 중 | `max_tokens` x2 | 답 자체가 긴 것(큰 표 등). temperature는 상관없음 |
| `bad_format` | 답이 JSON 형식·ID 검사에 걸림 | `temperature` 0.6 | temperature 0이면 같은 요청에 같은 답이 다시 옴 |
| `no_response` | `timeout_s` 동안 서버가 아무것도 안 보냄, 연결 끊김, HTTP 5xx·429 | 60초 기다린 뒤 같은 설정 | 서버 쪽 문제이므로 모델 설정은 그대로 |
| (다시 묻지 않음) | HTTP 4xx(예: 최대 길이 초과) | | 같은 요청은 또 거부됨. 이미지 크기 등 요청을 고쳐야 함 |

```json
"recovery": {
  "tries": 1,
  "repeating": {"temperature": 0.6},
  "thinking_too_long": {"temperature": 0.6},
  "answer_too_long": {"max_tokens_factor": 2},
  "bad_format": {"temperature": 0.6},
  "no_response": {"wait_s": 60}
}
```

- 원인마다 쓸 수 있는 항목은 `temperature`, `max_tokens_factor`(원래 값에 곱함), `extra_body`(원래 값에 항목 단위로 덮어씀), `wait_s`(다시 묻기 전에 기다릴 초)입니다. 원인을 `null`로 두면 그 원인은 다시 묻지 않습니다. `tries`가 0이면 아무것도 다시 묻지 않습니다.
- `tries`는 `bad_format`을 뺀 원인에 대해 호출 하나를 몇 번까지 다시 물을지입니다. 둘 이상이면 바꾼 설정이 쌓입니다. 예: 루프 때문에 0.6으로 다시 물었는데 답이 길어서 끊기면, 다음에는 0.6에 `max_tokens` x2로 묻습니다. `bad_format`은 지표별 `format_retries`번까지 다시 묻습니다.
- 처음 시도의 파일(`call_meta.json`, `reasoning.txt`, `response.truncated.txt`, `error.txt`, `response.partial.txt`)은 호출 폴더의 `attempt1/`로 옮기고, 무엇을 왜 바꿨는지를 `attempt1/retry.json`에 적습니다. 형식 검사에 걸린 답은 전처럼 `response.rejected1.txt`로 남습니다.
- 다시 물어서 받은 답의 `call_meta.json`에는 `"recovery": {"after": ["repeating"], "settings": {…}}`가 붙습니다. `calls.jsonl`에는 `"event": "retry"` 줄이 남습니다.
- 다시 물어도 실패하면 전처럼 쌍 전체가 평가 오류입니다. 이어서 실행하면 끊긴 호출은 다시 묻지 않고, 응답이 없던 호출은 마지막으로 바꾼 설정으로 한 번 더 묻습니다. 다시 묻는 도중에 실행이 멈췄다면, 이어서 실행할 때 바꾼 설정으로 이어서 묻습니다.
- `status`는 완료된 쌍을 "처음에 성공한 쌍"과 "다시 물어서 성공한 쌍"으로 나누고, 원인별로 다시 물은 횟수와 단계별 재시도 수를 보여 줍니다. 다시 물은 쌍을 빼고 점수를 다시 계산하면, 다시 묻기가 결과에 준 영향을 볼 수 있습니다.

### 사고 설정

사고를 켤지, 얼마나 할지는 `openai_compatible.extra_body`에 서버가 받는 형식대로 적습니다. 모든 지표, 모든 단계의 호출에 같은 값이 갑니다. 단계별로 다르게 보내지 않습니다.

- chat template 인자로 받는 서버(예: DeepSeek)의 예입니다.
  ```json
  "extra_body": {"chat_template_kwargs": {"enable_thinking": true, "reasoning_effort": "xhigh"}}
  ```
- 요청 최상위의 `reasoning_effort`로 받는 서버라면 `"extra_body": {"reasoning_effort": "high"}`처럼 적습니다.
- `openai_compatible`에서만 보냅니다. `anthropic_api`와 `subagent_relay`에는 보내지 않습니다.
- 보낸 값은 호출 폴더의 `call_meta.json`에 `extra_body`로 남습니다.
- 서버가 받지 않는 값이면 요청이 거부될 수 있습니다. 그때 로그에 서버가 돌려준 이유가 나옵니다(3장).

## 3. 실행 중에 보기

### 실행 로그

호출마다 시작과 끝, 쌍이 끝날 때마다 진행 수, 1분마다 돌고 있는 호출이 찍힙니다.

```
14:09:40 P0002 S_src_p1: done 48.2s, in 1566 out 2120 (reasoning 1800), finish stop
14:12:03 P0002: fail in 610s [3/15 pairs: done 2, pending 0, failed 1]
14:13:00 in flight 4: P0004 C_p1-S2 2m10s, … [3/15 pairs: …]
```

- `in`, `out`, `reasoning`은 입력·출력·사고 토큰, `finish`는 서버가 알려 준 종료 이유입니다.
- **`CUT AT MAX_TOKENS`:** 응답이 `generation.max_tokens`에서 끊겼습니다. 끊긴 응답은 그 호출 폴더의 `response.truncated.txt`에 남습니다. 사고 중이었는지 답을 쓰던 중이었는지에 따라 설정을 바꿔 다시 묻습니다(2장 "실패한 호출 다시 묻기").
- **`RETRY 1/1 after <원인>: <바꾼 설정>`:** 실패한 호출을 다시 묻습니다. 처음 시도는 그 호출 폴더의 `attempt1/`에 남습니다.
- **`STOPPED: REPEATING`:** 모델이 같은 문장을 되풀이해서(`stop_on_repeat`) 중간에 끊었습니다. `temperature` 0에 사고를 길게 시키면 잘 생깁니다. 무엇을 되풀이했는지는 `reasoning.txt`(다시 물었다면 `attempt1/reasoning.txt`)에서 봅니다. `temperature` 0.6으로 다시 묻습니다.
- **`STOPPED: THINKING CAP`:** 사고가 `max_thinking_tokens`를 넘어서 중간에 끊었습니다. `thinking_too_long`과 같은 설정으로 다시 묻습니다. 정상적인 호출까지 자주 걸리면 상한이 너무 낮은 것입니다. `status`의 단계별 평균 출력 토큰을 보고 올립니다.
- 다시 물어도 끊기면 그 호출은 실패로 처리되고, 이어서 실행해도 다시 묻지 않습니다. 이때는 설정을 고쳐 새 `--out`으로 돌립니다.
- **`ERROR HTTP 400 …`:** 서버가 요청을 거부했습니다. 오류는 세 줄로 찍힙니다.
  ```
  04:24:34 P0226 R_src_p1-R1: ERROR HTTP 400 after 0.0s: <서버가 적은 이유, 예: 최대 길이 초과>
  04:24:34 P0226 R_src_p1-R1:   sent p1-R1.png 1600x5200 px, 2.10 MB; prompt 6123 chars, max_tokens 16000, extra_body {"chat_template_kwargs": {"enable_thinking": true, "reasoning_effort": "xhigh"}}
  04:24:34 P0226 R_src_p1-R1:   details: <out>/P0226/R_src_p1-R1/error.txt
  ```
  그 호출 폴더의 `error.txt`에 서버 응답 본문 전체, 보낸 요청(모델, 주소, 이미지별 픽셀·용량, 요청 본문 크기, `max_tokens`, `extra_body`), traceback이 남습니다. 같은 내용이 `calls.jsonl`의 `"event": "error"` 줄에도 기록됩니다. 다시 돌려서 성공하면 그 호출의 `error.txt`는 지워집니다.
- **`ERROR no response …unreachable`:** 연결 오류나 제한 시간 초과(`timeout_s` 동안 서버가 아무것도 보내지 않음)입니다. 위와 같은 세 줄과 `error.txt`가 남고, 60초 뒤 같은 설정으로 다시 묻습니다. 실패 전까지 받은 사고와 답은 그 호출 폴더의 `response.partial.txt`에 남습니다. 호출이 끝나면(성공이든 끊김이든) 이 파일은 지워집니다.
- 호출 하나가 이렇게 실패하면 그 쌍 전체가 실패합니다. 쌍 폴더의 `error.txt` 첫 줄에 실패 이유가, 그 아래에 traceback이 남고, `status` 명령도 실패한 쌍마다 그 첫 줄을 보여 줍니다. 이어서 실행하면 실패한 호출부터 다시 보냅니다.

### `status` 명령

다른 터미널에서 언제든 현황을 볼 수 있습니다. 실행 중에도 됩니다.

```bash
python -m pipelines.<지표> status --out work/run1
```

쌍별 진행(완료·실패·진행 중), 돌고 있는 호출, 단계별 호출 수·평균 시간·평균 출력 토큰·끊긴 횟수·오류 수, 처리 속도와 대략 남은 시간을 보여 줍니다. openai_compatible이면 서버의 `/metrics`에서 처리 중 요청, 대기 요청, KV 캐시 사용률도 읽습니다(`--no-server`로 끔). 남은 시간은 첫 호출부터 계산하므로 이어서 실행한 뒤에는 실제보다 길게 나옵니다.

### 동시 요청 수 정하기

vLLM은 동시에 들어온 요청을 묶어 처리하므로, 서버가 하나여도 `run.max_concurrent_requests`를 올리면 처리량이 늘어납니다. 다만 요청마다 사고 토큰이 많으면 KV 캐시가 차서 요청이 대기열에 쌓입니다. `status`의 서버 줄에서 waiting이 계속 0보다 크거나 KV 캐시가 100% 근처면 값을 줄입니다. 결과에는 영향이 없으므로 이어서 실행할 때 바꿔도 됩니다.

### 결과 보기

`<out>/report.html`을 브라우저로 엽니다. 보고서만 다시 만들려면 다음을 실행합니다.

```bash
python -m pipelines.<지표> report --out work/run1
```

보고서의 항목과 쌍마다 남는 파일은 지표별 README에 있습니다. 모든 호출의 시작과 끝(시간, 토큰, 종료 이유)은 `<out>/calls.jsonl`에 쌓입니다.

## 4. 공통 동작

- **호출 폴더:** 모델 호출 하나마다 `<out>/<쌍>/<단계>/` 폴더가 생기고 다음 파일이 남습니다.
  - `request.md`: 요청(지시문과 이미지 경로). 모든 백엔드에서 씀. `subagent_relay`에서는 답을 쓸 파일 안내도 붙음
  - `response.txt`: 응답
  - `call_meta.json`: 모델, 생성 옵션, 보낸 `extra_body`, 토큰, 걸린 시간
  - `reasoning.txt`: 서버가 사고 내용을 따로 주면 남김. 끊긴 호출도 남김
  - `response.truncated.txt`: 끊긴 응답
  - `response.rejected<N>.txt`: 형식 검사에서 거부된 응답
- **형식 검사와 재질문:** 응답은 JSON 형식과 ID를 검사한 뒤에 씁니다. 검사에 걸리면 `format_retries`번까지 `generation.recovery.bad_format`의 설정(기본 `temperature` 0.6)으로 다시 묻습니다. temperature 0 그대로면 같은 답이 다시 오기 때문입니다. 끝내 쓸 수 없는 응답은 쌍 전체를 평가 오류로 만듭니다(점수 없음, 다시 실행). 판단 보류(unknown)는 없습니다: 문서 내용 때문에 판단할 수 없는 것은 결함으로 셉니다. 점수는 세 지표 모두 결함 수에서 나옵니다(`common/scoring.py`, 설정 `scoring.first_defect_score`). 자세한 규칙은 지표별 README에 있습니다.
- **사고 내용 제거:** 응답의 `<think>…</think>`는 JSON을 읽기 전에 지웁니다.
- **HTML 렌더:** 결과는 `<out>/<쌍>/rendered/`에 남습니다. 같은 HTML은 다시 렌더하지 않습니다.
- **이미지 전송:** 이미지는 파일 확장자에 맞는 형식(PNG, JPEG, WebP)으로 보냅니다.

## 5. 공통 코드 (`common/`)

| 파일 | 역할 |
|---|---|
| `cli.py` | 명령줄(`run`, `status`, `report`). 지표는 측정 함수, 결과 파일 이름, 보고서 함수만 넘김 |
| `config.py` | 설정 읽기(`config.json` + `--config` + 환경변수), 실행 설정 기록과 이어서 실행할 때의 비교 |
| `pairs.py` | 원본·생성 폴더를 이름으로 짝지어 쌍 목록으로 바꿈 |
| `render.py` | HTML 입력을 PNG로 렌더 |
| `runner.py` | 입력을 렌더한 뒤 쌍을 병렬로 측정하고, 이어서 실행할 수 있게 상태를 관리 |
| `adapter.py` | 모델 호출. 백엔드별 요청, 끊긴 응답 처리, 동시 요청 제한, 서버 오류 내용 기록 |
| `stages.py` | 단계 호출: 응답 검사, 형식 오류 시 재질문, 한 단계의 독립 호출을 병렬로 보냄 |
| `anchored.py` | 원본 목록을 기준으로 생성 페이지에서 위치를 찾는 응답의 검사와 취합. M1 섹션과 M3 덩어리에 씀 |
| `crops.py` | 페이지에서 영역(bbox)을 잘라 확대. M1 섹션과 M2 영역에 씀 |
| `progress.py` | 실행 로그 줄, 1분 간격 현황, `<out>/calls.jsonl` 기록, 호출 폴더 이름에서 단계 이름 얻기 |
| `status.py` | `status` 명령: 실행 폴더와 vLLM `/metrics` 요약 |
| `htmlkit.py` | 보고서 공통 스타일, 정렬·필터 스크립트, 이미지 표시 |

## 6. 테스트

```bash
python -m pytest -q pipelines
```

모델을 호출하지 않습니다. 지표별 검사 내용은 각 README의 "테스트"에 있습니다.
