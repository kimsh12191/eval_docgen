# 3단계 — 파이프라인 구현과 시험 실행

파이프라인 코드는 저장소 최상위 `pipelines/m1_semantic/`로 옮겼다(2026-12-09). 실험 전용 도구(실행 준비, 남은 호출 확인, 판정, 감사)는 이 폴더의 `harness/`에 있다. 옮긴 뒤 프롬프트 원문 경로는 `skills/docgen-m1-semantic/references/`로 바뀌었고, 해당 v4 파일 3개는 실험에 쓴 snapshot과 바이트 단위로 같다.

## 파일
| 파일 | 역할 |
|---|---|
| `pipelines/m1_semantic/aggregate.py` | G 단계. 1:1 검사, A/B_schema/B_instance 건수, 재확인 반영, null·status 규칙. 순수 함수 |
| `pipelines/m1_semantic/adapter.py` | VLM 호출 어댑터. `subagent_relay`(이번 실험), `anthropic_api`, `openai_compatible`(vLLM 내부망) |
| `pipelines/m1_semantic/prompts.py` | R1, R2, L, V 프롬프트. 스킬 snapshot 원문을 잘라 쓴다. `PROMPT_VERSION=p1-2026-12-08` |
| `pipelines/m1_semantic/driver.py` | 실행 1회분을 R1→R2→L→V→G 순서로 재개 가능하게 실행 |
| `harness/prepare.py` | 스크래치 작업공간 생성. 실행 ID와 이미지 이름은 무작위이고, 대응표는 저장소 `runs/manifest.json`에만 둔다 |
| `pipelines/m1_semantic/normalize.py` | 두 방식의 m1.json에서 비교 행 추출. 없는 값은 `missing_in_output` |
| `harness/audit.py` | 서브에이전트 기록에서 도구 사용과 금지 경로 접근 확인 |
| `harness/s_prompt_template.txt` | S 방식에 주는 고정 지시문 |
| `pipelines/m1_semantic/tests/test_aggregate.py` | H5 재현 테스트와 규칙 테스트 8개 |

## 테스트 결과 (H5)
`python3 -m pytest -q pipelines/m1_semantic/tests` → 8 passed.
`replay_m1_report.py`의 15개 행, 20개 성분 값을 1e-12 이내로 재현했다. raw, adjusted, edit_ops 모두 일치한다. H5를 통과했다.

## 사전 등록과 달라진 점, 해석으로 정한 점 (실행 전 기록)
1. **도구 제한을 강제하지 못한다.** Read와 Write만 쓰는 전용 에이전트 정의(`agent_def_m1-vlm-call.md`)를 만들었지만, 세션 도중에는 불러오지 못했다. 대신 general-purpose(model=sonnet)에 "Read와 Write만 사용"이라고 지시한다. 실제로 지켰는지는 `audit.py`로 사후 확인한다. 시험 실행에서는 P 호출 4회 모두 Read와 Write만 사용했다.
2. **응답 저장은 서브에이전트가 한다.** 서브에이전트가 응답을 지정 경로에 직접 쓴다. 오케스트레이터는 내용을 옮겨 적지 않는다. 사전 등록의 "수정 없이 저장"을 더 엄격하게 지키는 방식이다.
3. **V 답이 반박이 아닐 때의 처리.** V의 답이 `unknown`이거나 누락돼도 반박과 같이 해당 항목을 unknown으로 옮긴다. 사전 등록에는 "확인되면 그대로"만 적혀 있었으므로, 확인되지 않은 나머지는 모두 unknown으로 해석했다.
4. **L이 존재하지 않는 ID를 가리킬 때.** 해당 항목은 unknown으로 둔다.
5. **S 방식 지시문.** 스킬 경로, 이미지, 출력 폴더, "작업공간 밖으로 나가지 말 것"만 준다. 54회 모두 같은 지시문을 쓴다.

## 시험 실행 (본 실험에 포함하지 않음)
대상은 위임장 C0 → E1(생년월일 1개 삭제)이다. 9쌍에 없는 서식이다. 기록은 `runs/smoke/`에 있다.

| 방식 | A (TP/FP/FN/unk) | B_schema (TP/FP/FN/unk) | B_instance (v/i/u) | A score | status | 호출 |
|---|---|---|---|---|---|---|
| P | 16/2/1/1 | 18/3/2/3 | 5/0/3 | null | fail | 4회 (Read·Write만) |
| S | 15/0/1/0 | 14/0/1/0 | 14/0/0 | 0.95 | fail | 1회 (Read 6, Glob 1, Bash 1) |

- 두 방식 모두 삭제된 생년월일을 FN으로 잡았다. P에서는 재확인으로도 이 FN이 확정됐다.
- **P의 FP 2건은 판독 단계에서 생겼다.** 생년월일을 지운 자리의 빈 칸 2개를 후보 판독이 "(no label)" 필드로 기록했고, 재확인이 이를 추가 필드로 확정했다. S는 같은 빈 칸을 결함의 흔적으로 해석했다.
- **P는 null이 많이 나온다.** 재확인에서 반박된 항목(A 1개, B 3개)이 unknown으로 옮겨져, 주 규칙(D8)에 따라 A와 B 점수가 null이 됐다. 본 실험에서도 P는 null이 많을 것으로 예상한다. H2는 건수와 null 횟수를 따로 비교하므로 판정은 가능하다.
- **S는 재확인을 독립적으로 하지 않았다.** S는 재확인을 같은 맥락에서 했고(`independence: not independent`), 판독도 두 이미지를 한 맥락에서 했다(`context_independence: paired`).
- 금지 경로 접근: 0건.

n=1 시험이므로 판정에 쓰지 않는다. 구현이 끝까지 동작한다는 확인에만 쓴다.

## 비용 실측
P 호출 1회는 서브에이전트 토큰 약 8만–9만, 20초 정도였다. S 1회도 약 9만, 23초였다. 본 실험 135회는 약 1,200만 서브에이전트 토큰으로 추정한다.
