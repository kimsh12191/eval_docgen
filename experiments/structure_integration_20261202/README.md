# 최신 M4/M6 통합 실행 검증

기준 커밋: `357daf191a80a0af8cb96ddb86873fea8d246d03`.

- [검증 요약](verification.json): 비구조 지표 67개 판독 결과 일치, 유지 함수 AST 일치, 기존 구조 결과 재현.
- [18개 결과](results.json): M4 Topology/Geometry와 훼손 감점 하한/상한·coverage·범위, M6 Layout IoU.
- [현행 테스트](current_tests.log): 61개 통과. `tests/test_structure_integration.py`는 저장된 18개 사례마다 M4 CLI, M6 CLI, 통합 CLI를 실제 실행하고 전체 구조 결과 JSON을 비교한다.
- [과거 U2 구조 테스트](legacy_structure_tests.log): 2개 통과.
- [과거 v1 테스트](legacy_v1_tests.log): 7개 통과.
- [기존 반례](known_probes.log): 14개 테스트, 실패 항목 15건. 이번 변경에 결함 수정은 포함하지 않았다.

외화송금은 grid_reads.json만으로 후기 감사의 모든 구역을 재현할 수 없다. 해당 실험의 run_effective.py에 저장된 추가 구역 관찰을 AST literal로 읽어 범위를 복원했다. 판독을 새로 만들거나 없는 훼손 근거를 버리지 않았다.

검증은 기존 이미지 판독의 계산/CLI 재현이다. 새 이미지 재판독, Reader 반복성 검증, KIE 학습 효과 검증은 수행하지 않았다.
