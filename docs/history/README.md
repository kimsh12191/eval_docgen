# 연구 기록 색인

Astra를 만들며 남긴 설계 기록, 실험 결과, 구조 변경 이력을 모은 곳이다. 지금 코드를 이해하려면 루트의 [CODE_MAP.md](../../CODE_MAP.md)와 [docs/guide.html](../guide.html)을 먼저 본다.

> 이 브랜치에는 `results/`의 예제(`controlled/`, `example/`, `m1_study/examples/`)만 들어 있다. 아래 링크 대부분은 결과 폴더 전체가 있는 원래 작업 폴더에서만 열린다. 연구 스크립트 `experiments/`는 저장소에서 뺐다. 다시 쓰려면 `git checkout 17e17d5 -- experiments`로 꺼낸다(결과 폴더 전체와 인접한 `../html_docgen_eval`이 필요하다).

| 문서 | 내용 |
|---|---|
| [DESIGN.md](DESIGN.md) | 설계 및 진행 지도: 단계별 모듈 상태, 데이터 흐름, M1 보강 단계별 설계 메모, 다음 작업 우선순위 |
| [RESULTS.md](RESULTS.md) | 최초 111쌍 기준선: 탐지·오탐 표, 반복 개선, 기존 파이프라인과 비용, 통제 실험 |

## 실험 결과 링크

**최신 M1-B** [반복 레코드 설계 및 검증](../../results/hybrid/owners/README.md) · [23쌍 분석과 추가 탐지 근거](../../results/hybrid/owners/index.html) · [23쌍 통합 보고서](../../results/work/ownership23/combined.html)

**직전 M1-B** [라벨·연결 대상 분석](../../results/hybrid/roles/README.md) · [미탐 41쌍 검토](../../results/hybrid/roles/index.html) · [41쌍 통합 보고서](../../results/work/roles41/combined.html)

**통합 실행** [통합 명령과 M1-B 검증](../../results/hybrid/relations/README.md) · [combined.html 19쌍](../../results/work/relations19/combined.html) · [변경 이미지 25곳](../../results/hybrid/relations/19.png)

**이전 선택 기능** [M1 로컬 보강과 내부 DeepSeek 실행법](../../results/hybrid/README.md) · [v3 미탐 70쌍](../../results/hybrid/misses/index.html) · [검토 후보](../../results/hybrid/offline/review.html) · [관계 복원 예시](../../results/hybrid/edge/report.html)

**현재 M1 (셀 대응·소속 관계·반복 그룹의 완전성)** [최신 검증표](../../results/transfer/FINAL.md) · [연구 결론](../../results/transfer/NOTES.md) · [하단 잘림 HTML](../../results/transfer/examples/E0341/report.html)

**중간 실험** [333쌍 검증](../../results/transfer/SUMMARY.md) · [일반화 실험](../../results/transfer/README.md) · [이전 확인군 이미지 21쌍](../../results/transfer/CASES.md)

**이전 그래프 버전** [연구 요약](../../results/m1_study/README.md) · [201쌍 비교](../../results/m1_study/current/SUMMARY.md) · [미탐 17건 이미지](../../results/m1_study/CASES.md) · [소속 변경 HTML](../../results/m1_study/examples/E0315/report.html)

**판정 표** [개별 판단 666행](../../results/audit.csv) · [혼동행렬](../../results/confusion.csv)

> 2026-12-18 이전에 `astra.py`를 옵션 없이 실행한 결과(`results/example/` 등)와, 지금도 기본 판정만 쓰는 실험 스크립트(`experiments/bench.py`, `experiments/controls.py`)의 결과(`results/controlled/`, `results/dev81/`, `results/extra30/`)는 `--m1-base`와 같은 M1이다.

## 실험 재현

`experiments/`를 위 커밋에서 꺼낸 뒤 프로젝트 루트에서 실행한다.

```powershell
python -m experiments.controls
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

실데이터 실험은 기존 프로젝트(`../html_docgen_eval`)가 인접 경로에 있어야 한다. prepare는 각 쌍을 독립 판독하며 `results/research`에 해당 쌍의 관측이 있으면 재개 시 건너뛴다. 완전 재실행은 새 복사본에서 `results/research` 없이 시작한다. bench는 이미지 해시와 관측을 검증하고 동일한 판독에 판정 규칙만 다시 적용한다. 운영 명령은 항상 두 입력을 새로 읽는다. `results/`의 initial과 revised는 이전 실험 산출물이며 dev81과 extra30은 M1 v1 비교 기준이다. bench와 graph_bench는 출력 폴더를 인자로 받으므로 `python -m experiments.bench results/dev81`처럼 `results/` 아래 경로를 준다.

## 구조 변경 이력 (2026-12-18)

| 시점 | 변경 |
|---|---|
| 오전 | 루트에 흩어진 모듈을 `astra_eval/` 패키지(core, m1, m2, m3)로, 연구 스크립트를 `experiments/`로, 테스트를 `tests/`로 분리 |
| 오전 | 중복 보조 함수를 `astra_eval/core/pixels.py`(ink_mask, ink_count, stamp, stamp_similarity)와 `core/matching.sequence_ratio`로 통합 |
| 오전 | `astra.py` 기본값을 M1 로컬 보강 포함으로 변경. 보강 전은 `--m1-base` |
| 오후 | 루트의 결과 폴더(controlled, example, research, transfer, work, hybrid, m1_study, dev81, extra30 등)를 `results/` 아래로 이동 |
| 오후 | Astra를 저장소 루트로 배치. 비교용 html 평가기를 `html_eval/`에 잠시 넣었다가 Astra가 쓰지 않아 뺌 |
| 오후 | Astra 보고서 패키지 `pipelines/`를 `report/`로 이름 변경(그때 함께 있던 html 평가기의 pipelines와 이름이 겹쳐서). `report.py`는 `report/pair.py`로. 아무 코드도 읽지 않던 `dashboard.html` 삭제. ARCHITECTURE.md는 CODE_MAP.md에 합침 |
| 오후 | 운영에 쓰지 않는 `experiments/`(연구 스크립트 35개), 그것만 쓰던 `evaluate(semantic_fn=…)` 인자, 아무 일도 하지 않던 `--m1-plan` 옵션을 뺌 |
| 저녁 | OCR 백엔드 분리(Windows·사내 OCR). 설정 파일 하나(`--config`)로 OCR·모델·검토·스키마를 받음(`--ocr-config`, `--deepseek-config`, `--backend`, `--text-only` 없앰). 점수 하한 `score_low` 추가. 모델 검토를 M1 후보 3개에서 M1·M2·M3 검토 항목 전체로 넓히고(`core/model.py`, `core/questions.py`, `engine.judge`), relay·캐시 추가. 원본별 서식 스키마(`schema.py`). `m1/deepseek.py` 없앰 |

| 이전 명령·이름 | 현재 |
|---|---|
| `python -m pipelines.combined …` | `python -m report.combined …` |
| `python -m pipelines.m1_semantic` 등 | `python -m report.m1_semantic` 등 (지표 하나, 지표별 하위 폴더 없이) |
| `pipelines/report.py` | `report/pair.py` |
| `python owner_bench.py` | `python -m experiments.owners.owner_bench` |
| `python owner_controls.py` | `python -m experiments.owners.owner_controls` |
| `python check_hybrid.py` | `python -m experiments.hybrid.check_hybrid` |
| `python deepseek.py --probe $cfg` | 없음. 모델 연결은 `backend: relay`로 요청 파일을 먼저 확인하거나 한 쌍을 `--config`로 실행해 `usage.failed_calls`를 본다 |
| `--deepseek-config`, `--ocr-config`, `--backend`, `--text-only` | `--config 설정.json` 하나 (`config.example.json`) |
| `from astra import evaluate, public` | 동일하게 사용 가능. 새 코드는 `astra_eval.engine`에서 가져온다 |
| `from m1_proposals import prepare` | `from astra_eval.m1.refinement import prepare` |
| `from ownership import compare` | `from astra_eval.m1.records.comparison import compare` |

### 구조 변경 검증

[400쌍 비교 결과](../../results/work/refactor/summary.json) · [재실행한 통합 보고서](../../results/work/refactor/batch/combined.html) · [단일 쌍](../../results/work/refactor/single/report.html)

기존 v3 100쌍과 추가 300쌍의 저장된 OCR 관측과 원본 래스터를 사용했다. 변경 전후 모두 M1 기본 결과, 로컬 보강 M1, M2, M3, 판독 이슈와 모델 사용량을 공개 JSON으로 직렬화하고 키 순서를 고정하여 SHA-256을 비교했다. 400쌍 전부 일치했다. 기존 판정과의 동등성 검증이며 정확도 개선 실험은 아니다. P0089와 P0090은 OCR부터 재실행해 기존 통합 보고서의 지표별 JSON과 실행 비용을 제외하고 일치함을 확인했다.

보조 함수 정리 뒤에도 400쌍 전부 일치했다. 별도로 리팩토링 전 소스 사본과 현재 코드를 통제 9쌍과 dataset_v3 19쌍에 OCR부터 각각 실행해 관측, M1, 로컬 보강 M1, M2, M3의 공개 JSON 해시가 모두 같음을 확인했다. `report/` 이름 변경 뒤에도 단위 테스트, 400쌍 회귀, 폴더 단위 실행을 다시 확인했다.

```powershell
$env:PYTHONHASHSEED='0'
python -m experiments.regression
```

재생에는 `results/work/refactor/before.jsonl`과 기존 실험 관측·원본 이미지가 필요하다. 이전 소스는 `results/work/refactor/before.zip`에 보관했다. 새 실행은 `after.jsonl`과 `summary.json`에 기록된다.
