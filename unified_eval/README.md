# unified_eval: 계산 코드

지표 정의와 상태는 [docs/metrics.md](../docs/metrics.md)에 있고, 절차는 [SKILL.md](../skills/docgen-eval/SKILL.md)에 있다. 여기서는 파일 역할만 적는다. Python 표준 라이브러리에 Pillow(`boxes.py`)와 numpy(Vendi, 선택)가 필요하다. 평가기는 HTML을 실행하지 않는다.

| 파일 | 역할 |
|---|---|
| `metrics7.py` | 일곱 지표 계산과 `reconcile`(반복 행 정렬, 복합 칸 분리) |
| `score7.py` | 문서 하나를 채점하는 실행 명령. 입력이 없는 지표는 not_run으로 남긴다 |
| `boxes.py` | manifest 위치를 잘라 번호 붙인 상자 그림 만들기(`make`), 상자 판독을 필드 ID로 되돌리기(`collect`) |
| `reader_prompt.md` | 문서 판독 지시문(기준·후보 공통, schema_version 1) |
| `box_reader_prompt.md` | 상자 판독 지시문(M3·M7) |
| `read.py` | 내부망 OpenAI 호환 VLM으로 판독, `--catalog-only`로 카탈로그 생성 |
| `metrics.py` | 판독 JSON 검증(`validate`)과 공용 함수. 안의 여섯 지표 계산은 unified-v1 탐침 재현용이며 현행 점수로 쓰지 않는다 |
| `test_metrics7.py`, `test_metrics.py` | oracle 대조 시험 |

```bash
python -m unittest discover -s unified_eval -p 'test_*.py'
```
