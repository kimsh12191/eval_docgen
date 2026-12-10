# 지표 파이프라인

지표마다 모델이 하는 일을 정해진 호출로 나누고, 점수 계산은 Python이 합니다. 모든 지표가 같은 입력 폴더, 같은 명령, 같은 모델 설정을 씁니다.

| 지표 | 측정하는 것 |
|---|---|
| [M1 Semantic](m1_semantic/README.md) | 업무 필드와 필드 사이 관계가 보존됐는가 |
| [M2 Local](m2_local/README.md) | 표·KV 영역 안의 라벨 위치와 물리 셀 구획이 같은가 |
| [M3 Global](m3_global/README.md) | 문서 전체에서 덩어리의 대략적 위치와 상대 구성이 같은가 |

## 1. 사용 방법

각 지표의 README 1장에 실행에 필요한 내용(설정, 입력 폴더, 실행, 진행 확인, 결과 보기, 옵션)이 모두 있습니다. 명령은 지표 이름만 다릅니다.

```bash
cp pipelines/config.internal.example.json pipelines/config.local.json     # 처음 한 번: vLLM 주소와 모델 이름 채우기
python -m pipelines.<지표> run --config pipelines/config.local.json --src-dir src/ --gen-dir gen/ --out work/run1
python -m pipelines.<지표> status --out work/run1     # 진행 현황 (실행 중에도 됨)
python -m pipelines.<지표> report --out work/run1     # report.html 다시 만들기
```

`<지표>`는 `m1_semantic`, `m2_local`, `m3_global` 중 하나입니다.

## 2. 세부 동작

### 설정 전체

설정은 [config.json](config.json) 한 곳에 모여 있습니다. `--config 파일`을 주면 그 파일에 적은 키만 덮어씁니다. 키 이름을 틀리면 실행 전에 멈춥니다.

| 키 | 뜻 | 기본값 |
|---|---|---|
| `backend` | `openai_compatible`(내부망 vLLM 등), `anthropic_api`, `subagent_relay`(API 없이 에이전트가 중계) | `subagent_relay` |
| `run.concurrency` | 동시에 보내는 모델 요청 수. 여러 쌍과 한 단계의 독립 호출을 함께 병렬로 처리하며, 동시에 처리 중인 요청은 이 값을 넘지 않음. 결과에는 영향 없음 | 1 |
| `openai_compatible.base_url`, `.model` | vLLM 주소(…/v1)와 모델 이름. 이미지 입력을 받는 모델이어야 함 | 비어 있음 |
| `openai_compatible.api_key_env` | API 키를 담은 **환경변수 이름**. 그 변수가 있으면 Bearer 토큰으로 보냄 | `DOCGEN_VLLM_API_KEY` |
| `openai_compatible.timeout_s` | 호출 하나의 제한 시간(초) | 600 |
| `openai_compatible.extra_body` | 요청에 그대로 덧붙일 파라미터. 예: `{"reasoning_effort": "high"}` | `{}` |
| `anthropic_api.model` | Anthropic 모델. `ANTHROPIC_API_KEY` 필요 | `claude-sonnet-5-5` |
| `generation.temperature`, `.seed`, `.max_tokens` | 생성 옵션 | 0, 0, 16000 |
| `render.*` | HTML 렌더 폭·높이·배율, 브라우저 경로(`chromium_path`) | 폭 1240 |
| `m1_semantic.*`, `m2_local.*`, `m3_global.*` | 지표별 옵션. 각 README의 1-6) 참고 | |
| `<지표>.effort` | 단계별 사고 강도. 호출 폴더 이름의 단계(`S_src`, `C`, `V_verify` 등)마다 `low` 또는 `high`. openai_compatible에서 `reasoning_effort`로 보내며 `extra_body`의 값보다 우선함. 표에 없는 단계는 `extra_body` 값을 씀. `--config`로 주면 표 전체를 바꿈 | 목록·찾기 호출 low, 판독·판단 호출 high |

- **우선순위:** 명령줄 `--backend` > 환경변수 > `--config` 파일 > `config.json` 순입니다.
  - 환경변수: `DOCGEN_VLLM_BASE_URL`, `DOCGEN_VLLM_MODEL`, `DOCGEN_ANTHROPIC_MODEL`, `DOCGEN_CHROMIUM_PATH`
  - 예전 이름인 `M1_*`도 읽습니다.
- **API 키는 설정 파일에 넣지 않습니다.** 파일에는 환경변수 이름만 적습니다. `pipelines/config.local.json`은 git이 무시합니다.
- **실행에 쓴 설정은 `<out>/config.json`에 남습니다.** 같은 `--out`으로 이어서 돌릴 때 결과에 영향을 주는 설정이 바뀌었으면 멈춥니다.
  - 결과에 영향을 주는 설정: 모델, 생성 옵션, 렌더, 지표 옵션
  - 바뀌어도 되는 설정: 제한 시간, 키 변수 이름, 브라우저 경로, 동시 요청 수

### 공통 동작

- **입력:** 원본 폴더와 생성 폴더에서 이름이 같은 문서끼리 짝입니다.
  - 문서 하나는 파일 하나이거나, 여러 페이지면 폴더 하나입니다.
  - 생성 문서에 이미지가 없을 때만 HTML을 headless Chromium으로 렌더합니다. 렌더 결과는 `<out>/<쌍>/rendered/`에 남습니다.
- **이어서 실행:** 결과 파일이 있는 쌍은 건너뜁니다. 호출마다 응답을 파일로 남기므로, 끊긴 쌍도 이미 받은 응답은 다시 묻지 않습니다.
- **추론 모델:** 응답의 `<think>…</think>` 부분은 JSON을 읽기 전에 지웁니다. vLLM이 사고를 `reasoning_content`로 따로 주면 답은 `content`만 쓰고, 사고 내용은 그 호출 폴더의 `reasoning.txt`에 남깁니다(끊긴 호출도). 사고가 끝나지 않는 원인을 볼 때 씁니다.
- **토큰 한도:** `max_tokens`를 다 써서 끊긴 응답(`finish_reason` `length`)은 `response.truncated.txt`로 따로 두고 그 호출을 실패로 처리합니다. 같은 요청은 다시 보내도 또 끊기므로, 이어서 실행할 때도 다시 묻지 않습니다.
- **진행 기록:** 모델 호출마다 실행 로그에 시작과 끝을 찍습니다. 끝 줄에는 걸린 시간, 입력·출력·사고 토큰, `finish_reason`이 나옵니다. 1분마다 돌고 있는 호출도 찍습니다.
  - 같은 내용은 `<out>/calls.jsonl`에 쌓입니다.
  - 호출마다 `call_meta.json`에도 사용량과 시간이 남습니다.
- **동시 요청 수:** vLLM은 동시에 들어온 요청을 묶어 처리하므로, 서버가 하나여도 `run.concurrency`를 올리면 처리량이 늘어납니다. 다만 요청마다 사고 토큰이 많으면 KV 캐시가 차서 요청이 대기열에 쌓입니다. `status`의 서버 줄에서 waiting과 KV 캐시 사용률을 보고 정합니다.

### 공통 코드 (`common/`)

| 파일 | 역할 |
|---|---|
| `cli.py` | 명령줄(`run`, `status`, `report`). 지표는 측정 함수, 결과 파일 이름, 보고서 함수만 넘김 |
| `config.py` | 설정 읽기(`config.json` + `--config` + 환경변수), 실행 설정 기록 |
| `pairs.py` | 원본·생성 폴더를 이름으로 짝지어 쌍 목록으로 바꿈 |
| `render.py` | HTML 입력을 PNG로 렌더 |
| `runner.py` | 입력을 렌더한 뒤 쌍을 병렬로 측정하고, 이어서 실행할 수 있게 상태를 관리 |
| `adapter.py` | 모델 호출. 백엔드 교체는 이 파일만 고침. 끊긴 응답 처리, 동시 요청 제한 |
| `stages.py` | 단계 호출: 응답 검사, 형식 오류 시 재질문, 한 단계의 독립 호출을 병렬로 보냄 |
| `progress.py` | 실행 로그 줄, 1분 간격 현황, `<out>/calls.jsonl` 기록 |
| `status.py` | `status` 명령: 실행 폴더와 vLLM `/metrics` 요약 |
| `crops.py` | 페이지에서 영역(bbox)을 잘라 확대. M1 섹션과 M2 영역에 씀 |
| `htmlkit.py` | 보고서 공통 스타일, 정렬·필터 스크립트, 이미지 표시 |

### 테스트

```bash
python -m pytest -q pipelines
```

모델을 호출하지 않습니다. 지표별 검사 내용은 각 README의 2-6에 있습니다.
