# 이전 실험 이력 (요약)

현행 지표는 [metrics.md](metrics.md)에, 현행 검증은 [u2_paper.md](u2_paper.md)에 있다. 아래 실험의 문서, 코드, 자료는 이 브랜치에서 지웠다. 원본은 모두 보관 브랜치 **`archive/pre-cleanup-2026-12-01`**(커밋 b5d6314)에 그대로 있다. 경로는 그 브랜치 기준이다.

| 차수 | 무엇을 했나 | 남은 교훈 (현행에 반영된 곳) | 보관 위치 |
|---|---|---|---|
| expA v1–v3 | 추적값 서식으로 필드 보존·관계·내구성·배치 거리 첫 구현. 2차원 격자 Ĝ(GriTS_Top) 도입 | 판독기가 라벨을 다르게 적으면 짝짓기가 깨진다 (→ 카탈로그 판독, M1) | `docs/expA_design.md`, `expA_results*.md` |
| v4–v6 | 짝짓기 재설계, 렌더 픽셀 검증 | DOM 검사만으로는 화면 잘림을 확신할 수 없다 (→ M3 상자 판독) | `docs/expA_fidelity_v4.md`, `expA_metric_audit_v5.md`, `expA_pixel_validation_v6.md` |
| v7 | 지표별 높음·낮음·함정 변형(알려진 그룹) | 연회색 괘선에서 Ĝ = 0, 값만 바꿔도 다양성이 변함 (→ M5 관문) | `docs/expA_v7_*.md`, `expA/data/*/v7/` |
| v8 | 짝짓기 DP, 선 검출 v8, 가변 표(행·열 확장) 추적값 OCR | 반복 행은 행 단위 정렬이 필요하다 (→ `reconcile`) | `docs/expA_v8_*.md`, `expA/tools/variable_*` |
| v9 | 실물 하나은행 3종·정부 3종, 생성기 3개, opus 판정자 | 가설 6개 모두 실패. 판독 잡음이 생성기 간 차이보다 크다. 판정자 자기 선호 가능성 | `docs/expA_v9_*.md`, `expA/data_v9/` |
| 여섯 지표 보고서 | FUNSD·국내 서식 28개 카드, 문서 전체 구조 지표 추가 (다른 세션 작업) | 국소 카드 1–4칸으로는 희석·연쇄 실패가 드러나지 않는다 | `reports/`, `experiments/*` (u2 제외) |
| unified-v1 | VLM 판독 + Python 계산 SKILL, 여섯 지표 `metrics.py` | 탐침 14개로 계산식 문제 확인 → u2 | [unified_v1_review.md](unified_v1_review.md), `skills/docgen-eval/scripts/run_eval.py` |
| u2 (현행) | 일곱 지표 `metrics7.py`, 계산식·스킬 절차 분리 검증, 확인 세트, M4 3차 | [u2_paper.md](u2_paper.md), [u2_critique.md](u2_critique.md) | 이 브랜치 |

보관 브랜치 받기:

```bash
git fetch origin archive/pre-cleanup-2026-12-01
```
