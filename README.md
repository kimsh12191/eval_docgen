# Astra · 문서 정보 보존 평가

원본 서식 이미지와 생성 서식 이미지를 비교해 M1(업무 의미)·M2(표 안쪽)·M3(전체 배치)를 재는 평가기다. OCR(Windows 내장 또는 사내 OCR), 이미지 처리, 규칙으로 동작하며 기본적으로 모델을 부르지 않는다. 세 점수는 합치지 않으며, 판독한 범위 안의 잠정 점수다. **현재 M1은 관계 결함을 놓치는 경우가 많다.**

- **한눈에 보는 코드 구조**: [CODE_MAP.md](CODE_MAP.md)
- **처리 흐름 안내서 (그림 포함)**: [docs/guide.html](docs/guide.html) (내려받아 브라우저로 연다)
- **설계 메모와 실험 기록**: [docs/history/](docs/history/README.md)

## 폴더 구성

| 경로 | 내용 |
|---|---|
| `astra.py` | 한 쌍 실행 |
| `astra_eval/` | 평가 엔진 (core, m1, m2, m3) |
| `report/` | 폴더 단위 실행(`combined`), 지표 하나 실행, 보고서 HTML |
| `tests/` | 단위 테스트, 의존 방향 검사 |
| `results/` | 테스트가 읽는 예제: 통제 이미지 `controlled/`, 예제 보고서 `example/`, `m1_study/examples/` |
| `docs/` | 안내서 `guide.html`, 짝짓기·닮음 점수 계산 설명 `matching.html`, 기록 `history/` |
| `config.example.json` | 설정 파일 예시: OCR, 모델 서버, 모델 검토, 서식 스키마 |

## 실행

이 폴더(저장소 루트)에서 실행한다. Python 3.12와 OCR 하나가 필요하다.

```powershell
python -m pip install -r requirements.txt

# 한 쌍 (결과: output/result.json, output/report.html)
python astra.py results/controlled/base.png results/controlled/combined.png --out output

# 폴더 단위 (이름이 같은 파일·폴더끼리 쌍, 중간에 끊겨도 이어서, combined.html 생성)
python -m report.combined run --src-dir 원본폴더 --gen-dir 생성폴더 --out run1 --config astra.local.json

python -m unittest -q
```

- 파일 대신 페이지 폴더를 주면 파일명 오름차순으로 읽는다. p01, p02처럼 자릿수를 맞춘다. PNG, JPEG, WebP, BMP를 받는다.
- 지표 하나만 돌리려면 `python -m report.m1_semantic run …`(m2_local, m3_global도 같음). 결과로 보고서만 다시 만들려면 `python -m report.combined report --out run1`.
- 폴더 단위 실행은 끝난 쌍을 건너뛴다. 규칙이나 설정을 바꾼 뒤 비교할 때는 다른 `--out`을 쓴다.

### 설정 파일 하나 (`--config`)

OCR, 모델 서버, 모델 검토, 서식 스키마를 파일 하나에 적어 `--config`로 준다(`astra.py`와 `report.combined` 같음). 경로를 환경 변수 `ASTRA_CONFIG`에 넣어도 된다. `config.example.json`을 복사해 `astra.local.json`처럼 이름을 바꿔 쓴다(`*.local.json`은 git이 무시한다. 서버 주소를 올리지 않기 위해서다). 설정이 없으면 Windows OCR로 읽고 모델을 부르지 않는다.

| 항목 | 내용 | 없으면 |
|---|---|---|
| `ocr` | `backend`: `windows`(Windows 내장 한국어 OCR) 또는 `internal`(사내 OCR 서버, `base_url`). `timeout_s`, `scale`, `min_confidence` | Windows는 `windows`, 그 밖은 `internal`(주소는 `INTERNAL_OCR_BASE_URL`) |
| `backend` | 모델: `local`(부르지 않음), `openai_compatible`(내부 DeepSeek 등 vLLM 서버), `relay`(서버 없이 요청 파일을 쓰고 사람이나 에이전트가 답 파일을 씀) | `local` |
| `openai_compatible` | `base_url`(사설 주소의 …/v1), `model`, `api_key_env`, `timeout_s`, `temperature`, `max_tokens`, `extra_body`(생각 모드 등), `text_only`. html 평가기 설정의 같은 항목을 그대로 옮겨 쓸 수 있다 | |
| `review` | 모델 검토 범위: `metrics`(기본 M1·M2·M3), 한 번에 묻는 문항 `batch`(8), 지표별 최대 문항 `max_questions`(60), M1 후보 문항 `m1_candidates`(8) | |
| `schema` | `enabled`: 원본 이미지만 보고 서식별 필드·역할 목록을 만들어 사전에 더함. 시험에서 M1 오탐을 늘린 사례가 있어 예시도 꺼 두었다(아래 "시험 결과") | 끔 |

연결 확인: `python -m astra_eval.core.ocr --probe 이미지.png --config astra.local.json`. OCR 서버에 연결할 수 없거나 주소가 잘못되면 실행을 멈춘다(재시도 3번).

### 모델을 쓰면 하는 일 (`backend`가 `local`이 아닐 때)

1. **서식 스키마**(`schema.enabled`): 원본 쪽 이미지만 모델에 보여 주고 필드 라벨과 당사자·구역 제목 목록을 받는다. 원본 OCR에 실제로 있는 이름만 받아(나머지는 `rejected`로 기록) 기본 필드·역할 사전에 더하고, 원본·생성본 양쪽 판정에 똑같이 쓴다. 생성본은 보여 주지 않는다.
2. **검토 항목 판정**: M1 로컬 보강이 남긴 후보와 M1·M2·M3의 검토 항목을 원본(왼쪽)·생성본(오른쪽) 잘라낸 그림으로 묶어 묻는다. 답이 `loss`면 결함, `keep`이면 해소, `unknown`이면 검토로 남는다. 모델은 Astra가 짚은 자리만 판정하고 새 결함을 만들지 않는다. M1 B(연결) 결함은 서로 다른 두 역할을 분명히 댈 때만 인정한다.
3. 요청과 답은 출력 폴더의 `model/`에 해시 이름으로 남는다. 같은 요청은 다시 보내지 않으므로 다시 실행해도 같은 답을 쓴다. `relay`는 `model/<해시>/request.md`와 그림을 쓰고 기다린다. 같은 폴더에 `response.txt`를 쓰고 다시 실행하면 그 답을 반영한다.

결과의 `usage`에 모델 호출 수(`llm_calls`), 캐시에서 읽은 답(`cached_answers`), 답을 기다리는 요청(`waiting`), 토큰이 남는다. 지표마다 `verification`에 물은 문항과 답이, M1 결과에 `schema`가 남는다.

예제 결과: [블록 교환 report.html](results/example/report.html) · [JSON](results/example/result.json) · [두 날짜 라벨 교환](results/example/E0089/report.html) · [셀 복합 편집](results/example/E0034/report.html) · [통제 실험 표](results/controlled/results.csv)

## 결과 읽는 법

- 점수는 지표마다 결함 수 n으로 `7 / (7 + 3n)`이다. 확정된 결함만 센 값이므로 검토 항목이 남아 있으면 가장 좋게 본 값이다. `score_low`는 위치가 있는 검토 항목(`open`개)이 모두 결함일 때의 값(가장 나쁘게 본 값)이다. 실제 점수는 둘 사이에 있다. JSON의 `metrics` 안에 M1·M2·M3별 A/B 축, `events`(결함), `review`(검토 항목), `matches`(대응)가 있다. `observations`에 원본 픽셀 좌표와 OCR, 칸이 저장된다.
- `measured`는 근거가 있다는 뜻이다. `review`는 불확실한 판정이 남았고, `partial`은 한 축만 측정했다. `unobserved`와 null은 측정 근거가 없다는 뜻이다.
- 점수 1도 결함이 없다는 보장은 아니다. 특히 `issues`가 있으면 그 결과는 다시 본다.
- report.html은 회색조 이미지와 좌표를 담는다. 지표 버튼을 고르고 대응 영역 표시를 켜면 보존 근거도 볼 수 있다.
- combined.html 오른쪽 칸: 지표마다 점수·결함 수와 하한, 그 아래 모델 검토 상태(답함·답 기다림·호출 실패, 문항 수와 결함·해소·보류 수, 오류 문장)가 나온다. 맨 아래 **"적용된 규칙 · 서식 스키마"**를 펼치면, 이 쌍에서 업무 항목 사전·역할 사전이 필드·역할로 인정한 라벨과 그 근거(예: `주민등록번호 접미사 '번호'`, 스키마로 더해진 것은 초록)와 서식 스키마 결과(받은 필드·역할, 원본 OCR에 없어 버린 이름)가 나온다. 결과 JSON에는 `rules`로 남는다.
- 결함·검토 사유는 영어 코드(`reason`)로 저장되고, combined.html에서는 한글 이름으로 보인다(`report/overview.py`의 REASONS, 모든 코드에 이름이 있는지 테스트가 검사).

## 시험 결과: 모델 검토 (Claude Haiku로 대신, 2026-12-18)

내부 DeepSeek에 닿지 않는 PC라서 `backend: relay`로 요청 파일을 만들고 Claude Haiku 에이전트가 답을 쓰게 했다. 검토 항목이 많은 dataset_v3 4쌍(P0012, P0014, P0018, P0094)을 정답(comparison.html)과 비교했다. DeepSeek의 정확도를 뜻하지는 않고, 흐름이 끝까지 도는지와 문항 설계의 약점을 찾는 시험이다.

| 회차 | 바꾼 것 | 결과 |
|---|---|---|
| 1 | 처음 설계 | 158문항 중 loss 43 · keep 47 · unknown 68, 형식 오류 0. 구역이 통째로 옮겨진 서식에서 M1 소속 문항이 거짓 결함을 냄(P0012 M1 1.0 → 0.37, 정답은 변화 없음) |
| 2 | 소속 문항은 그 필드의 표 전체를 보여 줌, 한쪽만 있는 문항에 상대쪽 전체 OCR 라벨 목록을 붙임, "구역 이동은 M1 결함이 아님" 규칙 | unknown 68 → 38. 모델이 만든 M1 거짓 결함이 사라짐(P0012 0.37 → 0.70, P0014 모델 결함 0). 대신 M2에서 Astra가 엉뚱한 표끼리 짝지은 자리를 "라벨 없음"으로 확정해 거짓 결함 18개(P0012) |
| 3 | M2 라벨 문항에도 상대쪽 전체 라벨 목록을 붙임, 형식이 틀린 답은 한 번 다시 물음 | P0012 M2 거짓 결함 18 → 0(결정적 판정 2개만 남음), P0094 형식 오류 해소 |

남은 한계:
- 서식 스키마는 모델 답과 상관없이 M1 오탐을 늘린 사례가 있다(P0014 M1 0.7 → 0.19, 정답은 변화 없음). 필드가 늘면 구역 이동에 약한 M1 연결 비교가 더 많이 걸린다. 그래서 예시 설정에서 꺼 두었다.
- 모델 검토는 Astra가 짚은 자리만 본다. Astra가 놓친 결함(예: P0014 M3 구역 순서 변화)은 모델이 찾지 못한다.
- unknown이 여전히 많다. 실제 DeepSeek로 정답 세트(dataset_v3 100쌍)를 돌려 사유별 정확도를 잰 뒤 문항을 다듬어야 한다.

## 내부망으로 옮기기

- 평가 실행에는 `astra.py`, `astra_eval/`, `report/`, `requirements.txt`, 그리고 설정 파일만 있으면 된다. 이것만으로 한 쌍 평가와 combined.html 생성이 모두 된다.
- 내부망 Linux 컨테이너에서는 Windows OCR을 쓸 수 없으므로 사내 OCR을 쓴다. 설정이 없으면 Linux에서는 자동으로 사내 OCR을 고르고, 주소는 `INTERNAL_OCR_BASE_URL`에서 읽는다. 내부 DeepSeek까지 쓰려면 설정 파일에 `ocr`과 `openai_compatible`을 함께 적는다.
  ```bash
  pip install --no-index --find-links /wheels -r requirements.txt
  export INTERNAL_OCR_BASE_URL=http://사내OCR주소:포트
  python -m astra_eval.core.ocr --probe 이미지.png        # 연결 확인
  python -m report.combined run --src-dir src --gen-dir gen --out run1 --config astra.local.json
  ```
- 휠은 인터넷이 되는 곳에서 컨테이너와 같은 Linux·Python 버전용으로 받아 들여온다(`pip download -r requirements.txt -d wheels --platform manylinux2014_x86_64 --python-version 3.12 --only-binary=:all:`). 화면 없는 컨테이너에서 `import cv2`가 `libGL.so.1` 오류를 내면 `opencv-python` 대신 같은 버전의 `opencv-python-headless`를 설치한다.
- Windows에서 Windows OCR을 쓸 때는 시스템 정책에서 로컬 PowerShell 스크립트 실행이 허용되어야 한다.
- 원자료, 판독 스냅숏, 보고서, 근거 JSON에는 민감한 내용이 있을 수 있어 내부에서만 보관한다.

## 테스트 현황

`python -m unittest -q` 72개 통과.

비교 대상이던 VLM 기반 평가기는 이 브랜치에 넣지 않는다. 원본은 `html_docgen_eval` 저장소에 있다. 연구·검증 스크립트(`experiments/`)도 뺐다. 커밋 17e17d5에 남아 있다([기록](docs/history/README.md)).
