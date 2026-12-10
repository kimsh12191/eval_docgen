# 스킬(지표)별 측정 타당성 검증 (2026-12-02)

계산식·스킬 문서는 수정하지 않은 독립 검증이다. 입력은 [datasets/validation_20261202](../../datasets/validation_20261202/README.md).

| 파일 | 내용 |
|---|---|
| [validation_report.md](validation_report.md) | 전체 결과: 평가 가능 여부, 지표별 목적·측정·정상/실패 사례·타당성·수정 우선순위, 재현 명령 |
| [failure_cases.json](failure_cases.json) | 반례와 동작 사례(입력, 실제 점수, 기대 판정, 원인, 이미지 경로) |
| [comparison.html](comparison.html) | 원천·생성 이미지와 점수 비교(저장소 상대 경로 이미지). `comparison_embedded.html` 은 이미지를 내장한 단일 파일 |
| [PREREGISTRATION.md](PREREGISTRATION.md) | 측정 전 가설과 기각 조건(커밋 dd2dabf) |
| `reads/` | 맹검 판독 원본. `m1/`, `m2/`, `m3/`, `m2map/`(표 대응). 수정하지 않음 |
| `results/` | 계산기 출력과 분석(`analysis.json`, `m1_failure_diagnosis.json` 등) |
| `reviewer_judgments.json` | 검토자(Claude, 사람 아님, 비맹검)의 3단계 판정 |
| `blind_key.json`, `jobs.json`, `prompts/` | 맹검 ID 대응, 판독 작업 목록, 판독 지시문 |
| `scripts/` | 렌더, 프로브, 채점 호출, 분석, 보고서 생성 |
| `figures/` | 원천·F·R·Q 나란히 보기 |

`blind/*.png` 는 `datasets/` 이미지의 무작위 ID 사본이며 `scripts/build_jobs.py` 가 다시 만든다(Git 제외).
