# 현재 인수인계 — 2026-12-02

## 목적과 제약

원천 문서에서 생성한 HTML 템플릿을 KIE 학습데이터 생성기로 평가한다. 필드·값·학습 주석의 정확성과 Local/Global 구조 재현, 생성본 다양성, 렌더 내구성을 구분한다.

- 입력은 원천 이미지, 생성 HTML, 이미 렌더된 모든 페이지 이미지다. 평가기는 HTML을 실행하거나 Chromium을 설치하지 않는다.
- 에이전트/VLM이 이미지 근거를 판독하고 Python이 고정된 수식을 계산한다. 원천 기대 정답은 판정 후 고정한다.
- 생성 값/행 수가 의도적으로 바뀌면 신뢰 가능한 생성 입력에서 별도 기대 정답을 만든다. 생성 결과 자체를 정답으로 쓰지 않는다.
- M3에는 정상/스트레스 렌더 및 픽셀 상자 판독, M7에는 manifest와 독립 판독, M5에는 같은 입력의 복수 후보가 필요하다.
- 일곱 점수를 평균하지 않는다. KIE 학습 효과와 자동 승인 타당성은 미검증이다.

## 현행 코드

작업 브랜치: `exp-a/u2-gpt-followup`. 루트 README → `docs/metrics.md` → `skills/docgen-eval/SKILL.md` 순서로 읽는다.

- 현행 코드는 `skills/docgen-eval/scripts/`, 프롬프트는 `references/`, 테스트는 `tests/`에 있다.
- `score7.py`가 유일한 통합 실행 진입점이다. 별도 M4/M6 명령도 유지한다.
- M4: Topology + Geometry + 선택적 훼손 감사 감점. Topology와 Geometry를 따로 보고하고 임의 단일 평균을 만들지 않는다.
- M6: Typed Global Layout IoU.
- `--m4-reference/--m4-candidate`, `--m6-reference/--m6-candidate`는 각각 쌍으로 제공한다. 입력이 없으면 해당 지표 `not_run`이다. U2 점수로 대체하지 않는다.
- M1/M2/M3/M5/M7와 reconcile 계산식은 이전과 동일하다.
- 과거 U2 구조 계산/CLI/테스트는 `history/legacy_u2/`에 있다. 현행 코드는 import하지 않는다. 과거 실험 코드만 보존된 구조 계산을 명시적으로 사용한다.

[통합 변경 기록](2026-12-02-structure-integration.md), [테스트 및 결과](../experiments/structure_integration_20261202/README.md).

## 데이터

[데이터셋](../datasets/README.md): 실제 원천 서식 6종 + 합성 기준 4종에 대한 완전한 후보 100개. `paired/`와 `unpaired/`를 구분한다. 개별 경로는 `datasets/samples.csv`, 자산 보존은 `inventory.csv`, 통계는 `statistics.json`을 따른다.

## 검증 상태와 다음 작업

| 항목 | 확인한 내용 | 남은 작업 |
|---|---|---|
| 통합 연결 | 현행 테스트 61개, 과거 U2 2개/v1 7개 통과. 기존 18쌍 CLI 독립/통합 일치 | 새 Reader/문서 측정 타당성은 별도 |
| M4/M6 재현 | 기존 M4 요약 소수 6자리, M6 허용오차 1e-12 내 일치 | 반복 판독·교차 모델·새 문서 검증 |
| 비구조 지표 | 기존 U2 판독 67개에서 M1/M2/M3/M5/M7 결과 동일, 유지 함수 AST 동일 | 결함 수정은 별도 변경 |
| G1–G7 반례 | 14개 테스트에서 실패 항목 15건을 실행 확인 | M2 값 비교·분모·빈칸·reconcile, M3 누락 판독, M5 관문, M7 의미 검증 수정 |
| M5 | 신규 semantic component v2 독립 계산기 및 통제 실험 완료; 통합 CLI는 기존 U2 유지 | 독립 Reader·관문 검증 및 통합 |
| KIE 효과 | 미실행 | 고정 수량·조건 A/C/B 학습 실험 |

외화송금 M4는 부분 범위다. 원래 grid_reads.json 외에 run_effective.py의 추가 선언 구역 관찰을 함께 써야 기존 훼손 감사 범위와 일치한다. 구조 판독기 입력을 바꾸거나 테스트 기대값을 완화해 기존 실패를 숨기지 않는다.

## 명령

```bash
python -m unittest discover -s tests -p 'test_*.py'
python -m unittest discover -s history/legacy_u2 -p 'test_*.py'
python -m unittest discover -s history/legacy_unified_eval -p 'test_*.py'
python experiments/gpt_u2_followup/probes.py
```

마지막 명령은 알려진 실패가 나오는 반례 모음이다. 통과 테스트와 구분한다. 반입 패키지와 과거 연구 자료는 원문 보존한다. 다음 세션 종료 시 이 문서와 별도 세션 기록을 갱신한다.

## M5 pair-level pilot (2026-12-02)

[Experiment record](2026-12-02-m5-pair-pilot.md) and [Python reproduction script](../experiments/m5_pair_v9/run_review.py). Eighteen same-source v9 pairs; 7 complete Local pairs, 11 partial; 10 pairs contain documented damage. Keep Topology/Geometry/Global distance separate. Existing v9 manifests do not support official U2 M5 comparison (incompatible field IDs and missing verified gates). Exploratory JS formula reproduction executed; Python reproduction not run due to clone/DNS restriction. No production M5 change. Next: same-input valid controlled variants, semantic reassignment counterexample, translation/scale controls, repeated reads and strict eligibility; then set diversity. Do not treat partial distances or damage as useful diversity.

## M5 controlled validation update

[New experiment](2026-12-02-m5-controlled-validation.md), [specification](../docs/m5_diversity.md), [summary](../experiments/m5_controlled_20261202/summary.json). Standalone experimental M5 set calculator added. Legacy score7 peer path unchanged. 51 authored HTML/54 PNG; final 42/42 controlled assertions and 12/12 local unit tests. Seven existing-image comparisons are diagnostic only. Public image downloads blocked; source-inspired synthetic fixtures, not original public pixels. Authored geometric truth is not independent reader validation. Same-kind equal-size section exchange is invisible to all three metrics. Full report and raster assets are in conversation ZIP, not Git. Do not auto-approve.

## M5 v2 — latest decision

[2026-12-02 M5 semantic component v2](2026-12-02-m5-component-v2.md) supersedes the physical-only M5 design proposal for new experiments. [Specification](../docs/m5_component_diversity.md), [experiment](../experiments/m5_component_20261202/README.md). Four separate axes: semantic local field arrangement, component placement, component relation, authorized inventory variation. 29 rendered fixtures, 18/18 local unit tests and 56/56 controlled assertions; 12 approximate direct reads of the user's montage (not an eligible set). New standalone calculator; score7 --peer is legacy. M4/M6 unchanged. No auto-approval, no independent reader/KIE validation. Do not upload user source image without authorization.
