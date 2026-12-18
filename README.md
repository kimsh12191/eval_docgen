# Astra · 문서 정보 보존 평가

원본 서식 이미지와 생성 서식 이미지를 비교해 M1(업무 의미)·M2(표 안쪽)·M3(전체 배치)를 재는 평가기다. Windows OCR, 이미지 처리, 규칙으로 동작하며 기본적으로 모델을 부르지 않는다.

- **한눈에 보는 코드 구조**: [CODE_MAP.md](CODE_MAP.md)
- **처리 흐름 안내서 (그림 포함)**: [docs/guide.html](docs/guide.html) (내려받아 브라우저로 연다)

## 이 브랜치에 대해

이 브랜치(`astra-html-eval`)는 Astra를 루트에 두고, 비교용으로 VLM 기반 html 평가기를 `html_eval/`에 함께 넣었다. 두 평가기 모두 `pipelines`라는 패키지를 쓰므로 html 평가기는 반드시 `html_eval/` 안에서 실행한다.

| 경로 | 내용 |
|---|---|
| 루트 | Astra (아래 "폴더 구성") |
| `html_eval/` | html 평가기: VLM이 이미지를 읽고 Python이 점수 계산. 사용법은 [html_eval/pipelines/README.md](html_eval/pipelines/README.md), 평가 가이드는 [html_eval/docs/index.html](html_eval/docs/index.html). `exp-a/u2-gpt-followup` 브랜치 커밋 c931814b의 `pipelines/`, `docs/` |
| `docs/guide.html` | Astra 처리 흐름 안내서 |

```powershell
# Astra (루트에서)
python -m pip install -r requirements.txt
python astra.py results/controlled/base.png results/controlled/combined.png --out output
python -m pipelines.combined run --src-dir 원본폴더 --gen-dir 생성폴더 --out run1   # combined.html 생성
python -m unittest -q

# html 평가기 (html_eval 안에서, 서버 주소는 config.local.json에)
cd html_eval
python -m pipelines.combined run --config pipelines/config.local.json --src-dir src/ --gen-dir gen/ --out work/run1
```

**이 브랜치에 없는 것.** 데이터셋과 대부분의 실험 결과물, 서버 주소가 든 로컬 설정 파일. `results/`에는 테스트가 읽는 예제(`controlled/`, `example/`, `m1_study/examples/`)만 있다. 그래서 아래 본문의 다른 `results/…` 링크와 `experiments/`의 실험 재현 명령은 원래 작업 폴더에서만 동작한다. Astra 평가 실행에는 `astra.py`, `astra_eval/`, `pipelines/`, `requirements.txt`만 있으면 된다(Windows, Python 3.12, PowerShell 5.1, Windows 한국어 OCR 언어 팩 필요).

**테스트.** Astra `python -m unittest -q` 53개 통과. html 평가기는 `html_eval`에서 `python -m pytest pipelines --ignore=pipelines/m2_local/tests/test_calc.py` 139개 통과, 5개 실패: 4개와 `test_calc.py` 수집 오류는 원래 작업 폴더에서도 실패하고, 1개(`test_controlled_dataset_runs_from_its_two_folders`)는 이 브랜치에 없는 `datasets/`가 필요하다.

---

## 폴더 구성

| 경로 | 내용 |
|---|---|
| `astra.py` | 한 쌍 실행 |
| `astra_eval/` | 평가 엔진 (core, m1, m2, m3) |
| `pipelines/` | 폴더 단위 실행과 보고서 |
| `experiments/` | 실험·검증 스크립트 (운영 입력 아님) |
| `tests/` | 단위 테스트, 의존 방향 검사 |
| `results/` | 실험 결과물 전부. 통제 이미지(`controlled/`), 예제(`example/`), 판독 스냅숏(`research/`), 검증 결과(`dev81/`, `extra30/`, `transfer/`, `m1_study/`, `hybrid/`), 실행 출력(`work/`), 이전 산출물(`initial/`, `revised/`, `archive/`), 판정 표(`audit.csv`, `confusion.csv`) |
| `deepseek.example.json` | 내부 서버 설정 예시 |
| `docs/guide.html` | 처리 흐름 안내서 (이 브랜치) |
| `html_eval/` | 비교용 html 평가기 (이 브랜치) |

실험 스크립트는 프로젝트 루트에서 `python -m experiments.…`로 실행하며 결과를 `results/` 아래에 읽고 쓴다. 2026-12-18에 루트에 흩어져 있던 결과 폴더를 `results/`로 옮겼다(문서·보고서 링크와 스크립트 경로를 함께 수정).

[한눈에 보는 코드 지도](CODE_MAP.md) · [코드 지도와 실행 방법](ARCHITECTURE.md) · [평가 설계](DESIGN.md) · [리팩토링 검증](results/work/refactor/summary.json)

**최신 M1-B** [반복 레코드 설계 및 검증](results/hybrid/owners/README.md) · [23쌍 분석과 추가 탐지 근거](results/hybrid/owners/index.html) · [23쌍 통합 보고서](results/work/ownership23/combined.html)

**직전 M1-B** [라벨·연결 대상 분석](results/hybrid/roles/README.md) · [미탐 41쌍 검토](results/hybrid/roles/index.html) · [41쌍 통합 보고서](results/work/roles41/combined.html)

**통합 실행** [통합 명령과 M1-B 검증](results/hybrid/relations/README.md) · [combined.html 19쌍](results/work/relations19/combined.html) · [변경 이미지 25곳](results/hybrid/relations/19.png)

~~~powershell
python -m pipelines.combined run --src-dir ../html_docgen_eval/dataset_v3/src --gen-dir ../html_docgen_eval/dataset_v3/gen --ids P0005,P0046 --out results/work/demo
~~~

**이전 선택 기능** [M1 로컬 보강과 내부 DeepSeek 실행법](results/hybrid/README.md) · [v3 미탐 70쌍](results/hybrid/misses/index.html) · [검토 후보](results/hybrid/offline/review.html) · [관계 복원 예시](results/hybrid/edge/report.html)

`astra.py`와 통합 실행 모두 M1 기본 판정 뒤에 로컬 보강까지 적용한다(2026-12-18부터, 모델 호출 없음). 보강 전 결과와 비교할 때는 `--m1-base`를 준다. 이전의 `--m1-plan`은 호환을 위해 받기만 하며 기본 동작과 같다. `--deepseek-config`를 명시하면 보강 후 내부 서버를 선택 호출한다. 실제 서버 성능은 아직 미측정이다.

> 2026-12-18 이전에 `astra.py`를 옵션 없이 실행한 결과(`results/example/` 등)와, 지금도 기본 판정만 쓰는 실험 스크립트(`experiments/bench.py`, `experiments/controls.py`)의 결과(`results/controlled/`, `results/dev81/`, `results/extra30/`)는 `--m1-base`와 같은 M1이다.

**현재 M1은 셀 대응·소속 관계·반복 그룹의 완전성을 검사한다.** [최신 검증표](results/transfer/FINAL.md) · [연구 결론](results/transfer/NOTES.md) · [하단 잘림 HTML](results/transfer/examples/E0341/report.html)

중간 실험  [333쌍 검증](results/transfer/SUMMARY.md) · [일반화 실험](results/transfer/README.md) · [이전 확인군 이미지 21쌍](results/transfer/CASES.md)

이전 그래프 버전  [연구 요약](results/m1_study/README.md) · [201쌍 비교](results/m1_study/current/SUMMARY.md) · [미탐 17건 이미지](results/m1_study/CASES.md) · [소속 변경 HTML](results/m1_study/examples/E0315/report.html)

이미지 두 장을 받아 업무 의미(M1), 영역 내부(M2), 전체 배치(M3)를 독립적으로 측정하는 Windows 연구용 구현이다. **현재 M1 관계 누락이 많다.** 판독한 범위에서의 잠정 점수이며 세 차원의 합계나 데이터 채택 판정은 제공하지 않는다.

[설계 및 모듈 상태](DESIGN.md) · [최초 실험과 한계](RESULTS.md) · [개별 판단 666행](results/audit.csv) · [혼동행렬](results/confusion.csv)

## 한 쌍 실행

이 폴더에서 PowerShell로 실행한다. 현재 PC의 Python 3.12와 Windows 한국어 OCR로 검증했다.

```powershell
python astra.py .\results\controlled\base.png .\results\controlled\combined.png --out .\output
```

두 경로를 실제 원본과 생성 이미지 경로로 바꾸면 된다. 파일 대신 각각 페이지 폴더를 지정하면 파일명 오름차순으로 읽는다. p01, p02처럼 자릿수를 맞춘다. 지원 형식은 PNG, JPEG, WebP, BMP다. HTML 변환이나 API 키, 서버 설정은 사용하지 않는다. 동일 출력 폴더의 result.json 및 report.html은 재실행 시 갱신된다.

- [블록 교환 HTML](results/example/report.html) · [JSON](results/example/result.json)
- [두 날짜 라벨 교환](results/example/E0089/report.html) · [셀 복합 편집](results/example/E0034/report.html)
- 결과 HTML은 회색조 이미지와 좌표를 포함한다. 지표 버튼을 선택하고 대응 영역 표시를 켜면 보존 근거도 볼 수 있다. JSON의 metrics 안에 M1·M2·M3별 A/B, events, review, matches가 있다. observations에 원본 픽셀 좌표와 OCR, 셀이 저장된다.
- measured는 근거가 있다는 뜻이다. review는 불확실한 판정이 남았고 partial은 한 세부 항목만 측정했다. unobserved와 null은 측정 근거가 없다는 뜻이다. 점수 1도 미검출을 배제하지 못한다. 특히 issues가 있으면 해당 출력은 재검토한다.
- 내부망 이식 시 Python 3.12, Windows PowerShell 5.1, 한국어 OCR 언어 팩과 requirements.txt의 휠이 필요하다. 사내 휠 폴더로 `python -m pip install --no-index --find-links D:\wheels -r requirements.txt`를 실행한다. 시스템 정책에서 로컬 스크립트 실행이 허용되어야 한다. 통제 실험은 맑은 고딕을 쓴다.
- 운영 배포에는 `astra.py`, `astra_eval/`, `pipelines/`, `requirements.txt`를 포함한다. 원자료, 판독 스냅숏, 보고서, 근거 JSON에 민감한 내용이 포함될 수 있어 내부에서만 보관한다.

## 실험 재현

```powershell
python -m experiments.controls
python -m unittest -v
python -m experiments.prepare
python -m experiments.prepare --extra
python -m experiments.prepare --challenge
python -m experiments.prepare --challenge --second
python -m experiments.prepare --reserve
python -m experiments.prepare --stability
python -m experiments.graph.instance_eval
python -m experiments.transfer.v3_eval
python -m experiments.transfer.v3_eval --test
python -m experiments.transfer.v3_eval --remaining
python -m experiments.transfer.v3_eval --remaining --test
python -m experiments.final_metrics
```

실데이터 실험만 기존 프로젝트가 인접 경로에 있어야 한다. prepare는 각 쌍을 독립 판독하며 results/research에 해당 쌍의 관측이 있으면 재개 시 건너뛴다. 완전 재실행은 새 복사본에서 results/research 없이 시작한다. bench는 이미지 해시와 관측을 검증하고 동일한 판독에 판정 규칙만 다시 적용한다. 운영 명령은 항상 두 입력을 새로 읽는다. results/의 initial과 revised는 이전 실험 산출물이며 dev81과 extra30은 M1 v1 비교 기준이다. bench와 graph_bench는 출력 폴더를 인자로 받으므로 `python -m experiments.bench results/dev81`처럼 results/ 아래 경로를 준다. 기존 기준선을 유지하려면 아래의 새 검증 명령을 사용한다.

