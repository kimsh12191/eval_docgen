# 1단계 — M1 v4.1 스킬 구조와 재량 문구

기준 스킬: `experiments/EVALUATION/m1_gpt_v4/validation_pack/skill_snapshot/` (SKILL.md, v4_spec.md, v4_reader.md, v4_alignment.md, 76줄)
`skills/docgen-m1-semantic/`의 v4 파일 3개와 SKILL.md는 snapshot과 동일하다. legacy 파일만 추가로 있다. 저장소 리비전은 9ba3283이다.

## 1. 스킬의 실행 단계

| 단계 | 스킬 문구 위치 | 하는 일 | 산출물 |
|---|---|---|---|
| S0 입력 | SKILL 1, spec "Inputs" | 이미지 확보, 범위와 제외 대상 고정, 페이지 출처 기록 | scope, exclusions |
| S1 판독 | SKILL 2, v4_reader 1–4 | 원본과 후보를 각각 읽어 fields, groups, schema_edges, records, instance_audit, unknown을 기록 | source_observation.json, candidate_observation.json |
| S2 대응 | v4_alignment 1–3 | 의미 동등 판정, 1:1 대응, 역할을 반영한 B 노드 매핑, 이웃 관계로 중복 해소 | alignment (A 대응표, B 노드맵, 엣지 대응) |
| S3 개별 기록 감사 | v4_alignment 4, spec B_instance | 후보의 기록별 제약을 valid, invalid, unknown으로 판정 | instance checks |
| S4 재확인 | v4_alignment 5와 Atomic | 결함 후보와 대조군 명제를 고정하고 다시 확인 | proposition log |
| S5 집계 | v4_spec "Active score policy", "Results" | F1, validity, 0.95^edit_ops, B=min, null 규칙, status 결정 | m1.json |

## 2. 재량 문구 (실행자가 해석해야 하는 곳)

같은 모델이라도 두 방식이 갈릴 수 있는 지점이다. 파이프라인에서 어떻게 고정할지를 함께 적었다.

| ID | 단계 | 스킬 문구 (요지) | 재량의 내용 | 파이프라인의 고정 방식 |
|---|---|---|---|---|
| D1 | S0 | "neutral task scope … default all business input/output fields … ignore decoration, static prose, internal approvals unless material" | 범위를 실행자가 정한다. 리포트의 송장 사례는 Remarks 칸만 범위로 잡았다(사후 결정). | 기본 범위 문장을 판독 프롬프트에 고정한다. 사례별 범위 조정은 하지 않는다. |
| D2 | S1 | "independently if possible. Record if paired context" | 한 컨텍스트에서 두 이미지를 함께 읽어도 된다. | 판독은 항상 이미지 세트당 1회의 별도 호출로 한다. |
| D3 | S1 | type, role_path, region을 자유 텍스트로 기록 | 어휘가 실행마다 다르다. 이후 대응 결과가 이 어휘에 좌우된다. | 출력 JSON 스키마만 고정하고 어휘는 고정하지 않는다. 어휘 통일은 대응 단계에서 VLM이 맡는다. |
| D4 | S2 | "If computation is available, solve bipartite assignment; otherwise explicitly enumerate" | 대응 방법을 실행자가 고른다. | VLM은 동등 후보 쌍과 판정 근거만 낸다. 1:1 성립 여부, 노드 재사용 금지, TP/FP/FN 계산은 코드가 검사한다. |
| D5 | S2 | "neighborhood refinement … prefer best supported consistent mapping … if materially distinct scores remain plausible, report unknown" | 중복 노드를 어떻게 해소할지, 언제 unknown으로 둘지가 판단에 달려 있다. | VLM이 대응 호출 안에서 판단한다. 남은 모호성은 `ambiguous` 목록으로 받는다. 이 목록이 비어 있지 않으면 해당 성분을 null로 하는 규칙을 코드에 둔다. |
| D6 | S3 | "material", "explicit trusted rules", "fixed audit scope before reading candidates" | 무엇이 material한지, 어떤 규칙을 신뢰할지 정의가 없다. | 원본 판독에서 나온 제약 목록을 감사 범위로 고정한다. 신뢰 규칙은 "이미지 안에 보이는 캡션, 헤더, 산식"만 인정한다. 외부 업무 규칙이 필요하면 unknown으로 둔다. |
| D7 | S4 | "where possible independent fresh read … sample matched items … spot check" | 재확인 대상, 대조군 수, 독립성을 실행자가 정한다. | 결함 후보 전부와 매칭 항목 중 대조군 3개(무작위, seed 고정)를 새 호출에서 확인한다. 이 호출에는 이전 점수를 넣지 않는다. |
| D8 | S2–S5 | "materially uncertain → null" | 어느 정도의 불확실성이면 null인지 기준이 없다. | 코드 규칙: 해당 성분에 unknown 항목이 하나라도 있으면 null로 한다. |
| D9 | S5 | 집계 공식 | 스킬 방식에서는 실행자가 산술을 직접 계산한다. | 순수 Python으로 계산한다. 이 부분은 재량이 없어야 한다. |
| D10 | S5 | "do not sum overlapping A/B findings as unique business defects" | 성분 간 중복 결함의 보고 방식이 정해지지 않았다. | 성분별 건수만 계산하고 교차 성분의 합계는 내지 않는다. |
| D11 | S1 | "Avoid reproducing sensitive values" | 값을 얼마나 가릴지 실행자마다 다르다. | 판독 출력에 값은 넣지 않는다. state(visible/blank/uncertain)만 기록한다. |

## 3. 누출 위험 (두 방식 공통)

1. SKILL.md와 references에 `experiments/EVALUATION/m1_gpt_v4/...` 링크가 5개 있다. 이 폴더에는 과거 결과와 `reference_only/case_key.json`이 있다. 스킬 실행자가 링크를 따라가면 정답을 볼 수 있다.
   - 대책: 스킬 실행은 스크래치 폴더에 복사한 snapshot과 이미지에서만 한다. 연구 링크는 "본 실험에서는 열람 금지"로 치환한다. 이 치환은 스킬 본문의 변경이므로 기록한다.
   - 실행 후에는 서브에이전트가 접근한 경로를 확인한다. 다만 도구 사용을 완전히 막을 수는 없다. 이 점은 통제하지 못한 변수로 기록한다.
2. 송장 이미지의 경로(`.../commercial_invoice/E1/candidate.png`)에 변형 이름이 들어 있다.
   - 대책: 모든 이미지를 중립 이름(`P01_src.png`, `P01_cand.png`)으로 복사해 사용한다.
3. 파일명 D0021과 같은 문서 ID는 중립적이므로 그대로 두어도 되지만, 통일을 위해 함께 중립화한다.

## 4. 1차 대상: 리포트 6개 사례의 실제 쌍

| 쌍 | 리포트 사례 | 원본 → 후보 | 비고 |
|---|---|---|---|
| P1 | 1 상업송장 | base_20261203 invoice E1 → C0 | 리포트는 Remarks 칸만 범위로 잡았다. 본 실험은 기본 범위(D1)로 한다. |
| P2 | 2 건축물대장 V4 | D0021 → D0022 (C0044) | |
| P3 | 2 건축물대장 V4_A1 | D0021 → D0040 (C0045) | |
| P4 | 3 근저당 V4 | D0030 → D0051 (C0043) | |
| P5 | 3 근저당 V4_B8 | D0030 → D0039 (C0023) | |
| P6 | 4 급여명세서 | D0012 → D0013 (C0026) | |
| P7 | 5 건축물대장 B16 | D0021 → D0028 (C0014) | |
| P8 | 6 퇴직연금 | D0001 → D0037 (C0046) | |

6개 사례는 8쌍이다. 송장의 역방향(C0 → E1)은 같은 이미지라서 제외하자고 제안한다.
실행 수는 8쌍 × 2방식 × 3회 = 48회다.

## 5. 실행 환경에서 확인된 사실

- `ANTHROPIC_API_KEY`가 없다. `ANTHROPIC_BASE_URL`은 세션 내부용이다. 따라서 파이프라인의 VLM 호출은 대체안을 쓴다. 호출 1회는 도구를 Read로 한정한 Sonnet 서브에이전트 1회다.
- 이 경우 temperature, seed, max_tokens, 시스템 프롬프트(서브에이전트 기본 프롬프트)를 통제할 수 없다. 두 방식 모두 같은 조건이다.
- 파이프라인은 쌍당 4회를 호출한다(판독 2, 대응+감사 1, 재확인 1). 서브에이전트 호출은 8 × 3 × 4 = 96회다. 스킬 방식은 8 × 3 = 24회다. 합계 120회다.
