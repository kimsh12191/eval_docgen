# Astra · 문서 정보 보존 평가

원본 서식 이미지와 생성 서식 이미지를 비교해 M1(업무 의미)·M2(표 안쪽)·M3(전체 배치)를 재는 평가기다. Windows OCR, 이미지 처리, 규칙으로 동작하며 기본적으로 모델을 부르지 않는다. 세 점수는 합치지 않으며, 판독한 범위 안의 잠정 점수다. **현재 M1은 관계 결함을 놓치는 경우가 많다.**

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
| `experiments/` | 연구·검증 스크립트. 원래 작업 폴더의 전체 `results/`와 `../html_docgen_eval`이 있어야 돈다 |
| `results/` | 테스트가 읽는 예제: 통제 이미지 `controlled/`, 예제 보고서 `example/`, `m1_study/examples/` |
| `docs/` | 안내서 `guide.html`, 기록 `history/` |
| `html_eval/` | 비교용 VLM 기반 html 평가기 (아래 참고) |
| `deepseek.example.json` | 내부 DeepSeek 서버 설정 예시 (선택) |

## 실행

이 폴더(저장소 루트)에서 PowerShell로 실행한다. Windows, Python 3.12, PowerShell 5.1, Windows 한국어 OCR 언어 팩이 필요하다.

```powershell
python -m pip install -r requirements.txt

# 한 쌍 (결과: output/result.json, output/report.html)
python astra.py results/controlled/base.png results/controlled/combined.png --out output

# 폴더 단위 (이름이 같은 파일·폴더끼리 쌍, 중간에 끊겨도 이어서, combined.html 생성)
python -m report.combined run --src-dir 원본폴더 --gen-dir 생성폴더 --out run1

python -m unittest -q
```

- 파일 대신 페이지 폴더를 주면 파일명 오름차순으로 읽는다. p01, p02처럼 자릿수를 맞춘다. PNG, JPEG, WebP, BMP를 받는다.
- 두 방법 모두 M1 기본 판정 뒤에 로컬 보강까지 한다(모델 호출 없음). 보강 전 결과는 `astra.py … --m1-base`. 이전 옵션 `--m1-plan`은 받기만 하고 기본과 같다.
- 내부 DeepSeek 서버 설정 파일을 주면(한 쌍은 `--deepseek-config`, 폴더 단위는 `--config`이고 설정의 `backend`가 `openai_compatible`일 때) 보강 뒤 확인 질문을 보낸다. 사설 주소만 허용한다. 실제 서버 성능은 아직 재지 않았다.
- 지표 하나만 돌리려면 `python -m report.m1_semantic run …`(m2_local, m3_global도 같음). 결과로 보고서만 다시 만들려면 `python -m report.combined report --out run1`.
- 폴더 단위 실행은 끝난 쌍을 건너뛴다. 규칙을 바꾼 뒤 비교할 때는 다른 `--out`을 쓴다.

예제 결과: [블록 교환 report.html](results/example/report.html) · [JSON](results/example/result.json) · [두 날짜 라벨 교환](results/example/E0089/report.html) · [셀 복합 편집](results/example/E0034/report.html) · [통제 실험 표](results/controlled/results.csv)

## 결과 읽는 법

- 점수는 지표마다 결함 수 n으로 `7 / (7 + 3n)`이다. JSON의 `metrics` 안에 M1·M2·M3별 A/B 축, `events`(결함), `review`(검토 항목), `matches`(대응)가 있다. `observations`에 원본 픽셀 좌표와 OCR, 칸이 저장된다.
- `measured`는 근거가 있다는 뜻이다. `review`는 불확실한 판정이 남았고, `partial`은 한 축만 측정했다. `unobserved`와 null은 측정 근거가 없다는 뜻이다.
- 점수 1도 결함이 없다는 보장은 아니다. 특히 `issues`가 있으면 그 결과는 다시 본다.
- report.html은 회색조 이미지와 좌표를 담는다. 지표 버튼을 고르고 대응 영역 표시를 켜면 보존 근거도 볼 수 있다.

## 내부망으로 옮기기

- 평가 실행에는 `astra.py`, `astra_eval/`, `report/`, `requirements.txt`만 있으면 된다. 이 넷만으로 한 쌍 평가와 combined.html 생성이 모두 된다.
- 사내 휠 폴더로 설치: `python -m pip install --no-index --find-links D:\wheels -r requirements.txt`. 시스템 정책에서 로컬 PowerShell 스크립트 실행이 허용되어야 한다.
- 원자료, 판독 스냅숏, 보고서, 근거 JSON에는 민감한 내용이 있을 수 있어 내부에서만 보관한다.

## html 평가기 (`html_eval/`)

비교용으로 넣은 VLM 기반 평가기다. VLM이 이미지를 읽고 Python이 점수를 계산한다. 원래 `html_docgen_eval`의 `exp-a/u2-gpt-followup` 브랜치 커밋 c931814b에서 `pipelines/`와 `docs/`를 가져왔다. 패키지 이름이 `pipelines`이므로 **`html_eval` 폴더 안에서** 실행한다. 서버 주소는 `config.local.json`에 둔다(저장소에 올리지 않는다).

```powershell
cd html_eval
python -m pipelines.combined run --config pipelines/config.local.json --src-dir src/ --gen-dir gen/ --out work/run1
```

사용법은 [html_eval/pipelines/README.md](html_eval/pipelines/README.md), 평가 가이드는 [html_eval/docs/index.html](html_eval/docs/index.html).

## 테스트 현황

- Astra: `python -m unittest -q` 53개 통과.
- html 평가기: `html_eval`에서 `python -m pytest pipelines --ignore=pipelines/m2_local/tests/test_calc.py`를 돌리면 139개 통과, 5개 실패한다. 실패 5개 중 4개와 `test_calc.py` 수집 오류는 원래 작업 폴더에서도 실패한다. 나머지 1개(`test_controlled_dataset_runs_from_its_two_folders`)는 이 브랜치에 없는 `datasets/`가 필요하다.
