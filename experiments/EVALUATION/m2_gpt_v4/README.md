# M2 GPT v4 — Local Spatial Structure Preservation

**Status:** experimental A/B region comparator implemented, image feasibility and score-only controlled tests performed; not final full-document validation. Official legacy default unchanged; opt-in candidate skill path.

- [TECHNICAL_REPORT.md](TECHNICAL_REPORT.md): 목적, 가설, 방법, 계산 결과, 반례, 채택/보류 사유
- [related_work.md](related_work.md): 선행연구와 재사용 범위
- [comparison.html](comparison.html): 원본/생성 실제 이미지 13 영역 및 25 통제 조건
- [visual_inputs.json](visual_inputs.json), [results/visual_pilot.json](results/visual_pilot.json): 직접 관측 및 새 점수
- [results/controls_01.json](results/controls_01.json), [02](results/controls_02.json), [03](results/controls_03.json): 기존 실제 HTML 렌더 통제 격자 재계산
- [fixtures.json](fixtures.json): 순수 위치 교환, 스케일, 반복, geometry 및 edge 테스트
- [results/summary.json](results/summary.json): 정량 결과 및 입력 blob SHA
- [m2_local_ab.cjs](m2_local_ab.cjs): 실행 코드
- [초기 v1 연구 및 사례집](../m2_gpt_v1/README.md), [M1 연구](../m1_gpt_v4/README.md)

결론: A는 의미 요소의 국소 위치, B는 세밀한 물리 셀 구획과 조건부 geometry. 평균하지 않는다. M2 낮음은 생성 오류를 의미하지 않는다. 13개 영역의 부분 판독과 25개 DOM 통제 결과는 별도다. 예시 이미지 파일은 기존 repo 경로를 그대로 참조(중복 없음).
