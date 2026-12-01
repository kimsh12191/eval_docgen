# 2026-12-01~02 — 연구 흐름 복원 및 U2 검토

수행자: 이전 GPT 및 Claude Code 세션, 현재 GPT 기록 정리. 아래는 저장소 문서 및 이전 작업의 기록을 종합한 것이다. 기존 수치를 새로 재현한 것이 아니다.

## 1. 초기 여섯 지표

목표: 필드 보존, 필드–값 관계, 렌더 내구성, 표 세부 구조, 배치 다양성, 문서 전체 구조를 통해 학습용 생성 템플릿을 비교한다.

- expA v1–v9의 상세 경과는 [docs/history.md](../docs/history.md)를 참조한다. 원본 자료는 archive/pre-cleanup-2026-12-01에 보관되어 있다.
- [six-metric-report](https://github.com/kimsh12191/eval_docgen/tree/exp-a/six-metric-report/reports): 28개 카드. 주요 한계는 OCR 기반 필드 삭제 검출 24/47, oracle 관계 교환 46/46 대비 전체 OCR 0/46, 셀 분리에도 G=1.000, 실제 생성본 다양성 18/18 보류, 구역 교환 점수 0.967.
- 교훈: 계산식 타당성과 Reader 판독 능력을 따로 평가해야 한다. 평균화와 가변 분모로 오류가 가려진다.

## 2. GPT unified-v1

- [exp-a/unified-vlm-evaluator](https://github.com/kimsh12191/eval_docgen/tree/exp-a/unified-vlm-evaluator): VLM Reader→공통 JSON→Python 채점. 브라우저 없는 기본 경로와 SKILL.md를 추가했다.
- 사용자 제약: 원본 이미지 + 생성 HTML + 생성 이미지가 이미 주어짐. Chromium 없음. 모델/에이전트 교체 가능해야 함.
- 28개 기존 사례의 국소 재평가 보고서: [reports](https://github.com/kimsh12191/eval_docgen/tree/exp-a/unified-vlm-evaluator/reports). 25개 수치·3개 보류로 기록됐으나 실제 Python 실행 로그는 독립 확인되지 않았고, 전체 문서·맹검·사람 정답 검증도 아니므로 잠정값이다. 이 숫자를 검증 완료로 인용하지 않는다.
- 이전 보고서를 old/에 보존하고 이미지 내장 HTML을 제공했다(커밋 37014ea2d10b8dd4aef794a3f8d8d2284980ccf3).

## 3. Claude U2

- [exp-a/unified-v1-review](https://github.com/kimsh12191/eval_docgen/tree/exp-a/unified-v1-review), GPT 검토 기준 커밋 1817a690b9c6b4c03de32373c4a39045a490c03a.
- Observation: 이전 계산기의 구조·매칭 오류 및 VLM 좌표/셀 판독 잡음.
- Experiment: 사전 등록, 조작 대조군, 같은 그림 재판독, oracle/Reader 분리, 확인 세트, M4 3차. [설계](../docs/u2_design.md), [확인 세트](../docs/u2_confirm_design.md), [3차 설계](../docs/u2_round3_design.md).
- Changes: M7 주석–화면 일치 추가, manifest 기반 좌표/상자 판독, 반복 행·복합 칸 reconcile, M5 관문, M6 Kendall 및 구역 관계.
- Reported evaluation: 4종 서식, 변화 항목 30/39, 유지 항목 172/178. M4 변화 검출 1/5로 사용 불가. M5 7/10 조건부. M7 8/8 변화 검출. 별도 M3 적격 잘림 13/13. [실험](../docs/u2_paper.md), [자체 비판](../docs/u2_critique.md).
- Limits: 실제 생성기 자연 결함 및 사람 판정, KIE 학습 효과는 확인하지 않았다. U2 실행 결과는 Claude가 기록한 것이며 현재 GPT가 재실행한 것이 아니다.
- Decision: M7 유지. M4는 단순 셀 기하가 아니라 의미적 헤더/행 키/값 관계로 재정의하고 물리적 구조는 재현용 보조 지표로 분리하는 방향을 검토한다.

## 4. GPT U2 follow-up

- Observation: 정적 코드 검토에서 계산기 자체가 잘못된 결과를 통과시키는 반례 발견.
- G1: 소수점/부호 제거 및 CER near 정답 인정. G2: 누락 분모/빈칸 오류. G3: 정답값 기반 행 정렬 및 복합 칸 생성. G4: M7 미판독·의미 미확정 성공 처리. G5: M3 스트레스에서 사라진 칸 제외. G6: M5 관문 우회. G7: M6 누락 구역 및 M5 페이지 이동 미반영.
- Hypothesis: 위 반례를 고치면 Reader가 완벽하지 않아도 결함의 잘못된 승인 위험을 줄일 수 있다. 정상적인 표현 변경과 의미적으로 허용된 행 재배치가 지나치게 감점되는 역효과도 함께 검증해야 한다.
- Experiment prepared: [14개 테스트](../experiments/gpt_u2_followup/probes.py). [검토 문서](../docs/u2_gpt_followup.md).
- Status: 테스트 작성 및 Git 커밋 완료. 실행 및 공식 계산식 수정 미완료. 로컬 접근 제약으로 재현하지 못했다.
- Next decision: 반례 실제 실행 → 사전 등록한 수정 및 회귀 검증 → 의미적 M4 → 실제 생성기와 사람 판정 → 학습 실험. 자세한 순서는 [HANDOFF](HANDOFF.md).
