# M1 학습데이터 평가 기준 전환 — 2026-12-03

후속 사용자 수정: contract를 외부 필수 입력으로 요구하지 않는다. 스킬이 소스 이미지와 생성 HTML을 분석해 source_fields.json, html_analysis.json, contract_derivation.json과 내부 contract.json을 만들고, 후보를 실제 렌더한 뒤 독립 판독한다. 소스에서 확인된 주요 필드가 HTML에 없더라도 required 기준에서 빼지 않는다. 반복 평가에서는 소스/과제 기준을 재사용한다. 준비 과정의 중요 미확인은 preparation.json에 남기고 전체 통과를 주장하지 않는다.

실제 학습 라벨이 없을 때 HTML의 명시적 필드–값 바인딩을 주석으로 추출할 수 있으나 html_declared 출처를 보고한다. 일반 DOM 텍스트나 이미지 판독값을 라벨로 꾸미지 않는다. 스킬의 외부 입력과 계산기의 내부 --contract 인터페이스를 구분했다. 자동 VLM/렌더 Python 명령을 추가한 것은 아니다. 이번 절차 수정 후 M1 44개 테스트 재통과, git diff --check 통과.

사용자 요청에 따라 원천 전체 보존 대신 생성 조건의 필수 의미 구조와 이미지–라벨 일치를 평가하도록 M1 기본 스킬을 변경했다. 값·행 수·순서·배치 변경 자체는 감점하지 않는다. 체크박스 상태·빈칸·위치 검사는 선택 범위다.

--contract 경로, training_semantic.py, contract 예시, Reader/명세/스킬 절차를 추가·수정했다. 기존 --expected와 Python score()/catalog() 결과는 호환용으로 보존했다. 구 명세와 Reader는 legacy_* 문서로 보존했다. 다른 지표 엔진은 변경하지 않았다.

필수 구조와 이미지–라벨 F1은 별도 결과이며 평균하지 않는다. 필수 필드가 양쪽에서 빠지면 F1=1일 수 있어 전체 consistency를 함께 확인해야 한다. 라벨 없는 검사는 not_run/unknown. 불완전 증거는 최종 score=null.

검증: M1 기존 29개 + 신규 행동/CLI 15개, 총 44개 통과. 전체 회귀 130개는 python -X utf8 -m unittest discover -s tests -p 'test_*.py'로 통과. 기본 Windows cp949 실행은 기존 테스트의 encoding 미지정 read_text() 때문에 4개 오류가 있어 UTF-8 모드로 재실행했다.

실제 이미지 판독 타당성은 이번 변경에서 검증하지 않았다. 자동 익명 행 정합, 임의 행 수/순서/고정값 제약, 업무 계산식 검사는 구현 범위 밖이다. 후보별 레코드 ID와 라벨 대응은 독립 증거로 정하고 모호하면 incomplete로 남겨야 한다. M4/M5 고정 입력 보존 관문은 별도 재검증한다. 기존 검증 보고서는 과거 모드의 결과로 보존한다.
