# eval_docgen: 생성 서식(HTML 템플릿) 평가 지표

예시 문서 그림 하나에서 생성기가 만든 HTML 서식들이 **KIE 학습 데이터 생성기로 쓸 만한지**를 사람·정답 없이 점수로 내는 지표와, 그 지표가 제대로 재는지 확인한 실험 기록.

## 먼저 읽을 것

1. [docs/metrics_spec.md](docs/metrics_spec.md): 다섯 지표의 정의, 계산 명령, 해석, 현재 사용 가능 여부.
2. [docs/expA_v7_results.md](docs/expA_v7_results.md): 일부러 좋게·나쁘게 만든 서식으로 지표를 확인한 최신 결과.
3. [docs/training_data_selection.md](docs/training_data_selection.md): 점수로 학습 후보를 고르는 규칙과 학습 효과 실험(실험 B) 설계.

## 다섯 지표와 현재 상태 (v7)

| 지표 | 축 | 상태 |
|---|---|---|
| 필드 보존 | 충실도 | 사용 불가: 짝짓기 규칙 수정 후 재검증 필요 |
| 필드–값 관계 보존 | 충실도 | 사용 가능 |
| 내구성 (값 칸 + 쪽 관문) | 생성 능력 | 사용 가능 |
| 다양성 (배치 거리) | 다양성 | 같은 값으로 채운 렌더끼리 비교할 때 사용 가능 |
| 표 구조 Ĝ (보조 Ŝ) | 생성 능력 | 괘선이 진할 때 사용 가능, 연회색 괘선은 못 봄 |

## 빠른 사용

```bash
pip install numpy opencv-python-headless pillow beautifulsoup4 apted
python expA/tools/score_template.py --template t1.html --source-png example_p1.png \
  --source-read example_read.json --template-read t1_read.json \
  --peers t2.html t3.html --chromium <chromium 실행 파일> --output t1_scores.json
python -m unittest discover -s expA/tools -p 'test_*.py'
```

판독 JSON 은 VLM 에 [expA/prompts/reader_fidelity_v4.md](expA/prompts/reader_fidelity_v4.md) 를 주고 그림만 읽혀 얻는다 ([명세 1절](docs/metrics_spec.md#1-준비)).

## 폴더

| 경로 | 내용 |
|---|---|
| `docs/` | 설계(사전 등록)와 결과. `expA_design.md` → `expA_results*.md` → v4–v7 순 |
| `expA/tools/` | 지표 구현과 실험 스크립트. 현행 지표: `fidelity.py`, `fidelity_v5.py`, `render_audit_v5.py`, `evaluate_v5.py`(`robust`), `layout_v5.py`, `grid2d.py`, `structure.py`. 묶음 실행: `score_template.py` |
| `expA/prompts/` | 판독기·생성기 지시문 (현행 판독기: `reader_fidelity_v4.md`) |
| `expA/data/<form>/` | 실험 서식 5종: 원본 `I.html`, 정답 `truth.json`, 조작본 `syn_*.html`, 생성물 `gen_*/`, v7 변형 `v7/` |
| `expA/reads_v7/` | v7 판독 결과 (`key.json` 이 문서 번호 ↔ 변형 대응) |
| `expA/results*.json` | 각 차수 원자료 |

## 작업 원칙

가설과 기준을 측정 전에 커밋하고(사전 등록), 틀릴 경우를 일부러 넣어(함정 변형) 확인하며, 결과를 본 뒤 바꾼 것은 "사후"로 표시해 남긴다. 사후 진단으로 고친 규칙은 새 자료로 다시 확인하기 전에는 통과로 치지 않는다.
