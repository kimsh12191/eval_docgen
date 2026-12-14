# 통합 실행 · M1, M2, M3를 한 번에

같은 원본·생성 문서 쌍에 M1, M2, M3를 차례로 돌립니다. 실행이 끝나면 지표별 보고서 세 개와, 문서마다 세 지표의 결과를 한 화면에 모은 통합 보고서 `combined.html`이 생깁니다.

- **통합 보고서**에서는 문서별로 무엇이, 어느 지표에서 걸렸는지 한눈에 봅니다.
- **지표별 보고서**(`m1/report.html` 등)에서는 그 판단의 근거를 따라가며 디버그합니다. 통합 보고서의 "상세 리포트 ↗" 링크가 해당 문서 위치로 바로 연결합니다.

준비(설치, 내 설정 파일, 입력 폴더 규칙)는 단독 실행과 같습니다. [pipelines/README.md](../README.md) 1~2장을 먼저 봅니다.

## 실행

```bash
python -m pipelines.combined run --config pipelines/config.local.json \
  --src-dir dataset_v3/src --gen-dir dataset_v3/gen \
  --ids-file dataset_v3/subsets/smoke.txt \
  --truth dataset_v3/comparison.html \
  --out work/combined_smoke
```

| 옵션 | 뜻 |
|---|---|
| `--src-dir`, `--gen-dir` | 원본 폴더, 생성 폴더 (단독 실행과 같음) |
| `--out 폴더` | 결과 폴더. 모델이나 설정을 바꿀 때마다 새 폴더를 씁니다 |
| `--config 파일` | 내 설정 파일. 세 지표에 같은 설정이 적용됩니다 |
| `--ids`, `--ids-file` | 이 이름의 쌍만 실행 |
| `--backend 이름` | 설정의 `backend`를 이번 실행에서만 바꿈 |
| `--metrics m1,m3` | 실행할 지표와 순서. 빼면 `m1,m2,m3` |
| `--truth 파일` | 정답(선택). `dataset_v3/comparison.html`을 그대로 넘기거나, 그 안의 데이터 JSON만 저장한 파일을 넘깁니다 |

- 지표는 **하나씩 차례로** 돕니다. 한 지표 안에서는 단독 실행처럼 쌍들을 병렬로 처리하므로(`run.concurrency`), 서버 부하는 단독 실행과 같습니다.
- 지표 하나가 끝날 때마다 그 지표의 `report.html`과 `combined.html`을 다시 만듭니다. **실행 중에도 열어볼 수 있습니다.** 아직 차례가 오지 않은 지표는 "대기"로 표시됩니다.
- 한 지표에서 실패한 쌍이 있어도 다음 지표는 계속 돕니다. 실패가 하나라도 있으면 종료 코드는 1입니다.
- 오래 걸리면 `nohup python -m pipelines.combined run … > work/combined.log 2>&1 &`로 띄웁니다.

## 결과 폴더

```
<out>/
├── combined.html     통합 보고서
├── combined.json     실행한 지표 목록과 --truth 경로 (report 명령이 다시 읽음)
├── m1/               M1 결과 폴더: 단독 실행과 구조가 같음, report.html 포함
├── m2/               M2 결과 폴더
└── m3/               M3 결과 폴더
```

`m1/`~`m3/`은 단독 실행의 `--out` 폴더와 똑같습니다. 그래서 지표별 명령을 그대로 쓸 수 있습니다.

```bash
python -m pipelines.m2_local report --out work/combined_smoke/m2    # M2 보고서만 다시 만들기
python -m pipelines.m2_local status --out work/combined_smoke/m2
```

## 다른 명령

```bash
python -m pipelines.combined status --out work/combined_smoke    # 지표별 진행 상황
python -m pipelines.combined report --out work/combined_smoke    # 보고서 4개를 다시 만듦 (평가는 안 함)
python -m pipelines.combined report --out work/combined_smoke --truth other.html   # 정답 파일만 바꿔서
```

**이어서 실행하기:** 중간에 끊기면 **같은 명령을 같은 `--out`으로** 다시 실행합니다. 결과 파일이 있는 쌍은 지표마다 건너뜁니다. 결과에 영향을 주는 설정이 처음과 다르면 그 지표는 "was run with different settings"로 멈추고, 나머지 지표는 계속 진행합니다. 규칙은 [단독 실행의 이어서 실행하기](../README.md)와 같습니다.

## 통합 보고서 읽기

`<out>/combined.html`을 브라우저로 엽니다. 이미지는 상대 경로로 연결되므로 결과 폴더와 입력 폴더를 함께 옮겨야 그림이 보입니다.

**맨 위 줄:** 지표별 평균 점수, fail 수, 오류·대기 수가 나옵니다. 정답이 있으면 전체 놓침·과잉 수도 나옵니다.

**왼쪽 · 문서 목록**
- 문서마다 `M1 0.70 · M2 0.13 · M3 1.00` 칩이 붙습니다. 초록은 pass, 빨강은 fail, 진한 빨강은 평가 오류, 회색은 대기 또는 미실행입니다.
- 필터: 하나라도 fail, 지표별 fail, 모두 pass, 오류·대기, 정답과 불일치(정답이 있을 때).
- 정렬: 입력 순, 최저 점수 순, 결함 많은 순.
- 검색: 문서 ID, 서식 이름, 결함 설명, 정답 변경 설명.

**가운데 · 원본과 생성본**
- 왼쪽이 원본, 오른쪽이 생성본입니다. 결함 위치를 지표별 색으로 그립니다. <span style="color:#7a3db8">M1 보라</span>, <span style="color:#d4540f">M2 주황</span>, <span style="color:#0b7285">M3 청록</span>, 정답 회색 점선입니다.
- 점선 상자는 평가기가 판단하지 못한 곳입니다. 규칙상 결함으로 셉니다.
- 상단 체크박스로 지표별 표시를 켜고 끕니다. 여러 쪽이면 쪽 버튼으로 넘깁니다.
- 상자나 오른쪽 항목을 누르면 그 위치만 남기고 확대합니다. 다시 누르거나 Esc를 누르면 모두 보기로 돌아갑니다.

**오른쪽 · 지표별 결과**
- 지표마다 판정, 종합점수, 결함 수, 세부점수(결함 수)가 나옵니다. M1은 A 필드·B 구조·B 기록, M2는 A 라벨·B 셀 구조, M3는 A 위치·B 배치입니다.
- 그 아래는 결함 목록입니다. 번호는 지표별 보고서의 "페이지 요약" 번호와 같습니다. 하나의 번호에 여러 결함이 묶일 수 있습니다(예: M2는 영역 하나가 번호 하나).
- 평가 오류면 `error.txt`의 첫 줄이 나옵니다.
- "상세 리포트 ↗"를 누르면 지표별 보고서의 해당 문서로 갑니다.

**정답(`--truth`)이 있을 때**
- 세부점수 옆에 정답 예상과 판정이 붙습니다. 판정 규칙은 [common/validate.py](../common/validate.py)와 같습니다.

  | 표시 | 뜻 |
  |---|---|
  | 하락 → 맞음 | 결함을 의도했고 결함이 잡힘 |
  | 하락 → **놓침** | 결함을 의도했는데 결함 0건 |
  | 유지 → **과잉** | 바뀌지 않아야 하는데 결함이 잡힘 |
  | 조건부 → 참고 | 연쇄 영향이 있을 수 있어 판정하지 않음 |
  | 미측정 | 그 지표의 결과가 없음 (오류·대기·미실행) |

- "정답 변경" 블록에 의도한 변경 목록이 나오고, 페이지 위에 회색 점선으로 그려집니다.
- 정답은 **문서 ID로만** 맞춰 봅니다. 원본·생성 폴더와 같은 데이터셋의 정답을 넘겨야 합니다. 예를 들어 `datasets/general_data` 결과에 `dataset_v3` 정답을 붙여도 오류는 나지 않지만, 내용이 다른 문서끼리 맞춰 보게 되어 판정이 틀립니다.
- 정답의 예상은 데이터를 만들 때 세운 가설입니다. 놓침·과잉이 곧 지표의 오류라는 뜻은 아닙니다. 지표별 보고서에서 근거를 확인합니다.

## 참고

- 생성본이 HTML이면 지금은 지표마다 PNG 렌더링을 따로 합니다. 이미지 입력이면 해당이 없습니다.
- M4, M5는 아직 파이프라인이 없어 포함하지 않습니다.

## 코드

| 파일 | 하는 일 |
|---|---|
| [`__main__.py`](__main__.py) | `run`, `report`, `status` 명령 |
| [`metrics.py`](metrics.py) | 실행할 지표 목록. 지표마다 측정 함수, 결과 파일 이름, 보고서 함수, `page_items`(결함 위치 항목)를 등록 |
| [`build.py`](build.py) | 세 결과 폴더와 정답을 읽어 `combined.html`의 데이터를 만듦. 정답 좌표(1120×1584 px)를 지표와 같은 0~1000 좌표로 바꿈 |
| [`template.html`](template.html) | 통합 보고서 화면. `__DATA__` 자리에 데이터가 들어감 |
| [`tests/test_combined.py`](tests/test_combined.py) | 모델 없이 가짜 지표로 실행, 일부 지표만 실행, 이어 실행, 오류 표시, 정답 판정을 확인 |

새 지표를 넣으려면 그 지표의 `report.py`에 `collect`, `overall_of`, `page_items`, `NAMES`를 두고 `metrics.py`의 `METRICS`에 한 줄 추가합니다.
