# legacy

개발 과정에서 생긴 이전 체계의 코드·실험·문서·보고서를 모아 둔 곳이다. **현행 평가(M1–M5 스킬과 파이프라인)는 이 폴더를 읽지 않는다.** 재현이나 과거 근거 확인이 필요할 때만 본다. 의사결정 기록은 여기가 아니라 [history/](../history/README.md)에 있다.

| 경로 | 내용 | 원래 위치 |
|---|---|---|
| `code/docgen_eval_scripts/` | 구 7지표 실행기(score7, metrics7)와 현행 엔진으로 넘겨 주는 호환 래퍼 | `skills/docgen-eval/scripts` |
| `code/legacy_u2/`, `code/legacy_unified_eval/` | 구 U2·unified 지표 코드와 인수인계 | `history/legacy_*` |
| `docs/` | U2 설계·논문·비판, 구 M4–M6 명세, 7지표 명세 | `docs/` |
| `experiments/` | U2, M4 grid v9, M5, M6 등 옛 실험 8개 | `experiments/old` |
| `reports/` | 구 비교 보고서 | `reports/legacy_*`, `reports/archive_u2_report.html` |
| `datasets/` | 2026-12-02 검증 자료와 이전 카탈로그 | `datasets/validation_20261202`, `history/dataset_catalog_before_20261202` |
| `tests/` | 위 구 코드를 검증하던 테스트 | `tests/` |

## 구 테스트 실행

구 코드는 `PYTHONPATH`가 필요하다. 저장소 루트에서 실행한다.

```
PYTHONPATH=legacy/code/docgen_eval_scripts python -m pytest legacy/tests
```

호환 래퍼(`m1_semantic.py`, `m4_*.py`, `m6_layout.py`)는 `skills/`의 현행 엔진을 호출하므로, 스킬 폴더 구조를 바꾸면 이 래퍼도 함께 고쳐야 한다.
