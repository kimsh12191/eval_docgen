# 2026-12-02 스킬 측정 타당성 독립 검증

- 계산식·스킬·명세는 변경하지 않았다. 새 합성 원천 8종과 후보 30개를 만들고(`datasets/validation_20261202/`) 맹검 판독 → 스킬 계산기 CLI 로 M1·M2·M3 를 채점했다.
- 사전 등록(`experiments/skill_validation_20261202/PREREGISTRATION.md`, dd2dabf) 대비 가설 15개 중 기각: H3(Q<F), H6(반복 행 연쇄), H9(M2 F>Q,R), H13(검토자 일치). 사후 추가: 원천 이미지 M1 기준선, 재판독 3건, H13 기준값.
- 핵심 반례: 원천 이미지도 consistency=fail(범위 밖 글자가 추가로 셈), 반복 행 1개 삭제 → 오류 52건(위치 ID), M2 표 인벤토리 불일치로 partial 이 잦음, M3 재판독 잡음 최대 0.14.
- 결과: `experiments/skill_validation_20261202/validation_report.md`, `failure_cases.json`, `comparison.html`.
- 미검증: 호스트의 스킬 자동 발견, 다른 모델 가족 판독, 실제 스캔, M1 box 모드, M5 stress.
