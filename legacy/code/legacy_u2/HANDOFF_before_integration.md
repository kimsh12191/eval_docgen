# 현재 인수인계 — 2026-12-02

## 연구 목적

원본 문서에서 생성한 HTML 서식이 실제 KIE 모델의 학습데이터 생성에 쓸 만한지 측정한다. 원본 복제 유사도만 높이는 것이 목적이 아니다. 필드·값·학습 주석이 올바르면서 레이아웃이 다양하고, 값이나 행·페이지 수가 바뀌어도 정상 렌더되는 템플릿을 확보한다. 장기적으로 지표가 생성기 선정 및 KIE 일반화 개선에 도움이 되는지 검증한다.

## 사용자 제약 및 작업 결정

- 기본 입력: 원본 이미지, 생성 HTML, 생성 이미지(이미 렌더된 모든 페이지). 내부망에는 Chromium이 없다. 평가 스킬이 브라우저를 설치하거나 HTML을 실행하면 안 된다.
- GPT / Claude Code / 내부망 Cline 또는 Relab+VLM 모두 동일 스킬을 사용한다. VLM은 실제 이미지의 근거를 JSON으로 판독하고 Python은 고정된 계산만 한다. 내부망 vLLM은 선택적인 Reader 경로이며, 실제 배포 모델의 이미지 지원 및 API 확인은 미완료.
- render manifest는 M7과 신뢰할 수 있는 M5 좌표를 위한 추가 입력이다. M3에는 별도 스트레스 렌더, M5에는 같은 입력의 복수 생성본이 필요하다. 없으면 N/A 또는 보류. HTML 정적 파싱으로 실제 렌더 좌표나 가시성을 증명하지 않는다.
- 원본 정답은 고정한다. 생성 값이나 행 수가 의도적으로 바뀌면 신뢰 가능한 생성 입력에서 기대 정답을 별도로 만든다. 생성 결과를 정답으로 사용하지 않는다.
- 지표들을 단순 평균하지 않는다. 학습 라벨 오류와 필드/값 오류를 먼저 차단하고, 그 뒤 다양성을 선별에 사용한다.

## 최신 구조 지표 설계 합의 (2026-12-02)

- [M4/M5/M6 설계 결정](2026-12-02-structure-metrics-decision.md): M4는 표 내부의 물리적 Local 재현도, M6는 문서 전체의 물리적 Global 재현도, M5는 의미적으로 유효한 생성본 집합의 다양성이다. Local/Global 구조 비교 함수를 재사용한다. Semantic Table Validity는 M1/M2/M7 선행 관문으로 다룬다. 이전 GPT의 M4 의미 중심 재설계 제안을 대체한다.
- M4 실험용 구현 완료: [단순 Grid/GriTS-Top](../docs/m4_grid.md), [실행 기록](2026-12-02-m4-grid-implementation.md). 로컬 합성 테스트 14/14 통과, Git blob 일치 확인. 기존 실물 6종 × 생성본 3개에 대한 단회 GPT 육안 판독 및 계산 실험 완료; 반복 판독·공식 구현 대조·통합 CLI 검증 미실행. G1–G7 안전성 수정은 계속 별도 과제다.

- 최신 [M4 Geometry/훼손 감점](../docs/m4_geometry.md), [실험 보고서](../experiments/m4_grid_v9/index.html), [세션 기록](2026-12-02-m4-geometry-damage.md). 실제 표 구조 훼손/누락은 0점. 미판독은 별도 상태이며 보수 하한에 가점하지 않는다. 외화송금은 부분 범위. Geometry 좌표 잡음에 민감하므로 반복 판독 및 tolerance 검증 필요. 기존 U2 및 초기 Topology 보고서는 보존.

- M4 동결(추가 좌표 tolerance 보류). 신규 [M6 Global Layout IoU](../docs/m6_layout.md), [실물 18개 보고서](../experiments/m6_layout_v9/index.html), [실험 기록](2026-12-02-m6-layout.md). 계산기 13/13, 단회 GPT 육안 판독 탐색 결과. 기존 통합 CLI 교체 미실행. 다음 M5, 자동 승인 금지.

## 현재 브랜치 및 상태

- 작업 브랜치: exp-a/u2-gpt-followup.
- Claude 검토 대상: exp-a/unified-v1-review @ 1817a690b9c6b4c03de32373c4a39045a490c03a.
- GPT 검토 문서 커밋: 4043bb16a4cea502fd543a91ca6d0cce5ddf454e.
- GPT 반례 테스트 추가 커밋: 48ed30cfe9a01a7a052e2fefcf72b1f698fd925a (이력 추가 직전 기준).
- Claude U2 결과를 그대로 보존했다. GPT는 G1–G7 문제를 정적 분석하고 14개 테스트를 작성했으며 계산식 자체는 아직 수정하지 않았다. 로컬에서 테스트를 실행하지 못했다. 따라서 아래 반례는 코드 검토에서 나온 예상 결과다.
- U2 실험: 4종 조작 서식, 변화가 필요한 항목 30/39, 유지 항목 172/178. M3 별도 실험은 정상 렌더를 통과한 잘림 대상 13/13 검출이라고 보고했다. 사람 판정·실제 생성기 일반화·KIE 학습 효과는 미검증.
- **현재 자동 학습데이터 승인에 사용하지 않는다.** docs/metrics.md의 '사용 가능'은 Claude의 제한된 조작 실험 판단이며 이후 GPT가 발견한 false-pass 위험을 반영한 최종 판정이 아니다.

## 다음 작업 (안전성 수정 및 구조 연구)

사용자는 현재 M4 설계 논의를 먼저 진행하기로 했다. 아래 P0는 자동 승인 전 필수 안전성 과제로 남긴다.

| 순서 | 작업 | 상태 | 완료 조건 |
|---|---|---|---|
| P0-1 | G1–G6 반례 실행 | 미실행 | 테스트 stdout, 실제 실패 목록, 실행 환경·커밋 기록 |
| P0-2 | M2 안전한 값 비교·분모·빈칸, reconcile 정답 누출 방지 | 미구현 | 반례 통과 + 정상 포맷/행 재배치 대조군 유지 |
| P0-3 | M7 미판독/의미 미확정, M3 스트레스 누락, M5 관문 수정 | 미구현 | 미판독 또는 누락이 성공으로 계산되지 않음. 기존 회귀 테스트 재실행 |
| P1 | G7 M6 누락 구역, M5 페이지 이동과 구조 거리 | 미구현 | 누락·페이지 재배치 대조군에서 의도한 반응 |
| P2 | M4 물리적 Local 구조 재현도 → M6 Global 재현도 → M5 집합 다양성 | M4 Topology/Geometry/훼손 감점 구현 및 기존 18개 탐색 평가; M6 실험용 구현 및 기존 18개 평가 완료; M5 미구현 | Local/Global 분리 반응 검증, 정상 변형 불변성, 새 문서 검증, 유효성 관문 후 집합 비교 |
| P3 | 실제 생성 결과에서 측정 타당성 | 미실행 | 사전 등록, 고정 평가셋, 사람 결함 주석, Reader 재판독·교차 모델 검증 |
| P4 | KIE 학습 실험 A/C/B | 미실행 | 동일 수량/조건 비교, 실제 평가셋 및 희귀 레이아웃 성능 |

## 바로 실행할 명령

저장소 루트, Python 환경에서:
```bash
git rev-parse HEAD
python experiments/gpt_u2_followup/probes.py
python -m unittest discover -s tests -p 'test_*.py'
```
첫 명령의 커밋과 두 테스트의 출력 및 종료 코드를 보존한다. 반례 테스트는 현재 실패가 예상되는 별도 검증이다. 실패를 제거하기 위해 테스트 기대값을 완화하지 말고, 요구사항 변경이 필요하면 이유와 새 대조 실험을 기록한다.

## 핵심 참고

- [G1–G7 상세](../docs/u2_gpt_followup.md), [반례 코드](../experiments/gpt_u2_followup/probes.py)
- [지표 정의](../docs/metrics.md), [스킬](../skills/docgen-eval/SKILL.md), [U2 실험](../docs/u2_paper.md), [실험 한계](../docs/u2_critique.md)
- [학습 실험 설계](../docs/training_data_selection.md), [이전 실험 보관 위치](../docs/history.md)

다음 세션 종료 시 이 문서를 갱신하고 별도 세션 이력을 남긴다.

## 공통 평가셋 복원 (2026-12-02)

[공통 데이터셋](../datasets/README.md), [기존 이미지/HTML 보고서](../reports/README.md), [복원 기록](2026-12-02-dataset-restoration.md). M4/M6의 최신 보고서는 로컬 v9 파일을 참조한다. 지표 계산 로직 및 검증 상태는 이전과 동일하다.

## 전체 데이터 통합

[데이터 목록](../datasets/README.md), [HTML 대응표](../datasets/pairs.csv), [통계](../datasets/statistics.json). v9 외 v1–v7, v8, U2, visual evidence, public model raw HTML을 보존했다. 초기 PNG는 미커밋; 소스/렌더 누락을 실제 쌍으로 세지 않는다. [복원 기록](2026-12-02-all-datasets.md).

## 1차 폴더 정리 (2026-12-02)

현행 코드는 `skills/docgen-eval/scripts/`, 판독 프롬프트는 `skills/docgen-eval/references/`, 테스트는 `tests/`로 이동했다. 과거 unified-v1 계산기는 `history/legacy_unified_eval/`에 격리했다. 계산식 및 score7 기본 동작은 유지했다. [검증 및 변경 기록](2026-12-02-evaluator-relocation.md).

## 데이터셋 정리 (2026-12-02)

완전한 100개 후보는 `datasets/paired/`, 나머지 자료는 `datasets/unpaired/`로 분리했다. 실제 원천 6종과 합성 기준 4종을 구분한다. 입력 경로와 통계는 [datasets/README.md](../datasets/README.md), 샘플 대응은 `datasets/samples.csv`를 따른다. [정리 기록](2026-12-02-dataset-organization.md).
