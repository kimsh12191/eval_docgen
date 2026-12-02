# eval_docgen: 생성 서식 평가 지표

생성기가 원본 문서 그림을 보고 만든 HTML 서식을 평가한다. 목적은 그 서식이 **KIE 학습 데이터 생성기로 쓸 만한지**를 사람 정답 없이 점수로 내는 것이다. VLM이 그림을 읽어 JSON을 만들고, Python이 점수를 계산한다.

> **새 세션 / 모델 인수인계:** 먼저 [history/README.md](history/README.md)와 [history/HANDOFF.md](history/HANDOFF.md)를 읽는다. GPT의 후속 코드 검토에서 G1–G7 false-pass 위험이 발견되었다. 아래 U2 상태표는 Claude의 기존 실험 판정이며 최종 승인 상태가 아니다. 현재 자동 학습데이터 승인에 사용하지 않는다. 작업을 끝낼 때 history/에 세션 기록을 추가한다.

## 현재 상태 (u2 — Claude 실험 당시)

| 지표 | 상태 | 쓸 때 조건 |
|---|---|---|
| M1 필드 보존 | 사용 가능 | 복합 칸 분리(`reconcile`) 필수 |
| M2 필드–값 관계 | 사용 가능 | 반복 행 정렬 필수, 빈 서식은 값을 채운 사본으로 |
| M3 렌더 내구성 | 사용 가능 | 픽셀 판독(상자 판독)과 정상·긴 값 두 벌 렌더 필요 |
| M4 표 세부 구조 | **사용 불가** | VLM 셀 판독 잡음이 구조 변화와 같은 크기. 재설계 필요 |
| M5 배치 다양성 | 조건부 | 생성기 manifest 좌표 필수. M1·M2·M7 관문을 통과한 경우만 |
| M6 문서 구조 | 사용 가능 | 재현 의도에서만 |
| M7 주석–화면 일치 | 사용 가능 | 생성기 render manifest 필요 |

**이 판정의 범위.** 근거는 우리가 만든 조작 대조군 4종 서식이고, 지표마다 "변해야 하는" 사례가 4–10개다. 그 칸만 보면 스킬 절차는 30/39(77%)가 맞았다. 실제 생성기 출력과 사람 판정, KIE 학습 효과로는 아직 검증하지 않았다. 자세한 한계는 [docs/u2_critique.md](docs/u2_critique.md)에 있다.

## 먼저 읽을 것

1. [docs/metrics.md](docs/metrics.md): 일곱 지표의 정의, 입력, 실행 명령, 한계. **지표 정의는 이 문서에만 둔다.**
2. [docs/u2_critique.md](docs/u2_critique.md): 무엇을 증명하지 못했나, 다음 실험 설계.
3. [docs/u2_paper.md](docs/u2_paper.md): u2 실험의 절차와 결과. 그림 사례는 [docs/u2_report.html](docs/u2_report.html)에 있다.
4. [docs/training_data_selection.md](docs/training_data_selection.md): 점수로 학습 후보를 고르는 규칙과 학습 효과 실험(실험 B) 설계.
5. [docs/history.md](docs/history.md): 이전 실험(expA v1–v9, 여섯 지표 보고서, unified-v1) 요약과 보관 브랜치 위치.

## 공통 평가 자료

- [datasets](datasets/README.md): v1–v9, U2, 과거 이미지 증거와 공개 모델 raw 출력 전체; [대응표](datasets/pairs.csv), [통계](datasets/statistics.json). v9 원본 6종은 그중 한 평가셋이다.
- [reports](reports/README.md): 과거 이미지/HTML 보고서 보존 및 최신 M4/M6 보고서 링크.

## 폴더

| 경로 | 내용 |
|---|---|
| `skills/docgen-eval/SKILL.md` | 에이전트(GPT, Claude Code)가 따라 하는 평가 절차 |
| `unified_eval/` | 계산 코드. `metrics7.py`(일곱 지표), `score7.py`(실행), `boxes.py`(상자 판독), `read.py`(내부망 VLM 판독·카탈로그), 판독 지시문 2개, 시험 코드. `metrics.py`는 판독 JSON 검증과 unified-v1 탐침 재현용으로만 남김 |
| `experiments/u2/` | u2 실험 전체: 대조군(`forms/`), 원본(`sources/`), 판독(`reads/`), 결과 JSON, 재현 스크립트 |
| `experiments/unified_v1_review/` | u2로 이어진 unified-v1 계산식 탐침 14개 |
| `docs/u2_design.md`, `u2_confirm_design.md`, `u2_round3_design.md` | 사전 등록 문서. 측정 전 커밋 그대로 두며, 그 안의 경로는 당시 기준이다 |

## 빠른 실행

```bash
pip install pillow numpy beautifulsoup4 opencv-python-headless
```

```bash
python -m unittest discover -s unified_eval -p 'test_*.py'
```

전체 절차는 [SKILL.md](skills/docgen-eval/SKILL.md)를, 명령 옵션은 [metrics.md §4](docs/metrics.md#4-실행)를 본다.

## 작업 원칙

- 가설과 기준은 측정 전에 커밋한다(사전 등록).
- 결과를 본 뒤 바꾼 것은 "사후"로 표시하고, 새 자료로 다시 확인하기 전에는 통과로 치지 않는다.
- 지운 이전 자료는 보관 브랜치 `archive/pre-cleanup-2026-12-01`에 있다.
