# 지표 파이프라인

지표마다 모델이 하는 일을 정해진 호출로 나누고, 계산은 Python이 합니다. 모든 지표가 같은 입력, 같은 명령, 같은 모델 설정을 씁니다.

| 폴더 | 내용 |
|---|---|
| [m1_semantic/](m1_semantic/README.md) | M1 Semantic: 업무 필드와 관계 보존 |
| `m2_local/` | M2 Local: 표·KV 영역의 국소 배치와 물리 셀 구획 보존 (작업 중) |
| `common/` | 지표 공통 코드 |

## 공통 사용법

```bash
export DOCGEN_VLLM_BASE_URL=http://<vllm-host>:<port>/v1
export DOCGEN_VLLM_MODEL=<model-name>
python -m pipelines.<지표> run --backend openai_compatible --src-dir src/ --gen-dir gen/ --out work/run1
```

- 입력은 원본 폴더(`src`)와 생성 폴더(`gen`)이고, 이름이 같은 문서끼리 짝입니다. 규칙은 [M1 README의 입력 폴더 준비](m1_semantic/README.md#2-입력-폴더-준비)와 같습니다.
- `--ids`, `--ids-file`로 일부만 돌릴 수 있고, 같은 `--out`으로 다시 실행하면 끝난 쌍은 건너뜁니다.
- 결과는 `<out>/report.html`에서 봅니다. `python -m pipelines.<지표> report --out <out>`으로 보고서만 다시 만듭니다.
- 예전 환경변수 이름(`M1_VLLM_BASE_URL`, `M1_VLLM_MODEL`, `M1_ANTHROPIC_MODEL`, `M1_CHROMIUM_PATH`)도 계속 읽습니다.

## 공통 코드 (`common/`)

| 파일 | 역할 |
|---|---|
| `cli.py` | 명령줄(`run`, `report`). 지표는 측정 함수, 결과 파일 이름, 보고서 함수만 넘김 |
| `pairs.py` | 원본·생성 폴더를 이름으로 짝지어 쌍 목록으로 바꿈 |
| `render.py` | HTML 입력을 PNG로 렌더 |
| `runner.py` | 쌍을 차례로 측정하고, 이어서 실행할 수 있게 상태를 관리 |
| `adapter.py` | 모델 호출. 백엔드 교체는 이 파일만 고칩니다 |
| `htmlkit.py` | 보고서 공통 스타일, 정렬·필터 스크립트, 이미지 표시 |

## 테스트

```bash
python -m pytest -q pipelines
```
