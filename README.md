# eval_docgen: 생성 서식(HTML 템플릿) 평가 지표

[여섯 지표 이미지 대조 보고서](paper/six_metric_gallery/index.html)에는 각 지표의 기대 반응과 실측 사례가 들어 있다. 원본 대비 문서 전체 구조는 독립 구역 판독을 제공하면 채점할 수 있다. [채점과 재현 방법](paper/six_metric_gallery/README.md)

현재 채점기의 변경 사항과 실물 대조 재실험은 [생성 결과의 변화와 지표 반응](docs/current_metric_controls.md)에 정리했다. 아래 v9 수치는 당시 구현의 결과다.


예시 문서 그림 하나에서 생성기가 만든 HTML 서식들이 **KIE 학습 데이터 생성기로 쓸 만한지**를 사람·정답 없이 점수로 내는 지표와, 그 지표가 제대로 재는지 확인한 실험 기록.

## 먼저 읽을 것

1. [docs/metrics_spec.md](docs/metrics_spec.md): 다섯 지표의 정의, 계산 명령, 해석, 현재 사용 가능 여부.
2. [docs/expA_v9_results.md](docs/expA_v9_results.md): **실물 하나은행·정부 서식 검증 — 아직 생성 성능 평가에는 못 씀** (원인과 고칠 순서).
3. [docs/expA_v8_results.md](docs/expA_v8_results.md): 합성 사례 결과 (v7 실패 수정 재확인 + 가변 표). 일부러 좋게·나쁘게 만든 서식으로 확인한 [v7](docs/expA_v7_results.md) 도 함께.
4. [docs/training_data_selection.md](docs/training_data_selection.md): 점수로 학습 후보를 고르는 규칙과 학습 효과 실험(실험 B) 설계.

## 다섯 지표와 현재 상태 (v8 합성 사례 기준 — 실물 서식에서는 v9 참고)

| 지표 | 축 | 고정 영역 | 가변 표 (행·열 확장) |
|---|---|---|---|
| 필드 보존 | 충실도 | 조건부 사용 가능 (재판독 0.96–1.00, 영문 병기 라벨 주의) | V1: 추적값 누락·중복 0개 |
| 필드–값 관계 보존 | 충실도 | 사용 가능 | V2: 건·열 위치 |
| 내구성 (값 칸 + 쪽 관문) | 생성 능력 | 사용 가능 | V3: 쪽마다, 쪽 수 증가는 정상 |
| 다양성 (배치 거리) | 다양성 | 같은 값으로 채운 렌더끼리만 | 건수가 다르면 비교 안 함 |
| 표 구조 Ĝ (보조 Ŝ) | 생성 능력 | 사용 가능, 회전 워터마크 주의 | V5: 서식 규칙 점검 (Ĝ 쓰지 말 것) |

## 빠른 사용

```bash
pip install numpy opencv-python-headless pillow beautifulsoup4 apted pytesseract   # + apt install tesseract-ocr (가변 표)
python expA/tools/score_template.py --template t1.html --source-png example_p1.png \
  --source-read example_read.json --template-read t1_read.json \
  --peers t2.html t3.html --chromium <chromium 실행 파일> --output t1_scores.json
python -m unittest discover -s expA/tools -p 'test_*.py'
```

판독 JSON 은 VLM 에 [expA/prompts/reader_fidelity_v5.md](expA/prompts/reader_fidelity_v5.md) 를 주고 그림만 읽혀 얻는다 ([명세 1절](docs/metrics_spec.md#1-준비)).

## 폴더

| 경로 | 내용 |
|---|---|
| `docs/` | 설계(사전 등록)와 결과. `expA_design.md` → `expA_results*.md` → v4–v8 순 |
| `expA/tools/` | 지표 구현과 실험 스크립트. 현행 지표: `fidelity_v8.py`(+`fidelity_v5.py` 별칭), `render_audit_v5.py`, `evaluate_v5.py`(`robust`), `layout_v5.py`, `grid2d.py`, `structure.py`. 묶음 실행: `score_template.py` |
| `expA/prompts/` | 판독기·생성기 지시문 (현행 판독기: `reader_fidelity_v5.md`) |
| `expA/data/<form>/` | 실험 서식 5종: 원본 `I.html`, 정답 `truth.json`, 조작본 `syn_*.html`, 생성물 `gen_*/`, v7 변형 `v7/` |
| `expA/reads_v7/`, `expA/reads_v8/` | v7·v8 판독 결과 (`key.json` 이 문서 번호 ↔ 변형 대응) |
| `expA/data_v8/` | 가변 표 사례 (카드명세서·연도표, `card_c2`·`yearly_c2` 가 최종 확인 세트), 쪽 그림은 다시 만들 수 있음 |
| `expA/results*.json` | 각 차수 원자료 |

## 작업 원칙

가설과 기준을 측정 전에 커밋하고(사전 등록), 틀릴 경우를 일부러 넣어(함정 변형) 확인하며, 결과를 본 뒤 바꾼 것은 "사후"로 표시해 남긴다. 사후 진단으로 고친 규칙은 새 자료로 다시 확인하기 전에는 통과로 치지 않는다.
