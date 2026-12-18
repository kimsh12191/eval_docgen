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
| `ocr.example.json` | 사내 OCR 설정 예시 |
| `deepseek.example.json` | 내부 DeepSeek 서버 설정 예시 (선택) |

## 실행

이 폴더(저장소 루트)에서 실행한다. Python 3.12와 OCR 하나가 필요하다.

| OCR | 필요한 것 | 고르는 법 |
|---|---|---|
| Windows 내장 (`windows`) | Windows, PowerShell 5.1, Windows 한국어 OCR 언어 팩 | Windows에서 설정이 없을 때의 기본값 |
| 사내 OCR (`internal`) | 사내 OCR 서버 주소 (Linux 컨테이너 가능) | Windows가 아닌 곳의 기본값. 주소는 `INTERNAL_OCR_BASE_URL` 또는 설정 파일 |

설정 파일은 `ocr.example.json`을 복사해 `ocr.local.json`처럼 이름을 바꿔 쓰고(`*.local.json`은 git이 무시한다) `--ocr-config ocr.local.json`으로 주거나, 경로를 환경 변수 `ASTRA_OCR_CONFIG`에 넣는다. 연결 확인: `python -m astra_eval.core.ocr --probe 이미지.png --ocr-config ocr.local.json`.

```powershell
python -m pip install -r requirements.txt

# 한 쌍 (결과: output/result.json, output/report.html)
python astra.py results/controlled/base.png results/controlled/combined.png --out output

# 폴더 단위 (이름이 같은 파일·폴더끼리 쌍, 중간에 끊겨도 이어서, combined.html 생성)
python -m report.combined run --src-dir 원본폴더 --gen-dir 생성폴더 --out run1

python -m unittest -q
```

- 파일 대신 페이지 폴더를 주면 파일명 오름차순으로 읽는다. p01, p02처럼 자릿수를 맞춘다. PNG, JPEG, WebP, BMP를 받는다.
- 두 방법 모두 M1 기본 판정 뒤에 로컬 보강까지 한다(모델 호출 없음). 보강 전 결과는 `astra.py … --m1-base`.
- 내부 DeepSeek 서버 설정 파일을 주면(한 쌍은 `--deepseek-config`, 폴더 단위는 `--config`이고 설정의 `backend`가 `openai_compatible`일 때) 보강 뒤 확인 질문을 보낸다. 사설 주소만 허용한다. 실제 서버 성능은 아직 재지 않았다.
- 지표 하나만 돌리려면 `python -m report.m1_semantic run …`(m2_local, m3_global도 같음). 결과로 보고서만 다시 만들려면 `python -m report.combined report --out run1`.
- OCR 서버에 연결할 수 없거나 주소가 잘못되면 실행을 멈춘다(재시도 3번). 폴더 단위 실행은 다시 실행하면 끝난 쌍부터 이어서 한다. 어떤 OCR을 썼는지는 결과의 `usage.ocr`에 남는다. OCR이 다르면 점수도 달라질 수 있으니 서로 다른 OCR로 낸 점수는 직접 비교하지 않는다.
- 폴더 단위 실행은 끝난 쌍을 건너뛴다. 규칙을 바꾼 뒤 비교할 때는 다른 `--out`을 쓴다.

예제 결과: [블록 교환 report.html](results/example/report.html) · [JSON](results/example/result.json) · [두 날짜 라벨 교환](results/example/E0089/report.html) · [셀 복합 편집](results/example/E0034/report.html) · [통제 실험 표](results/controlled/results.csv)

## 결과 읽는 법

- 점수는 지표마다 결함 수 n으로 `7 / (7 + 3n)`이다. JSON의 `metrics` 안에 M1·M2·M3별 A/B 축, `events`(결함), `review`(검토 항목), `matches`(대응)가 있다. `observations`에 원본 픽셀 좌표와 OCR, 칸이 저장된다.
- `measured`는 근거가 있다는 뜻이다. `review`는 불확실한 판정이 남았고, `partial`은 한 축만 측정했다. `unobserved`와 null은 측정 근거가 없다는 뜻이다.
- 점수 1도 결함이 없다는 보장은 아니다. 특히 `issues`가 있으면 그 결과는 다시 본다.
- report.html은 회색조 이미지와 좌표를 담는다. 지표 버튼을 고르고 대응 영역 표시를 켜면 보존 근거도 볼 수 있다.

## 내부망으로 옮기기

- 평가 실행에는 `astra.py`, `astra_eval/`, `report/`, `requirements.txt`만 있으면 된다. 이 넷만으로 한 쌍 평가와 combined.html 생성이 모두 된다.
- 내부망 Linux 컨테이너에서는 Windows OCR을 쓸 수 없으므로 사내 OCR을 쓴다. 설정이 없으면 Linux에서는 자동으로 사내 OCR을 고르고, 주소는 `INTERNAL_OCR_BASE_URL`에서 읽는다.
  ```bash
  pip install --no-index --find-links /wheels -r requirements.txt
  export INTERNAL_OCR_BASE_URL=http://사내OCR주소:포트
  python -m astra_eval.core.ocr --probe 이미지.png        # 연결 확인
  python -m report.combined run --src-dir src --gen-dir gen --out run1
  ```
- 휠은 인터넷이 되는 곳에서 컨테이너와 같은 Linux·Python 버전용으로 받아 들여온다(`pip download -r requirements.txt -d wheels --platform manylinux2014_x86_64 --python-version 3.12 --only-binary=:all:`). 화면 없는 컨테이너에서 `import cv2`가 `libGL.so.1` 오류를 내면 `opencv-python` 대신 같은 버전의 `opencv-python-headless`를 설치한다.
- Windows에서 Windows OCR을 쓸 때는 시스템 정책에서 로컬 PowerShell 스크립트 실행이 허용되어야 한다.
- 원자료, 판독 스냅숏, 보고서, 근거 JSON에는 민감한 내용이 있을 수 있어 내부에서만 보관한다.

## 테스트 현황

`python -m unittest -q` 65개 통과.

비교 대상이던 VLM 기반 평가기는 이 브랜치에 넣지 않는다. 원본은 `html_docgen_eval` 저장소에 있다. 연구·검증 스크립트(`experiments/`)도 뺐다. 커밋 17e17d5에 남아 있다([기록](docs/history/README.md)).
