# 연구 이력 및 모델 간 인수인계

이 폴더는 eval_docgen의 장기 연구 기록이다. GPT, Claude Code, Cline, Relab 등 다른 에이전트나 새 대화에서 이어갈 때 이 문서와 [현재 인수인계](HANDOFF.md)를 먼저 읽는다. 채팅 기억을 전제로 하지 않는다.

## 읽는 순서

1. [HANDOFF.md](HANDOFF.md): 최신 목적, 제약, 상태, 미해결 작업.
2. [2026-12-01~02 연구 이력](2026-12-02-initial-history.md): 기존 실험부터 Claude U2 및 GPT 검토까지의 근거.
3. [GPT U2 검토](../legacy/docs/u2_gpt_followup.md): G1–G7 반례와 수정 요구.
4. [M1~M3 파이프라인 가이드](../docs/index.html), [이전 5개 지표 명세](../legacy/docs/metrics.md), [U2 실험 결과](../legacy/docs/u2_paper.md), [자체 비판](../legacy/docs/u2_critique.md), [스킬](../skills/docgen-eval/SKILL.md).

## 기록 원칙

- 세션마다 새 날짜/주제 Markdown 파일을 추가한다. 기존 실험 기록은 덮어쓰지 않는다.
- 중요한 변경은 observation → hypothesis → experiment → evaluation → decision 순으로 기록한다. 실패 시 조치와 기대값은 가능하면 측정 전에 확정한다.
- 수행자/모델, 날짜, 시작 브랜치·커밋, 변경 파일, 데이터/판독기/계산기 버전, 명령, 결과·실패·분모·한계, 다음 과제를 남긴다.
- 상태를 구분한다: 계획 / 코드 작성 / 실행 확인 / 독립 검증 / 반증 / 보류. 실행하지 않은 결과는 실측으로 기록하지 않는다.
- 실험 결과 파일은 기존 experiments/에 저장하고, 이 폴더에는 근거 링크와 해석을 남긴다. M1~M3의 현행 기준은 pipelines/ 구현과 docs/index.html에서 확인한다.
- 작업 종료 시 HANDOFF.md의 완료/미완료와 다음 단계, 현재 커밋을 갱신하고 이 README에 새 기록 링크를 추가한다.
- 과거 기록과 최신 코드가 충돌하면 최신 커밋의 코드·실행 로그를 확인한다. 승인 조건이 충족되지 않은 데이터는 자동 통과시키지 않는다.

## 세션 기록

| 날짜 | 수행자 | 주제 |
|---|---|---|
| 2026-12-01~02 | GPT / Claude Code | [초기 이력 복원 및 U2 팔로업](2026-12-02-initial-history.md) |
| 2026-12-02 | 사용자 / GPT | [M4 Local · M6 Global · M5 Diversity 설계 합의](2026-12-02-structure-metrics-decision.md) |
| 2026-12-02 | GPT | [M4 단순 Grid/GriTS-Top 구현 및 테스트](2026-12-02-m4-grid-implementation.md) |

| 2026-12-02 | 사용자 / GPT | [M4 Geometry 및 실제 구조 훼손 감점](2026-12-02-m4-geometry-damage.md) |
| 2026-12-04 | 사용자 / Claude | [지표 타당성 검증 전략 (계산 타당성 먼저, 학습 효용은 다음 단계)](2026-12-04-validation-strategy.md) |

## 오프라인 반입 패키지

- [패키지 목록 및 ZIP 다운로드](packages/README.md)
- [DocGen M4 v1 소스 및 실행 가이드](packages/docgen-offline-m4-v1/README.md)

다음 세션에는 [기록 템플릿](SESSION_TEMPLATE.md)을 복사해서 사용한다.

- [2026-12-02 M6 전체 구조 IoU 실험](2026-12-02-m6-layout.md)

- [2026-12-02 공통 평가셋 및 과거 보고서 복원](2026-12-02-dataset-restoration.md)

- [2026-12-02 전체 데이터 자산 통합](2026-12-02-all-datasets.md)

- [2026-12-02 1차 평가 코드 폴더 정리](2026-12-02-evaluator-relocation.md)

- [2026-12-02 평가 데이터셋 정리 및 통계](2026-12-02-dataset-organization.md)

- [2026-12-02 최신 M4/M6 통합 실행 및 과거 구조 계산 격리](2026-12-02-structure-integration.md)

- [2026-12-02 M5 controlled validation](2026-12-02-m5-controlled-validation.md)

- [2026-12-02 M5 semantic component v2](2026-12-02-m5-component-v2.md)

- [2026-12-02 공식 5개 지표 체계로 개편](2026-12-02-five-metric-taxonomy.md)

- [2026-12-02 신규 M1 Semantic 독립 구현](2026-12-02-m1-semantic-implementation.md)

- [2026-12-02 M1 독립 스킬 분리](2026-12-02-m1-skill-extraction.md)

- [2026-12-02 M2~M5 독립 스킬 분리](2026-12-02-metric-skill-split.md)

- [2026-12-05 M3 확장 실험과 활성 스킬 정합](2026-12-05-m3-expanded-skill-alignment.md)
