# 지표 파이프라인

지표마다 모델이 하는 일을 정해진 호출로 나누고, 계산은 Python이 합니다. 모든 지표가 같은 입력, 같은 명령, 같은 모델 설정을 씁니다.

| 폴더 | 내용 |
|---|---|
| [m1_semantic/](m1_semantic/README.md) | M1 Semantic: 업무 필드와 관계 보존 |
| [m2_local/](m2_local/README.md) | M2 Local: 표·KV 영역의 국소 배치와 물리 셀 구획 보존 (실험용) |
| [m3_global/](m3_global/README.md) | M3 Global: 문서 전체에서 덩어리 위치와 상대 구성 보존 (실험용) |
| `common/` | 지표 공통 코드 |

## 공통 사용법

```bash
cp pipelines/config.internal.example.json pipelines/config.local.json   # 주소와 모델 이름 채우기
python -m pipelines.<지표> run --config pipelines/config.local.json --src-dir src/ --gen-dir gen/ --out work/run1
```

- 입력은 원본 폴더(`src`)와 생성 폴더(`gen`)이고, 이름이 같은 문서끼리 짝입니다. 규칙은 [M1 README의 입력 폴더 준비](m1_semantic/README.md#2-입력-폴더-준비)와 같습니다.
- `--ids`, `--ids-file`로 일부만 돌릴 수 있고, 같은 `--out`으로 다시 실행하면 끝난 쌍은 건너뜁니다.
- 결과는 `<out>/report.html`에서 봅니다. `python -m pipelines.<지표> report --out <out>`으로 보고서만 다시 만듭니다.

## 설정 (`config.json`)

설정은 [config.json](config.json) 한 곳에 모여 있습니다. `--config 파일`을 주면 그 파일에 적은 키만 덮어씁니다. 키 이름을 틀리면 실행 전에 멈춥니다.

| 키 | 뜻 | 기본값 |
|---|---|---|
| `backend` | `openai_compatible`(내부망 vLLM 등), `anthropic_api`, `subagent_relay` | `subagent_relay` |
| `run.concurrency` | 동시에 보내는 모델 요청 수. 여러 쌍과 한 단계의 독립 호출을 함께 병렬로 처리하고, 동시에 처리 중인 요청 수가 이 값을 넘지 않습니다. 결과에는 영향이 없습니다. vLLM 서버 여유에 맞춥니다 | 1 |
| `openai_compatible.base_url`, `.model` | vLLM 주소(…/v1)와 모델 이름 | 비어 있음 |
| `openai_compatible.api_key_env` | API 키를 담은 **환경변수 이름**. 그 변수가 있으면 Bearer 토큰으로 보냄 | `DOCGEN_VLLM_API_KEY` |
| `openai_compatible.timeout_s` | 호출 하나의 제한 시간(초) | 600 |
| `openai_compatible.extra_body` | 요청에 그대로 덧붙일 파라미터. 예: `{"reasoning_effort": "xhigh"}` | `{}` |
| `anthropic_api.model` | Anthropic 모델 | `claude-sonnet-5-5` |
| `generation.temperature`, `.seed`, `.max_tokens` | 생성 옵션 | 0, 0, 16000 |
| `render.*` | HTML 렌더 폭·높이·배율, 브라우저 경로(`chromium_path`) | 폭 1240 |
| `m1_semantic.*` | M1 옵션: 실행 방식(`mode`), 재확인 묶음 크기 등. [M1 README](m1_semantic/README.md#1-모델-설정) | `mode: split` |
| `m2_local.*` | M2 옵션: crop 크기, 라벨 허용 오차, 재확인 호출 하나의 명제 수(`verify_batch`) 등 | `verify_batch: 10` |
| `m3_global.format_retries` | M3에서 형식이 틀린 응답을 다시 묻는 횟수 | 1 |

- **우선순위:** 명령줄 `--backend` > 환경변수 > `--config` 파일 > `config.json`. 환경변수는 `DOCGEN_VLLM_BASE_URL`, `DOCGEN_VLLM_MODEL`, `DOCGEN_ANTHROPIC_MODEL`, `DOCGEN_CHROMIUM_PATH`이고, 예전 `M1_*` 이름도 읽습니다.
- **추론 모델:** 응답의 `<think>…</think>` 부분은 JSON을 읽기 전에 지웁니다.
- **진행 상황:** 모델 호출마다 시작과 끝에 한 줄씩 찍습니다. 끝 줄에는 쌍, 단계, 걸린 시간, 입력·출력·사고 토큰, `finish_reason`이 나옵니다. 쌍이 끝날 때마다 `[완료 수/전체 쌍]`을 찍고, 실행 중에는 1분마다 지금 돌고 있는 호출과 경과 시간을 찍습니다. 같은 기록은 `<out>/calls.jsonl`에 쌓입니다. 오래 돌릴 때는 `nohup … > run.log &`로 띄우고 `tail -f run.log`로 봅니다.
- **현황 보기:** 다른 터미널에서 `python -m pipelines.<지표> status --out <out>`을 실행하면 다음을 보여 줍니다. 실행 중에도, 끝난 뒤에도 됩니다.
  - 쌍별 진행(완료, 오류, 진행 중과 마지막 단계)
  - 돌고 있는 호출과 경과 시간
  - 단계별 호출 수, 평균 시간, 평균 출력 토큰, 끊긴 호출 수
  - 전체 처리 속도(출력 토큰/초)와 대략 남은 시간
  - 내부망 vLLM이면 서버 `/metrics`의 처리 중 요청, 대기 요청, KV 캐시 사용률
- **동시 요청 수 정하기:** vLLM은 동시에 들어온 요청을 묶어 처리하므로 서버가 하나여도 `run.concurrency`를 올리면 처리량이 늘어납니다. 다만 요청마다 사고 토큰이 많으면 KV 캐시가 차서 요청이 대기열에 쌓입니다. `status`에서 waiting이 계속 0보다 크거나 KV 캐시가 100% 근처면 동시 요청 수를 줄입니다. 1과 4로 같은 쌍을 돌려 tok/s를 비교하면 확실합니다.
- **토큰 한도에 걸린 응답:** `max_tokens`를 다 써서 끊긴 응답(`finish_reason` `length`)은 `response.truncated.txt`로 따로 두고 그 호출을 실패로 처리합니다. 같은 요청은 다시 보내도 또 끊기므로, 이어서 실행할 때도 다시 묻지 않습니다. 호출마다 `call_meta.json`에 토큰 사용량(`usage`), `finish_reason`, 걸린 시간(`elapsed_s`)이 남습니다.
- **API 키는 설정 파일에 넣지 않습니다.** 파일에는 환경변수 이름만 적습니다. `pipelines/config.local.json`은 git이 무시합니다.
- **실행에 쓴 설정은 `<out>/config.json`에 남습니다.** 같은 `--out`으로 이어서 돌릴 때 결과에 영향을 주는 설정(모델, 생성 옵션, 렌더, 지표 옵션)이 바뀌었으면 멈춥니다. 제한 시간, 키 변수 이름, 브라우저 경로는 바뀌어도 됩니다.

## 공통 코드 (`common/`)

| 파일 | 역할 |
|---|---|
| `cli.py` | 명령줄(`run`, `report`). 지표는 측정 함수, 결과 파일 이름, 보고서 함수만 넘김 |
| `config.py` | 설정 읽기(`config.json` + `--config` + 환경변수), 실행 설정 기록 |
| `pairs.py` | 원본·생성 폴더를 이름으로 짝지어 쌍 목록으로 바꿈 |
| `render.py` | HTML 입력을 PNG로 렌더 |
| `runner.py` | 입력을 렌더한 뒤 쌍을 병렬로 측정하고, 이어서 실행할 수 있게 상태를 관리 |
| `adapter.py` | 모델 호출. 백엔드 교체는 이 파일만 고칩니다. 끊긴 응답 처리, 사용량 기록, 동시 요청 제한 |
| `progress.py` | 진행 상황 줄 출력과 `<out>/calls.jsonl` 호출 기록 |
| `stages.py` | 단계 호출: 응답 검사, 형식 오류 시 재질문, 한 단계의 독립 호출을 병렬로 보냄 |
| `crops.py` | 페이지에서 영역(bbox)을 잘라 확대. M1 섹션과 M2 영역에 씀 |
| `htmlkit.py` | 보고서 공통 스타일, 정렬·필터 스크립트, 이미지 표시 |

## 테스트

```bash
python -m pytest -q pipelines
```
