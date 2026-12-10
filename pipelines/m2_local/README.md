# M2 Local 파이프라인

표와 키-값(KV) 영역 안의 국소 구조가 원본과 같은지 측정합니다. 측정하는 것은 두 가지입니다.
- 영역 안에서 같은 라벨이 같은 자리에 있는가 (A)
- 물리 셀 구획(행·열, 병합 셀)이 같은가 (B)

`skills/docgen-m2-local`의 M2 평가를, 모델 호출 단계를 고정해 실행합니다.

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
python -m pipelines.m2_local run --config pipelines/config.local.json \
  --src-dir src/ --gen-dir gen/ --out work/m2_run1
```

- **일부만 돌리기:** `--ids doc001,doc002` 또는 `--ids-file 목록.txt`(한 줄에 이름 하나)를 붙입니다. 처음에는 몇 쌍으로 연결과 응답을 확인합니다.
- **이어서 실행:** 중간에 끊겨도 같은 명령을 다시 실행하면 끝난 쌍은 건너뜁니다.
- **새 `--out`이 필요할 때:** 모델, 생성 옵션, 지표 옵션을 바꿨으면 새 폴더를 씁니다. 같은 폴더로 실행하면 설정이 다르다며 멈춥니다.
- **오래 걸리는 실행:** `nohup python -m pipelines.m2_local run … > work/m2_run1.log 2>&1 &`로 띄웁니다.

### 4) 진행 확인

실행 로그에는 호출마다 시작과 끝, 쌍이 끝날 때마다 진행 수, 1분마다 지금 돌고 있는 호출이 찍힙니다.

```
14:09:40 P0002 R_src_R3: done 95.2s, in 2210 out 4120 (reasoning 3500), finish stop
14:12:03 P0002: scored in 610s [3/15 pairs: done 3, pending 0, failed 0]
14:13:00 in flight 4: P0004 A_R1__R2 2m10s, … [3/15 pairs: …]
```

다른 터미널에서는 언제든 현황을 볼 수 있습니다.

```bash
python -m pipelines.m2_local status --out work/m2_run1
```

`status`는 다음을 보여 줍니다.
- 쌍별 진행
- 돌고 있는 호출
- 단계별 평균 시간과 출력 토큰, 토큰 한도에서 끊긴 횟수
- 처리 속도와 남은 시간
- vLLM 서버의 처리 중 요청, 대기 요청, KV 캐시 사용률

**동시 요청 수 조정:** waiting이 계속 0보다 크거나 KV 캐시가 100% 근처면 `run.concurrency`를 줄입니다.

**`CUT AT MAX_TOKENS`가 찍히면** 그 호출은 토큰 한도에서 끊긴 것입니다. 끊긴 응답은 `response.truncated.txt`로 남습니다. 끊긴 호출이 영역 판독이나 영역 안 대응이면 그 영역만 판독 불가(null)가 되고, 레이아웃 판독이면 쌍 전체가 오류가 됩니다.

### 5) 결과 보기

실행이 끝나면 `<out>/report.html`을 브라우저로 엽니다. 보고서만 다시 만들려면 `python -m pipelines.m2_local report --out work/m2_run1`을 실행합니다.

| 항목 | 뜻 |
|---|---|
| 상태 | `scored`: 모든 원본 영역을 계산함 · `unknown`: 계산하지 못한 영역이 있음(coverage < 1) · `no_regions`: 표·KV 영역이 없음 |
| A | 영역 안 라벨 위치가 같은가. 원본 영역별 점수를 라벨 수로 가중 평균 |
| B | 물리 셀 구획이 같은가. 원본 영역별 점수를 셀 수로 가중 평균 |
| coverage | 점수를 낸 영역의 가중치 비율. 1보다 작으면 판독하지 못했거나 판단을 보류한 영역이 있음 |
| 최저 영역 | 점수가 가장 낮은 원본 영역 |

쌍별 상세에는 영역마다 A와 B, 상태, 분할·병합 이벤트가 나오고, 원본과 생성 영역 crop이 나란히 나옵니다. 쌍마다 남는 파일은 2-4에 있습니다.

### 6) M2 옵션 (`m2_local`)

| 키 | 뜻 | 기본값 |
|---|---|---|
| `crop_margin`, `crop_min_width`, `crop_max_scale` | 영역 crop의 여백(페이지 대비), 최소 폭(px), 최대 확대 배율 | 0.03, 1600, 4 |
| `label_tolerance` | 라벨 위치가 영역 틀 밖으로 이만큼(crop 기준 0–1000)까지 나가면 틀 위로 옮기고, 더 나가면 버림 | 30 |
| `verify_events` | 분할·병합 이벤트를 재확인할지 | true |
| `verify_batch` | 재확인 호출 하나에 넣는 명제 수 | 10 |
| `format_retries` | 형식이 틀린 응답을 다시 묻는 횟수 | 1 |
| `effort` | 단계별 사고 강도(`low`/`high`). 레이아웃(`L_src`, `L_gen`)과 영역 짝짓기(`P_pair`)는 low, 영역 판독(`R_src`, `R_gen`), 영역 안 대응(`A`), 재확인(`V`)은 high | 왼쪽 배정 |

## 2. 세부 동작

### 2-1. 단계

| 단계 | 호출 폴더 | 하는 일 | 호출 하나가 보는 것 |
|---|---|---|---|
| 레이아웃 판독 | `L_src`, `L_gen` | 표·KV 영역의 위치(bbox, 페이지 기준 0–1000)와 역할 | 한 문서의 페이지 |
| 영역 판독 | `R_src_<id>`, `R_gen_<id>` | 라벨 위치와 물리 격자(crop 기준 0–1000), 영역이 잘렸는지 | 영역 crop 한 장 |
| 영역 짝짓기 | `P_pair` | 두 문서의 영역을 의미 역할로 짝지음. 위치 유사도로 고르지 않음 | 영역 목록 텍스트(역할, 라벨, 격자 모양, 위치). 이미지 없음 |
| 영역 안 대응 | `A_<원본>__<생성>` | 라벨 짝과 같은 구분선 짝(근거 포함)을 적음 | 두 영역의 crop과 판독 |
| 재확인 | `V_<영역>_<k>` | 계산에서 나온 분할·병합 이벤트를 새 호출에서 참/거짓/모름으로 확인 | 한 영역의 crop 두 장과 명제 `verify_batch`개 |
| 계산 | | 영역별 A·B와 문서 점수 | Python |

- **병렬 호출:** 같은 단계의 독립 호출(영역 판독, 영역 안 대응, 재확인)은 병렬로 보냅니다. subagent 중계에서는 단계마다 한 번씩 멈춥니다.
- **응답 실패 처리:** 형식이 틀린 응답은 `format_retries`번까지 다시 묻습니다.
  - 레이아웃 판독이나 영역 짝짓기가 끝내 실패하면 쌍 전체가 오류입니다.
  - 영역 판독이나 대응이 실패하면 그 영역만 판독 불가(`not_read`, null)가 됩니다.
  - 잘못 읽은 격자는 그 격자만 판독 불가(`unknown`)로 둡니다.
- **구분선 짝:** 모델은 "원본 몇 번 경계와 생성 몇 번 경계가 같은 구분선"이라는 짝만 적고, 공통 격자는 코드(`lattice.py`)가 만듭니다.
  - 양 끝 경계는 반드시 짝이어야 하고, 짝이 교차하면 B는 null입니다.
  - 짝 없는 경계는 정규화 위치 순서로 끼워 넣습니다.
  - 연구 데이터에서 축 대응이 있는 76건을 이 방식으로 다시 만들어도 B가 모두 같습니다.

### 2-2. 점수 계산

**영역 점수** (`calc.py`, 연구 JavaScript 엔진을 옮김. 값이 같음)

| 성분 | 지표 ID | 계산 |
|---|---|---|
| A | `M2_local_ab_v1` | 영역 틀 기준으로 정규화한 라벨 위치에서 세 점수의 최솟값: 노드 점수(1 − 체비쇼프 거리), 모든 라벨 쌍의 상대 벡터 점수, 관계 엣지 점수 |
| B | `M2_B_aligned_detail_v1` | 공통 격자 위 셀 F1과 인접 F1 중 최솟값. geometry, 분할·병합, 부분 구분선, T자 교차는 따로 보고 |

- **A의 라벨 위치:** 짝지은 라벨만 씁니다. 짝 없는 라벨은 coverage만 낮춥니다. 필드가 빠진 것은 M1이 봅니다.
- **영역이 crop 가장자리에서 잘린 경우:** A와 B 모두 `partial`(null)입니다.
- **축 대응이 없거나 근거가 빈 경우:** B는 `axis_correspondence_unresolved`(null)입니다.
- **한쪽만 격자인 경우:** B는 `representation_changed`(0)입니다.
- **재확인:** 분할·병합 이벤트 중 하나라도 참으로 확인되지 않거나 그 호출이 실패하면, 그 영역 B는 `unverified`(null)입니다.

**문서 점수** (`score.py`)

- **가중 평균:** 원본 영역별 점수를 가중 평균합니다. 가중치는 A가 그 영역의 라벨 수, B가 셀 수입니다.
- **짝 없는 원본 영역:** 0점입니다(없어진 영역).
- **점수가 null인 영역:** 평균에서 빠지고 coverage(점수를 낸 가중치 / 전체 가중치)를 낮춥니다.
- **최저 영역:** 점수가 가장 낮은 영역도 함께 냅니다.
- **상태:** 빠진 것이나 읽지 못한 것이 있으면 `unknown`, 아니면 `scored`입니다.

### 2-3. 알려진 한계

- **판독 신뢰도:** 모델이 적는 라벨 위치와 격자의 정확도는 검증하지 않았습니다.
- **사고 토큰:** 출력이 작은 단계에서도 사고 토큰을 한도까지 쓰는 경우가 있습니다. `reasoning_effort`를 조정해야 할 수 있습니다.

### 2-4. 쌍마다 남는 파일 (`<out>/<pair_id>/`)

| 파일 | 내용 |
|---|---|
| `m2.json` | 문서 A·B(점수, coverage, 최저 영역), 영역별 A·B와 가중치, 짝 없는 영역, 제외된 영역, 상태 |
| `trace.json` | 레이아웃, 영역 판독, 짝짓기, 영역 안 대응, 재확인 명제와 답, 재확인 호출, crop 경로 |
| 단계 폴더 (`L_*`, `R_*`, `P_pair`, `A_*`, `V_*`) | 요청, 응답, 호출 조건과 토큰 사용량(`call_meta.json`). 끊긴 응답은 `response.truncated.txt` |
| `crops/` | 잘라낸 영역 이미지 |
| `rendered/` | HTML 입력을 렌더한 PNG |

`<out>/calls.jsonl`에는 모든 호출의 시작과 끝이 쌓입니다.

### 2-5. 코드 구성

입력 폴더, 모델 호출, 렌더, 쌍 순회, 명령줄은 공통 코드([pipelines/README.md](../README.md#공통-코드-common))를 씁니다.

| 파일 | 역할 |
|---|---|
| `__main__.py` | 명령줄 진입점 |
| `driver.py` | 쌍 하나의 단계 |
| `templates/*.md`, `prompts.py` | 단계별 지시문. 고치면 결과의 `prompt_version`이 바뀜 |
| `checks.py` | 응답 형식 검사 |
| `lattice.py` | 구분선 짝을 공통 격자로 바꿈 |
| `calc.py` | 영역 A·B 계산기 |
| `score.py` | 라벨 위치 보정, 재확인 명제, 문서 점수 |
| `report.py` | `report.html` 작성 |

### 2-6. 테스트

```bash
python -m pytest -q pipelines/m2_local
```

- **계산기:** 연구 실행이 저장한 입력과 결과(`experiments/EVALUATION/m2_gpt_v4`)를 다시 계산해 같은지 봅니다(허용 오차 1e-12).
  - A 39건: 실제 영역, 구성 fixture, 생성본
  - B 81건: 통제 조작 25, 생성본 24, 구조 조작 31, 규칙 격자 1
- **지시문·응답 검사:** 빈칸이 남지 않는지, 잘못된 답을 거르는지, 구분선 짝을 격자로 바꾸는지
- **드라이버:** 준비한 응답으로 다음을 확인합니다.
  - 분할 이벤트 확인과 미확인
  - 중계가 단계마다 멈추는지
  - 형식 오류를 다시 묻는지
  - 짝짓기에 이미지가 없는지
  - 재확인이 영역 crop만 보는지
