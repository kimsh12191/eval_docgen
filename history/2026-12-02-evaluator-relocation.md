# 1차 평가 코드 폴더 정리 — 2026-12-02

- 기준: `exp-a/u2-gpt-followup` @ `d75ac3c6f9042641aacb04ae1fc8ad349402ba2a`.
- 범위: 루트 `unified_eval/` 정리 및 평가 절차와 코드의 위치 통합. 브랜치 삭제는 사용자가 수행한다.
- 계산식 변경, 최신 M4/M6의 통합 기본값 전환, 알려진 오류 수정은 포함하지 않았다.

## 변경

| 기존 | 현재 |
|---|---|
| `unified_eval/` 현행 Python 코드 | `skills/docgen-eval/scripts/` |
| `unified_eval/*_prompt.md`, 라이선스 | `skills/docgen-eval/references/` |
| `unified_eval/test_*.py` 현행 테스트 | `tests/unit/` |
| 과거 `metrics.py`, `test_metrics.py` | `history/legacy_unified_eval/` |
| 과거 계산기에 섞여 있던 공용 함수 | 현행 `scripts/schema.py` |

`metrics.py`는 U2 이전 계산을 담고 있어 현행 경로에서 제거했다. 현행 계산기에서 사용하는 load/dump/index/box/validate만 `schema.py`로 분리했다. 과거 코드와 테스트 원문은 보존했다. `metrics7.py`의 미사용 load/dump import도 제거했다.

read.py는 이웃 references 폴더에서 프롬프트를 읽는다. 기존 실험 스크립트, 현행 명세/README/SKILL, 현재 인수인계 및 살아 있는 문서 링크를 새 위치에 맞췄다. 기존 CLI 인수는 그대로이며 파일 경로만 달라졌다. 오래된 경로에 중복 코드나 호환 래퍼를 남기지 않았다.

## 검증

[원시 로그와 결과](../experiments/evaluator_relocation_20261202/README.md).

- 기존 테스트 62개 = 현행 55개 + 과거 7개. 전부 통과.
- 이동한 score7/catalog 명령과 reader의 프롬프트 로딩 검증 2개 추가. 현행 테스트 총 57개 통과.
- U2 저장 판독 67개: 이동 전후 전체 점수 JSON 동일. 항목별 SHA-256을 저장했다.
- 7개 계산/CLI 파일: import와 모듈 설명문을 제외한 AST 동일. 공용 함수의 AST도 원본과 동일.
- M4 기존 18개: 보존 요약의 소수 6자리까지 일치.
- M6 기존 18개: 최대 점수 차이 5.55e-16. 원본 이미지 재판독이 아닌, 기존 판독 재계산이다.
- G1–G7 반례 14개에서 실패 항목 15건을 재확인했다. 정리 과정에서 생긴 실패가 아니며 이번에 고치지 않았다.
- 기존 데이터, 이미지, HTML, 점수 결과, 보존 패키지는 수정하지 않았다.

## 다음 작업

최신 M4 Geometry/M6 Layout 계산을 통합 명령의 기본값으로 바꾸는 일과 M2/M3/M5/M7 결함 수정은 각각 별도 변경으로 진행한다. 폴더 정리 성공을 지표 타당성 검증 완료로 해석하지 않는다.
