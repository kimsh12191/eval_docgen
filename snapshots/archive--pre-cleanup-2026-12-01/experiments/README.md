# 대조 실험과 재현 자료

현재 결과는 [여섯 지표 이미지 대조 보고서](../reports/README.md)에 정리했다. 이 폴더에는 보고서의 근거가 되는 대조군, 이전 검증과 탐색 실험의 코드·결과 JSON이 있다.

| 찾는 내용 | 기록 |
|---|---|
| 초기 퇴직연금·건축물대장 6조건 대조 | [실험과 결과](six_controls_report.md) · [결과 JSON](six_controls_results.json) |
| 계산 수정 후 동일 대조군 재실행 | [수정과 결과](metric_retest_report.md) · [결과 JSON](metric_retest_results.json) |
| FUNSD, 국내 정부·금융 양식으로 확대 | [실험 전 기준](validation_v3_protocol.md) · [결과](diverse_controls_report.md) · [결과 JSON](diverse_controls_results.json) |
| 문서 전체 구조의 구역 주석과 최종 사례 | [보고서 재현](../reports/reproduce.md) · [구역 주석과 점수](../reports/structure-results.json) |
| 기존 실물 렌더를 이용한 초기 재평가 | [검증 계획](validation_protocol_v2.md) · [초기 결과](validation_v2_pilot.md) |
| 내부 실행에 사용할 생성 조건 | [DeepSeek 생성 요청서](deepseek_generation_request.md) |

## 자료와 환경

FUNSD는 [공식 배포본](https://guillaumejaume.github.io/FUNSD/dataset.zip)을 사용했다. ZIP의 SHA-256은 `c31735649e4f441bcbb4fd0f379574f7520b42286e80b01d80b445649d54761f`다. 정부·금융 PDF와 템플릿은 [document_gen의 고정 커밋](https://github.com/kimsh12191/document_gen/tree/441ac5ea333ed19129725127b69ef767fba493e6)에서 가져왔다. 저장소에 포함된 개별 사례에 대해서는 각 결과 문서에 재실행 명령이 있다.

검증은 Python 3.12, Chromium, Tesseract 및 Poppler에서 실행했다. Python 패키지 버전은 [requirements.txt](requirements.txt)에 있다. 스크립트는 저장소 루트에서 `PYTHONPATH=expA/tools`를 설정해 실행한다.
