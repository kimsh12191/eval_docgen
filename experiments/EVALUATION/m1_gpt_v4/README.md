# M1 — Semantic Preservation (v4.1)

> 문서 생성 결과가 원본의 **추출 가능한 업무 정보와 그 의미 관계**를 보존하는지 평가한다. 값과 외형이 달라지는 것은 허용한다.

**2026-12-05 KST 기준:** v4.1을 공식 M1 스킬의 기본 평가 방식으로 반영했다. 실제 이미지 탐색 실험과 그래프 매칭·산식 검증을 수행했으며, 독립 판독에 의한 측정 타당성 검증은 아직 완료하지 않았다.

- [공식 SKILL.md](../../../skills/docgen-m1-semantic/SKILL.md) · [정본 명세](../../../skills/docgen-m1-semantic/references/v4_spec.md) · [판독 지침](../../../skills/docgen-m1-semantic/references/v4_reader.md) · [정렬 및 재검증 지침](../../../skills/docgen-m1-semantic/references/v4_alignment.md)
- [실제 이미지 통합 사례집](report_v4.html) · [내부망 독립 검증용 데이터 팩](validation_pack/README.md)
- Metric ID: `M1_semantic_v4_1` / Scoring policy: `edit_cap_p05_v1`

## 1. 연구 배경과 평가 목적

원본 문서를 참조하여 HTML 템플릿을 생성하고 값, 행 수, 배치 등을 변형해 KIE(Document Key Information Extraction) 모델 학습데이터를 확보하는 상황을 전제로 한다. 생성 문서가 원본처럼 보여도 필요한 정보가 누락되거나 다른 역할에 귀속되면 학습 목적에 부합하지 않는다. 반대로 외형이 달라져도 같은 정보를 추출할 수 있다면 M1에서는 감점하지 않는다.

| 평가 대상 | M1에서의 처리 |
|---|---|
| 업무 필드 존재 및 의미 | 평가: 누락, 추가, 다른 의미로 대체 |
| 업무 필드의 소속·역할·수식 관계 | 평가: 잘못된 역할, 그룹, 축, 필드 연결 |
| 반복 레코드의 실제 의미 관계 | 평가: 생성 문서 내부에서 확인할 수 있는 관계의 정합성 |
| 값, 행 수, 순서, 언어·동의 표현 | 의미가 유지되는 범위에서 변경 허용 |
| 좌표, 표의 기하 구조, 전체 외형 | M1 대상 아님. 다른 지표에서 평가 |
| OCR 문자 일치, 원본 라벨/값과의 정확한 일치 | M1의 직접 평가 대상 아님. 읽을 수 없는 중요 정보는 unknown 또는 근거에 따라 누락 |
| 외부 사실·법적 귀속·숨은 생성 의도 | 이미지와 명시적 신뢰 규칙으로 확인할 수 없는 것은 판단 유보 |

M1은 학습데이터의 의미 보존에 대한 필요조건을 측정하는 지표이지, 생성데이터의 전체 품질 또는 KIE 학습 효과를 직접 측정하는 지표는 아니다.

### 연구 가설

- **H1 Invariance:** 의미가 같은 값·레이아웃·허용된 반복 수 변경에 점수가 유지되어야 한다.
- **H2 Sensitivity:** 필드 및 관계 오류에 선택적으로 반응해야 한다. 필드가 전부 있어도 관계가 틀릴 수 있다.
- **H3 Monotonicity:** 같은 결함을 누적하면 해당 점수가 단조 감소해야 한다.
- **H4 Reliability / utility (후속 검증):** 독립 판독에서 재현 가능하고, 실제 생성물의 품질 및 학습 효용과 관련된 신호여야 한다.

## 2. 배경 지식: Semantic Graph를 사용하는 이유

### 2.1 정보 목록에서 의미 관계로

문서를 이미지의 픽셀 집합이 아니라 업무 정보의 의미 구조로 표현한다. 노드(node)는 필드와 의미 그룹, 엣지(edge)는 필드의 소속·수식·연결 관계를 나타낸다. 레코드 단위는 스키마와 별도로 관찰한다.

예를 들어 근저당권설정계약서에 채무자와 근저당권설정자의 성명 및 실명번호가 있다면, 단순히 성명과 실명번호가 존재한다는 사실만으로는 올바른 문서라고 볼 수 없다.

```mermaid
graph TD
    A["채무자"] -->|"소속"| B["성명 #1"]
    A -->|"소속"| C["실명번호 #1"]
    D["근저당권설정자"] -->|"소속"| E["성명 #2"]
    D -->|"소속"| F["실명번호 #2"]
```

위 그림은 설명용으로 그룹에서 필드 방향으로 그렸다. 실제 명세의 belongs_to는 일관된 directed predicate와 endpoint를 사용한다. 실명번호 #2가 채무자 쪽에 잘못 귀속되면 필드 inventory는 그대로일 수 있지만 그래프 관계는 달라진다. 이것이 A와 B를 분리한 이유다.

### 2.2 표현 방식 탐색

| 후보 | 표현 | 장단점 |
|---|---|---|
| E1 | Flat field list | 간단하지만 동명 필드의 역할 및 소속을 잃음 |
| E2 | Hierarchy / role path | 계층과 소속을 보존하지만 교차축·공동 연결 표현이 제한적 |
| E3 | Typed semantic graph | 노드, 방향성 있는 관계, 중첩·교차축을 표현 가능 |
| E4 | Evidence-backed graph | E3에 실제 라벨·페이지·영역 근거를 추가해 관찰과 추론을 구분 |

현행 스킬은 E2의 role path, E3의 typed edge, E4의 evidence를 결합한 표현을 사용한다. E4가 다른 후보보다 우수하다는 독립 비교 결과는 아직 없다.

### 2.3 참고 연구와 적용 범위

| 연구 분야 | 주요 참고 | M1에서 가져온 개념 |
|---|---|---|
| Document understanding | [FUNSD](https://arxiv.org/abs/1905.13538), [SPADE](https://aclanthology.org/2021.findings-acl.28/), [VRDU](https://arxiv.org/abs/2211.15421), [DocILE](https://arxiv.org/abs/2302.05658) | Semantic entity/link, 계층·반복 필드, line item |
| NLP semantic graph | AMR, Smatch, S²match, BAMBOO, SMATCH++ | 그래프 대응, triple overlap, 의미적 유사성 및 측정 안정성 |
| Scene graph evaluation | SGA, PSG-Score, SeSS | 부분 1:1 대응, 관계 endpoint 정합성, 구조적 매칭 |
| Atomic evaluation | [GrAPES](https://aclanthology.org/2023.emnlp-main.662/), [DSG](https://arxiv.org/abs/2310.18235) | 원자 명제, 질문 의존성, 세부 오류 검증 |
| Graph similarity | [SEMCAT](https://doi.org/10.1007/s10579-026-09914-y), edit-distance-based kernels | WL 구조 전파 및 절대 편집 비용 기반 민감도 검토 |

문서 이해 연구가 곧바로 생성 이미지 간 의미 동등성 검증을 입증하는 것은 아니다. 기존 연구의 문제 해결 원리를 선별하여 M1에 적용했으며, 원 논문의 알고리즘 전체를 재현했다고 주장하지 않는다. 세부 조사 및 적용 판단: [NLP semantic graph](nlp_semantic_graph.md), [Scene graph 재사용](scene_graph_reuse.md), [Graph matching 기술보고서](graph_matching/TECHNICAL_REPORT.md), [소수 오류 분석](graph_matching/small_defect_resolution.md), [Score sensitivity](score_sensitivity/TECHNICAL_REPORT.md).

## 3. 현행 M1의 구성 및 산식

### 3.1 M1-A — Semantic Field Preservation

역할을 제외한 본질적 필드 타입의 1:1 대응으로 정보 요소가 보존되는지 측정한다. 동일한 타입이 서로 다른 역할에 존재하면 개수를 유지한다. 반복 가능한 동일 스키마의 여러 레코드는 하나의 필드 타입 occurrence로 접되, 단일값 필드의 예상치 못한 중복은 무시하지 않는다.

- 채무자 성명과 설정자 성명은 A에서 name 두 개로 집계한다.
- 단가/총액, 시작일/종료일처럼 의미가 달라지는 수식어는 제거하지 않는다.
- 식별 가능한 빈 입력칸은 필드가 존재한다. 무라벨 빈칸만으로 존재한다고 판단하지 않는다.
- 동의어·번역·다른 표현은 의미가 같다는 이미지 근거가 있을 때 대응한다.

```text
TP = 대응된 필드 수
FN = 원본에 있으나 생성본에 없는 필드 수
FP = 생성본의 대응되지 않는 추가/비호환 필드 수
A.raw_score = 2*TP / (2*TP + FP + FN)
A.edit_ops  = FP + FN
```

### 3.2 M1-B — Semantic Relation Preservation

B는 스키마 관계와 실제 레코드 관계를 분리한다.

**B_schema:** 문서의 의미 스키마를 directed typed graph로 비교한다.

| Predicate | 의미 | 예 |
|---|---|---|
| belongs_to | 역할·그룹 소속 | 성명 → 채무자 |
| qualified_by | 의미를 결정하는 축·단위·수식 | 금액 → 외화/원화 구분 |
| paired_with | 필드 간 의미 연결 | 금액 ↔ 관련 통화 |
| record_schema | 반복 가능한 레코드의 구성 관계 | 상품명, 수량, 단가가 동일 상품 레코드 소속 |

B에서는 A와 별도의 role-aware node map을 구성한다. 하나의 매핑으로 모든 관계의 endpoint를 비교한다. 같은 후보 노드를 서로 다른 원본 노드에 재사용할 수 없다.

```text
B_schema.raw_score = 2*TP / (2*TP + FP + FN)   # 관계 개수 기준
B_schema.edit_ops  = FP + FN
```

**B_instance:** 컬럼과 그룹이 모두 보존되어도 개별 레코드의 의미 관계가 잘못될 수 있다. 실제 문서 안에서 관찰되는 레코드별 소속·수식·연결을 감사한다. 원본의 값이나 행 수를 재현하도록 강제하지 않는다.

예: 급여명세서의 지급/공제 그룹 및 항목명·금액 컬럼이 그대로지만, 기본급이 공제 그룹에, 국민연금이 지급 그룹에 나타난 경우. A와 B_schema가 1이어도 B_instance는 하락해야 한다. 단, 외부 규칙이 필요한 판단은 명시적 신뢰 근거가 없으면 unknown으로 남긴다.

```text
B_instance.raw_score = valid / (valid + invalid)
B_instance.edit_ops  = invalid
```

각 check는 고정 scope에서 구별되는 관찰 가능한 관계에 대해 한 번 계산한다. 원본과 생성본의 audit을 각각 저장한다. 중요 unknown 또는 불완전한 coverage가 있으면 점수는 null이다.

### 3.3 v4.1 — 소수 오류의 점수 민감도 보강

기존 F1은 보존 비율을 측정한다. 원본 필드가 N개이고 k개만 누락되면 F1은 2(N−k)/(2N−k)이므로, N이 커질수록 동일한 한 건의 오류가 희석된다.

현행 v4.1은 raw 점수를 유지하면서 각 완전한 평가 성분에 다음 cap을 적용한다.

```text
component.score = min(component.raw_score, 0.95 ** component.edit_ops)

B.raw_score = min(B_schema.raw_score, B_instance.raw_score)
B.score     = min(B_schema.score,     B_instance.score)
```

B_instance가 완전한 감사 결과 실제로 N/A인 경우 B_schema만 사용한다. 스키마가 N/A인데 instance만 적용되거나, 적용 가능한 성분에 중요 unknown이 있으면 B 전체 raw_score와 score는 null이고 확인된 하위 결과를 보존한다.

| 실제 41개 필드 scope에서 누락 수 | 기존 raw F1 | v4.1 adjusted |
|---:|---:|---:|
| 0 | 1.0000 | 1.0000 |
| 1 | 0.9877 | 0.9500 |
| 2 | 0.9750 | 0.9025 |
| 4 | 0.9487 | 0.8145 |

5%는 실험적으로 비교해 선택한 잠정적인 공학적 계수이며 학습 효용으로 보정된 최적값이 아니다. 관계 재귀속은 FN 1 + FP 1로 두 edit이며, 두 개의 독립 업무 결함을 의미하지 않는다. raw 점수와 edit 수를 반드시 함께 저장한다. 절대 오류 개수를 강조하므로 복잡한 서식에 더 강한 감점이 생기고 큰 결함 수에서는 점수가 0에 수렴한다.

**점수와 판정은 별개다.** 높은 raw 점수나 adjusted 점수는 알려진 결함을 무효화하지 않는다. 확인된 의미 오류는 fail, 중요 증거 부족은 unknown, 완전한 평가에서 결함이 없을 때만 잠정 pass다. M1-A/B를 합산한 단일 점수는 없고 자동 승인 임계값도 없다.

## 4. 스킬의 세부 작동 프로세스

```mermaid
flowchart TD
    S["원본 전체 페이지 이미지"] --> SR["독립 semantic reader"]
    C["생성 전체 페이지 이미지"] --> CR["독립 semantic reader"]
    SR --> SO["원본 관찰 JSON 동결"]
    CR --> CO["생성 관찰 JSON 동결"]
    SO --> E["VLM 의미 동등성 판정"]
    CO --> E
    E --> A["A: 필드 1:1 대응"]
    E --> B["B_schema: role-aware node/edge 대응"]
    SO --> I["B_instance: 문서 내부 레코드 감사"]
    CO --> I
    A --> V["원자 명제 기반 오류 재검증"]
    B --> V
    I --> V
    V --> F["확정 count → raw / edit cap / unknown"]
    F --> O["m1.json + 근거 + 관찰/매핑 기록"]
```

### Step 0. 입력 준비와 평가 범위 고정

원본 및 생성의 모든 페이지 이미지가 입력이다. 생성 HTML은 이미지가 없을 때 렌더링하는 데만 사용한다. HTML 구조, fields.json, 정답 라벨, 변형 종류 또는 과거 점수를 시각 판독의 정답으로 주입하지 않는다. 원천·후보 이미지와 페이지 coverage, 업무 필드 scope 및 제외 기준을 기록한다. 이미지가 없으면 not_run.

### Step 1. VLM Semantic Reading

[v4_reader.md](../../../skills/docgen-m1-semantic/references/v4_reader.md)를 원본과 생성 각각에 적용하고 가능하면 별도 컨텍스트에서 독립 판독한다. 다음은 출력의 핵심 항목이다(전체 스키마는 지침 참조).

| 관찰 데이터 | 내용 |
|---|---|
| fields | local ID, 관찰 라벨, 의미 타입, role path, visible/blank/uncertain, page/region |
| groups | 의미 그룹, 반복 여부, 근거 |
| schema_edges | source, predicate, target, 근거 |
| records | 문서 내부 local record ID, 그룹, 멤버, 의미 콘텐츠 종류 |
| instance_audit | 관계 constraint, valid/invalid/unknown, 이유, 근거 |
| unknown / coverage | 읽지 못한 페이지, 불명확한 필드·관계 |

민감한 실제 값을 되도록 재기록하지 않는다. `source_observation.json`, `candidate_observation.json`을 동결한 뒤 비교한다. 같은 대화에서 쌍을 읽었으면 paired라고 명시하고 독립 판독으로 간주하지 않는다.

### Step 2. 의미 동등성 판정 및 필드 대응

[v4_alignment.md](../../../skills/docgen-m1-semantic/references/v4_alignment.md)에 따라 VLM이 equivalent / incompatible / unknown과 근거를 제시한다. 단순 문자열 유사도는 의미적 대응을 보증하지 않는다.

A는 최대 cardinality의 evidence-supported 1:1 field matching을 사용한다. 계산 도구가 있다면 bipartite assignment를 적용할 수 있지만, 도구가 없으면 모호한 그룹을 명시적으로 검증하고 수동 정렬임을 기록한다. 계산하지 않은 최적화 알고리즘을 실행했다고 기록하지 않는다.

### Step 3. 관계 그래프의 일관된 대응

B_schema에서는 역할을 보존하는 별도 노드 대응을 설정한 뒤 모든 directed typed edge를 같은 endpoint mapping으로 계산한다.

동일한 이름의 중복 노드 때문에 여러 대응이 가능하면 인접 관계(incident edge)와 qualifier 근거를 비교하여 정렬을 보정한다. 점수를 높이려고 관찰된 역할을 바꾸거나 엣지를 추가하지 않는다. 의미가 있는 차이를 해결할 수 없으면 unknown이다.

이 규칙은 선행 scene graph 연구와 실험에서 가져온 것이다. 실험용 lexical/alias matcher나 V3 local swap 구현을 공식 스킬에서 자동 실행하는 것은 아니다.

### Step 4. 실제 instance 관계 확인

B_instance는 각 이미지 내부의 역할, 행·그룹 소속, qualifier와 콘텐츠의 양립 가능성을 감사한다. 원본과 생성 사이 row index나 실제 값을 직접 매칭하지 않는다. 보이는 사실과 외부 규칙에 따른 해석을 구별한다. 예를 들어 집합건축물대장 B16의 계단·복도·승강기 행이 전유부에 위치한 사실은 확인할 수 있으나, 그것만으로 법적으로 잘못된 귀속이라고 확정할 수 없으면 unknown이다.

### Step 5. 작은 결함 재검증 — Atomic Verification

첫 대응 결과에서 발견한 누락, 추가, 잘못된 역할 및 instance 오류를 원자 명제로 바꿔 재확인한다. 완전 점수처럼 보이는 경우에도 중복·역할 일관성 및 일부 정상 대응을 감사한다.

예시 (설명용):

```text
Q1: 건물 자체의 도로명주소 필드가 존재하는가?
Q2: 해당 주소는 건물에 귀속되는가?  (requires Q1)
Q3: 소유자 주소는 존재하는가?        (matched control)
```

각 명제는 ID, semantic target, prerequisite IDs, 원본이 뒷받침하는 기대 polarity, 후보 응답(true/false/unknown), 양쪽 이미지 근거 및 판독 독립성을 기록한다. Q1이 부재하면 Q2는 blocked이며 조건부 진단에서 중복 결함으로 세지 않는다. 단, end-to-end graph F1에서 해당 missing edge가 사라지는 것은 아니다. 원본 질문만으로 후보의 임의 추가 필드를 찾을 수 없으므로 후보 inventory도 유지한다.

가능하면 이전 점수나 오류 가설을 노출하지 않는 fresh read를 수행한다. 같은 컨텍스트 재확인은 독립 측정이 아니다. 이 절차는 기존 A/B의 오류 확정을 위한 것이지 새로운 M1-C 또는 질문 평균 점수가 아니다.

### Step 6. 점수 및 결과 기록

확정된 TP/FP/FN, valid/invalid/unknown에서만 산식을 적용한다. `m1.json`에 다음을 저장한다.

- metric_id, scoring_policy, penalty_base, 모델 및 프롬프트 버전, 입력 provenance와 coverage, context_independence
- raw 관찰 경로, alignment_method, B_node_mapping, ambiguity_checks, small_defect_verification 및 atomic proposition log
- M1_A, M1_B.schema, M1_B.instance: raw_score, score, edit_ops, 해당 counts, 근거와 상태
- M1_B: 성분별 규칙에 따른 raw_score/score/status
- 전체 status, score:null, validated:false, automatic_approval:false

중요 unknown은 점수 null로 표현하고 확인된 실패는 보존한다. 역사적 label/contract 기반 CLI 및 M1-C는 기본 실행 대상이 아니다. M4/M5의 고정값·레코드 관련 관문도 이 변경으로 자동 이전하지 않는다.

## 5. 현재까지 진행 사항과 실제 검증 결과

다음 순서로 문제를 발견하고 설계에 반영했다. 실험에 사용한 기존 scoped 점수는 v4.1 전체 문서 점수로 소급 변경하지 않는다.

### 5.1 이미지 판독 탐색: 필드와 역할 분리 (v4)

기존 EVALUATION 원천 PNG 및 datasets/paired/v9의 원본·생성 PNG를 이용했다. 원본 서식의 fields.json은 업무 구조 배경을 파악하는 데 참고했으나 판독 정답으로 주입하지 않았다. 1차 6개 원천 서식·18쌍(9개 기존 통제, 9개 모델 생성)을 직접 판독하고 15개 모델 생성 결과를 추가했다. 누적 33쌍(모델 생성 24, 기존 통제 9), 원본 form 9종이며 모델 생성은 v9 실제 서식 18건과 u2 합성 기준 6건이다. 건축물대장, 근저당권, 원천징수, 송금, 퇴직연금 등의 복합 서식을 포함한다.

| 사례 | 기존 scoped 관찰 | 해석 |
|---|---|---|
| 정상 재배치 C0/V4 4쌍 | A/B 1.000 | 값·행 수·카드형 재배치 불변성 초기 확인 |
| 일반건축물대장 slotdrop | A/B 0.719 | 다수 필드 누락 감지 |
| 집합건축물대장 V4_A1 | A/B 0.9825 | 단일 필드 누락이 큰 문서에서 희석 |
| 근저당권 V4_B8 | A 1.000, B_schema 0.9643 | 필드 존재와 역할 귀속의 구분 필요 |
| 집합건축물대장 B16 | A=B_schema=1.000 | schema-only 평가 실패; instance 의심, 공식 B unknown |
| 급여명세서 역할 교란 | A=B_schema=1.000 | 실제 지급·공제 관계 audit 필요 |

1차 18쌍 중 7쌍에는 불확실 항목이 있었다. 탐색적 업무 field/role probe이며 full B의 전체 관계 전수 독립 감사가 아니다. E1~E4 표현 차이는 3개 실제 사례에서 비교했으나 독립 성능 비교는 미실행이다.

자료: [1차 HTML](report.html), [1차 JSON](results/visual_pilot.json), [확장 결과](results/extension.json), [통합 HTML](report_v4.html), [후속 프롬프트](prompts.md).

### 5.2 누적 결함 ladder: 민감도와 단조성

실제 기존 렌더를 흑백 변환 및 픽셀 편집해 같은 문서에 결함을 누적한 8개 PNG를 만들고 직접 확인했다. 별도 생성 모델의 출력이 아닌 통제 변형이다. 각 0 조건은 같은 전처리 baseline이다.

- 일반건축물대장: 41개 field scope에서 0/1/2/4개 삭제 → raw A 1.000/0.988/0.975/0.949.
- 급여명세서: 지급·공제 항목명을 바꾸어 0/2/4/6개 잘못된 소속을 생성. 10개 관계 probe의 raw B_instance 1.0/0.8/0.6/0.4, A와 B_schema는 1 유지.

해당 조건에서 방향성과 단조성은 확인했다. 알려진 결함과 post-hoc scope를 이용한 paired audit이므로 독립 H3 입증은 아니다. [활성 스킬 scoped smoke](results/skill_smoke.json).

### 5.3 Graph Matching: 어떤 정렬 방법을 가져올 것인가

[기술보고서](graph_matching/TECHNICAL_REPORT.md) · [사례집](graph_matching/comparison.html) · [요약](graph_matching/summary.json)

SGA/PSG-Score/SeSS-inspired 실험을 통해 exact, lexical affinity + assignment, alias bag, 일관된 endpoint mapping, neighborhood refinement를 비교했다.

| 방법 | 구성 그래프 21개 중 A/B 모두 정답 |
|---|---:|
| V0 exact | 15 |
| V1 lexical | 15 |
| V1b alias bag | 17 |
| V2 consistent endpoint | 17 |
| V3 neighborhood refinement | 19 |

- 독립 edge triple 매칭은 동일 후보 노드를 재사용하여 관계 오류를 숨기는 문제가 있었다. 일관된 endpoint map으로 해결한 사례를 확인했다.
- 중복 노드의 임의 매핑은 정상 관계도 오답으로 만들었다. 인접 관계를 고려한 V3가 두 구성 사례를 해결했다.
- 420개 노드/엣지 순서 변경에서 V2는 38회 점수 변화, V3는 0회. 33개 이미 정규화된 쌍의 기존 점수는 모두 재현했다.
- V3도 미등록 동의어 및 다국어 사례 2개에서 실패했다. 과거 raw reader 8쌍의 진단에서 필드 분할·명명 차이가 큰 문제임을 확인했다. pretrained embedding 및 새 VLM 독립 판독은 미실행이다.

**반영:** 의미적 근거를 갖는 1:1 대응, 단일 B node map, 주변 관계 기반 중복 정렬을 공식 스킬 필수 규칙으로 채택. 실험 lexical/alias 엔진의 자동 적용은 보류.

### 5.4 Atomic Verification: 결함 존재 확인

[기술보고서](atomic_verification/TECHNICAL_REPORT.md) · [사례집](atomic_verification/comparison.html) · [명제·응답·근거](atomic_verification/pilot.json)

실제 후보 10건과 원본 2장, 총 12장 이미지에 72개 명제를 적용했다. 확인된 결함 사례 5/5, 정상 대조 4/4, B16 unknown. 기존 scoped v4의 판정과 일치했다.

이는 작은 오류를 명제별로 추적할 수 있다는 feasibility 결과이며, 기존 v4 대비 recall 향상 또는 측정 노이즈 감소를 입증하지 않았다. 사전 결함 정보를 아는 같은 대화에서 시행했다.

**반영:** GrAPES/DSG-inspired 명제·의존성·근거 및 재검증 로그를 공식 alignment 절차에 추가했다.

### 5.5 Score Sensitivity: 결함 하나가 점수에 충분히 반영되는가 (v4.1)

[기술보고서](score_sensitivity/TECHNICAL_REPORT.md) · [사례집](score_sensitivity/comparison.html) · [계산 결과](score_sensitivity/results.json)

고정된 기존 관찰과 구성 그래프(33 이미지 probe, 8 ladder 관찰, 21 fixture, 105 합성 size/topology 설정)를 이용해 F1, SEMCAT-inspired WL 전파, 여러 편집 비용 cap을 비교했다. 새 VLM 판독 실험은 아니다.

100개 필드 중 한 개 누락에서 raw F1은 0.995이나 WL mix는 그룹 수 1/5/100에 따라 0.4975/0.8994/0.9941로 달라졌다. 동일 오류라도 그래프 hub 구조에 따라 감점이 크게 달라지는 이유로 기본 미채택했다. 5% cap은 동일 조건에서 0.95였다. 고정 count에서 87개 연속 삭제 비교의 역전은 없었다.

**반영:** 0.95^edit_ops cap과 raw score 병행, B 성분별 최소값, unknown null 유지. 단일 결함 감점을 확대했지만 VLM 판독 오류도 함께 확대할 수 있으므로 실제 노이즈와 판별 성능은 별도로 검증해야 한다.

### 5.6 개발 상태 요약

| 항목 | 현행 스킬 | 검증 상태 |
|---|---|---|
| A/B_schema/B_instance 정의 및 판독 스키마 | 반영 | 실제 이미지 scoped 탐색 |
| 의미 대응, 단일 endpoint map, 중복 관계 재정렬 | 반영 | 구성 그래프·정규화 회귀 |
| 원자 명제 및 의존성 재검증 | 반영 | 비블라인드 실제 이미지 10쌍 |
| v4.1 편집 비용 cap | 반영 | 고정 count/graph 산식 검증 |
| 별도 실험용 lexical matcher/WL 자동 적용 | 미채택 | 실패 원인 확인 |
| 독립 VLM 반복, 블라인드 정답, 다페이지 heldout | 미완료 | 내부망 검증 팩 준비 |
| KIE 학습 효용 및 5% 계수 보정 | 미완료 | 후속 연구 |

## 6. 스킬 실행 및 실험 재현

공식 실행은 [docgen-m1-semantic](../../../skills/docgen-m1-semantic/SKILL.md)을 사용한다. M1은 단순 Python 이미지 비교 함수가 아니라 VLM의 시각 의미 판독·정렬 프로토콜과 명시적 count 집계의 조합이다. 특정 임베딩 모델이나 legacy CLI에 의존하지 않는다.

### 내부망 검증 팩

[validation_pack/README.md](validation_pack/README.md)를 참조한다. 주 평가 41쌍(모델 생성 24, 통제 9, field ladder 4, relation ladder 4), 과거 진단 8쌍, 총 68 PNG와 익명 manifest, v4.1 스킬 스냅샷을 제공한다. 원본 Git blob과의 일치를 기존 작업에서 확인했다.

1. 승인된 경로로 validation_pack 전체 복사 후 `python verify_pack.py`로 검증한다.
2. 모델에는 `skill_snapshot/`과 해당 `inputs/`만 제공한다. `reference_only/` 및 변형 대응표는 모델 입력 금지.
3. 원본과 후보를 독립 컨텍스트에서 판독·동결한 뒤 정렬한다. 모델 버전 및 반복별 관찰, 매핑, m1.json을 저장한다.
4. 평가 동결 이후에만 reference_only를 확인한다. 기존 결과는 독립 gold가 아니라 scoped pilot이다.

이미지는 원본을 추가 마스킹하지 않았으므로 보안 정책에 따라 반입·사용한다. 제공된 페이지 및 공유 원본에 한정되는 자료다.

### 실험 자료 색인

| 파일·폴더 | 용도 |
|---|---|
| [report_v4.html](report_v4.html), [results/extension.json](results/extension.json) | 실제 이미지 및 누적 통제 사례 |
| [report.html](report.html), [results/visual_pilot.json](results/visual_pilot.json), [prompts.md](prompts.md) | 1차 연구 기록 |
| [nlp_semantic_graph.md](nlp_semantic_graph.md), [scene_graph_reuse.md](scene_graph_reuse.md) | 선행연구 및 설계 배경 |
| [graph_matching/](graph_matching/) | 매칭 연구, fixtures, 결과, 코드 및 회귀 테스트 |
| [atomic_verification/](atomic_verification/) | 원자 명제 pilot 및 증거 |
| [score_sensitivity/](score_sensitivity/) | 점수 민감도, WL 비교 및 v4.1 채택 근거 |
| [validation_pack/](validation_pack/) | 독립 내부망 평가용 자료 |

Node 18+ 환경에서 graph_matching의 `node run.cjs`, `node test.cjs` 및 score_sensitivity의 `node run.cjs`를 사용할 수 있다. 기존 실험은 연결 도구 환경에서 해당 JS 함수를 실행한 것이며 저장된 로컬 CLI 자체를 독립 checkout에서 실행 검증한 것은 아니다.

## 7. 앞으로 해야 할 일

현재 가장 큰 불확실성은 산식 자체보다 **VLM 판독 및 의미 대응의 독립적 신뢰성**과 **학습데이터 품질에 대한 지표의 실효성**이다. 기존 기록은 독립 API/외부 판독자 없이 같은 대화에서 수행한 탐색 연구와 고정 관찰 산식 검증이다.

| 우선순위 | 과제 | 검증 내용 |
|---|---|---|
| P0 | 내부망 모델 독립 반복 | 동일 41쌍 fresh read 5회 이상, 파일명 익명화, 입력 순서 변경. raw/adjusted 분산, unknown 비율, 소수 오류 recall/오탐 측정 |
| P0 | 독립 gold 및 전수 감사 | 모델 출력을 보지 않은 최소 두 판독자가 scope/field/role/instance를 독립 표기하고 불일치 조정. B16은 이미지 관찰과 외부 규칙 구분 |
| P1 | 표현 및 atomic audit ablation | E1~E4 독립 비교, v4 direct vs atomic review; 대응 precision/recall, 판정 안정성, 비용 비교 |
| P1 | 미사용 form 및 다페이지 검증 | form 단위 dev/holdout, 반복·다국어·복합 축과 다페이지 관계 포함. H1/H2/H3 재검증 |
| P1 | 5% cap 및 B min 정책 보정 | raw 및 2/5/10% cap 등 비교, 절대 오류 수와 문서 규모에 따른 편향·순위 역전, 실제 측정 노이즈 고려 |
| P2 | Downstream KIE utility | M1이 높은/낮은 생성데이터를 동일 규모·서식·난이도 조건에서 학습 비교해 실제 KIE ACC/F1과의 관계 검증 |

권장 비교 설계: 동일 원천과 변형군을 묶고 문서 단위 통계를 계산한다. 반복 호출을 독립 문서 표본처럼 세지 않는다. known defect/normal/unknown을 분리하고, scope 및 gold를 후보 점수를 보기 전에 고정한다. 실제 학습 효용이 확인되기 전까지 지표 합격 기준이나 M1 가중치를 확정하지 않는다.

**완료 기준:** 독립 판독 및 정렬 재현성, heldout 정상/오류 구분, 누적 결함 단조성, 판정불가 처리의 타당성을 보고한다. 정량 acceptance threshold는 측정 결과를 보고 사전 정의한 별도 검증셋에서 확정한다. 학습 효용은 별도 연구 결과로 구분한다.
