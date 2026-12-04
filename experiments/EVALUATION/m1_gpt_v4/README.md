# M1 GPT v4 — 의미 보존 평가 연구 (2026-12-04)

**최신 상태: M1 v4 공식 기본 스킬 연동 완료; 독립적 측정 타당성 검증은 미완료.**
[최신 통합 HTML](report_v4.html) · [24개 모델 생성 결과와 누적 변형](results/extension.json) · [활성 스킬 출력 smoke](results/skill_smoke.json) · [공식 M1 스킬](../../../skills/docgen-m1-semantic/SKILL.md) · [정본 명세](../../../skills/docgen-m1-semantic/references/v4_spec.md).

[NLP Semantic Graph 선행 연구 및 M1 설명](nlp_semantic_graph.md) — AMR, Smatch, S²match, Bamboo, SMATCH++.

[Scene Graph 평가 방법 재사용 검토](scene_graph_reuse.md) — SGA, PSG-Score, SeSS의 실제 대응 알고리즘 및 적용 실험 계획.

[Graph matching 기술보고서](graph_matching/TECHNICAL_REPORT.md) · [비교 사례 HTML](graph_matching/comparison.html) · [실행 결과 요약](graph_matching/summary.json): SGA/PSG-Score/SeSS-inspired 매칭 실험 완료. 21개 구성 그래프 중 V3 19개 정답, 33개 정규화 회귀 일치, 420 순서 변경에서 V3 변화 없음. 임베딩 모델 미실행 및 원시 판독 정규화 문제로 공식 스킬의 알고리즘 대체는 보류.

### 2차 변경 / 실제 수행 결과 (2026-12-04)
- M1-A field F1, M1-B schema relation F1 + candidate-local instance audit를 공식 기본으로 채택. 기존 M1-C/contract/label CLI는 역사적 모드로 격리. 종합 scalar 없음.
- M1-B는 적용 가능한 두 하위 점수의 min을 잠정 사용. B16은 기존 A=B_schema=1이지만 instance 관계 의심을 표시하고 B=null/unknown으로 처리. 이미지 근거만으로 실제 법적 귀속을 단정할 수 없다.
- 기존 paired 모델 생성 24건 전체를 직접 판독(이전 9건 + 추가 15건). v9 실제 서식 18건, u2 합성 기준 6건. 원본 form 9종. 이전 9개 통제까지 포함하면 33개 비교쌍. 업무 field/role probe 결과만 기록, full v4 B 전수 판독 미수행. 고저득점/unknown은 통합 HTML로 확인.
- 실제 PNG 누적 결함 8개를 추가. 일반건축물대장 기존 렌더 기반 0/1/2/4개 필드 삭제: A=1.000/0.988/0.975/0.949 (41개 scope). 급여명세서 기존 렌더 기반 0/2/4/6개 역할 오류: A=B_schema=1, 10개 지급·공제 관계 probe의 B_instance=1.0/0.8/0.6/0.4. 새 이미지 모두 직접 확인했다. 급여명세서 한정 scope의 활성 스킬 출력은 skill_smoke.json에 보존했다. 모든 평가가 동일 대화의 paired, post-hoc scope로 수행됐으므로 독립 검증으로 계산하지 않는다.
- E1~E4는 동일 관측의 표현적 차이를 3개 실제 사례에 비교했다. E4의 독립 프롬프트 성능 우위는 입증하지 못했다.
- 새 PNG는 기존 렌더를 흑백 변환 후 픽셀 조작한 테스트용이며, 별도 생성 모델이 만든 문서는 아니다. 필드 ladder는 기존 gen_opus_x1 PNG 상단 4셀 내부를 순차 제거; 관계 ladder는 u2/pay/I_p1 PNG 절반 해상도에서 첫 3개 지급/공제 항목명을 쌍으로 교환. 각 0 조건은 동일 전처리 baseline. 원래 값/행 수는 정답 비교 기준이 아니다.
- 남은 검증: 독립 E1~E4 재판독 및 반복/순서 안정성, 전체 문서의 모든 관계 전수 감사, 독립 외부 판독자, 다페이지 및 form 단위 holdout. 현재 도구에는 독립 VLM/API 실행 및 외부 판독자 접근이 없고 로컬 GitHub 네트워크 접근도 실패했다. 기존 파일럿 수치와 최종 지표의 검증 상태를 섞지 않는다.

---

## 1차 탐색 실험 기록 (이하 과거 상태 유지)
[HTML 사례집](report.html) · [판독/점수 JSON](results/visual_pilot.json) · [후속 실험 프롬프트](prompts.md)

## 왜 하는가
문서 이해 모델 학습데이터를 생성할 때, 원본의 값과 외형은 바뀌어도 정보 체계는 보존되어야 한다. 원본/생성 PNG를 VLM이 직접 보고 의미 구조의 동등성을 평가한다. M1-A는 정보 요소, M1-B는 정보의 역할과 소속. 라벨 일치, OCR 문자 정확성, 외형 유사도는 여기서 제외한다. 별도 Oracle track을 두지 않는다.

## 가설 (순서와 의도)
- H1 Invariance: 값/순서/레이아웃/허용된 반복 수를 바꾸어도 점수가 유지된다.
- H2 Sensitivity: 필드 누락/추가/의미 변경, 관계 훼손에 선택적으로 반응한다.
- H3 Monotonicity: 동일 문서에 동일 유형의 결함을 누적하면 해당 지표가 내려간다.
- 최종 실효성: 통제 변형을 보지 않은 실제 생성 결과에서도 고득점/저득점 사례가 의미적으로 납득된다.

## 데이터 출처와 선정
기존 EVALUATION m1_v3의 이미지, m1_validation_v2/pilot/sources의 원천 PNG, datasets/paired/v9의 원천과 생성 PNG를 사용했다. 기존 판독 JSON이나 v3 점수를 재사용하지 않았다. document_gen/docgen_share/docgen/forms에서 building_register, collateral_agreement, gov_building_general, gov_withholding, overseas_remittance_application의 fields.json을 확인했다. 예컨대 building_register의 common/exclusive 리스트는 동일 헤더가 서로 다른 의미 역할을 갖는다. 일부 form의 look에는 템플릿/PDF만 있으므로 직접 PNG 대신 기존 EVALUATION 렌더를 사용했다. fields.json은 모든 화면 필드를 포괄하지 않으므로 정답으로 주입하지 않았다.
- 복합 사례 6종: 집합건축물대장(반복 그룹 4개, 중복 헤더), 일반건축물대장(병합 헤더와 두 표), 근저당권설정계약서(당사자 역할, 동일 성명/주소), 원천징수영수증(두 축 분류, 중첩), 외화송금신청서(4개 역할, 다국어), 퇴직연금 신청서(중첩 그룹과 반복 상품).
- 18쌍 = 기존 통제 변형 9 + 모델 생성 9. 원천 6개. 4종의 실제 서식 기반 v9 생성 결과 포함. 나머지 2종은 form 기반 합성 원천이다. 제공된 1페이지에 한정; 다페이지 전체 실험은 미수행.
- 기존 paired 카탈로그 100개 중 모델 생성 24개 전부를 평가한 것은 아니다. 이번 9개 자연 생성은 편의표본이다. 후속 holdout은 미사용 form 단위로 분리한다.
- 개인식별 값은 결과 JSON에 옮기지 않는다. 원본/생성 이미지 파일은 기존 저장소 경로만 참조한다.

## 1차 표현 설계 및 이미지 파일럿
실제 PNG 24개(원본 6, 후보 18)를 GPT-6.2 대화에서 직접 확인했다. 독립 실행 API 호출이나 블라인드 반복은 아니며, 이미지를 본 뒤 field scope를 정한 탐색적 audit이다. 결과는 연구 가설을 확정하는 통계가 아니다.
E1 flat field는 이름/주소/실명번호의 역할을 잃는다. E2 hierarchy는 소속을 유지한다. E3 typed relation graph는 교차축, 공동 소속 및 record-level 관계까지 확장 가능하다. E4는 보이는 라벨과 이미지 근거를 추가해 추정 관계와 관측 관계를 구분한다. 이번 파일럿은 E2와 role edge(E3의 부분집합), 육안 근거(E4의 일부)를 결합한 초기 표현만 사용했다. E1~E4 독립 프롬프트 비교는 미실행. 결과 JSON의 observed_candidate_fields는 직접 판독에서 정리한 관측 목록이며 API 원문 출력은 아니다.

### 점수 정의 (잠정)
업무 필드 scope에서 한 의미 타입을 역할/반복그룹마다 한 번 세고, 실제 반복 행 수는 무시한다. 표시된 빈 입력칸도 해당 필드가 표현되면 포함. 고정 안내문, 장번호/장식, 내부 결재란은 이번 scope에서 제외. 일부 복합 라벨은 한 단위, 교차축 개별 셀은 미전수. 따라서 점수는 full M1이 아니라 scoped probe 점수다.
- A: 역할을 제거한 필드 타입 multiset의 1:1 대응 F1. 동일 이름/주소가 여러 역할에 있으면 개수는 유지한다. 필드 타입의 동의 표현은 이미지 맥락에서 정렬한다.
- B: role path + field type을 결합한 typed belongs-to edge의 F1. 여기에는 개별 레코드 동등성은 아직 포함되지 않는다. A/B가 같은 오류로 동시 하락할 수 있다.
- F1=2TP/(2TP+FP+FN). 확실한 누락, 추가/재귀속, 불확실 항목을 반드시 출력. 불확실 항목은 모두 누락 vs 모두 정상이라는 조건부 점수 범위(미관측 추가 필드에 대한 통계적 신뢰구간 아님).
- 종합 가중치 및 합격 threshold는 아직 정하지 않는다.

## 1차 결과와 판단
| 가설 | 실제 관찰 | 판단 |
|---|---|---|
| H1 | C0와 V4 2종씩, 모두 A/B 1.000 (4쌍). 행 수와 값 변경, 카드형 재배치 | 제한적 지지. scope/선정 post hoc |
| H2 필드 | 집합건축물대장 V4_A1 A/B 0.982; 일반건축물대장 slotdrop A/B 0.719; 원천징수 slotdrop 0.914 | 누락 방향은 정상, 큰 문서에서 단일 오류 희석 |
| H2 관계 | 근저당권 V4_B8 A=1.000, B=0.964; 실명번호 귀속 오류 | role edge가 독립적인 신호를 제공 |
| H2 관계 반례 | 집합건축물대장 B16 A=B=1.000, 공용 행이 전유부로 이동 | **미검출**. schema-only B로는 부족 |
| H3 | 동일 원본 V4 → V4_A1 한 단계 누락 비교만 존재 | 미입증. 누적 0/1/2/4 단계와 관계 오류 ladder 필요 |
| 실제 생성 | 9쌍: 건축물대장 2개 A/B=1; 퇴직연금 Haiku 0.750~0.824; 원천징수 및 송금의 중첩으로 불확실 항목 발생 | 초기 순위 타당성 사례 확보, 독립 전문가 판정 미수행 |

18쌍 중 7쌍에 불확실 항목이 있다. B16은 확정 실패 사례이며 1.000을 성공으로 세지 않는다. 일부 문서의 위치/겹침 자체는 M1 결함이 아니다. 실제로 의미를 더 이상 파악할 수 없을 때에만 누락 또는 unknown이다.
B16의 핵심은 공용/전유 헤더와 컬럼이 모두 보존된 상태에서 레코드 소속만 훼손된 것이다. 원본과 생성 값 변경이 허용되므로 행 값을 직접 대조하면 정상 생성도 감점한다. 다음 버전은 문서 자체의 의미(예: 사용 용도와 역할의 양립 가능성, 행/그룹 연결 근거)를 읽어야 한다. 두 이미지에서 관찰할 수 없는 진짜 귀속 관계는 원리상 판단 불가이며, 도메인 규칙을 추정으로 단정하지 않는다.

## 다음 실험 순서 / 완료 기준
1. 표현 방식: 동일 이미지에 E1–E4 프롬프트를 각각 새 세션에서 적용, 원문 출력을 보존한다. 복합 서식을 포함한 form 단위 dev/heldout 분리. 판독자가 A/B/C 변형의 정답과 파일명을 모르게 한다. 독립 사람이 이미지에서 필드/관계를 표기하고, 표현 결과의 누락·잘못된 역할·근거 정확도를 비교한다.
2. 가설 검증: 기존 A/B/C 사례 활용 및 부족한 결함 누적 ladder 보강. A는 값/반복수만 변경, B는 형태 대변형, C는 필드 삭제 및 관계 교란. 동일 원본/동일 생성본 기준으로 0,1,2,4 결함을 누적해 방향/동률/역전율을 보고. 불가능한 경우 N/A. H1 변화량, H2 정상 오탐/결함 미탐, H3 pairwise ordering을 문서별로 기록한다. 판정불가는 별도 집계. H2의 B16을 반드시 별도 stress test로 유지.
3. 표현 및 비교 정책 확정: 필드 granularity, 동의어, 빈 칸, 선택지, 고정 안내문, 역할, 교차축, record-level relation, unknown 정책을 동결하고 heldout에 적용한다. VLM 모델/버전/해상도/프롬프트 해시/반복/입력 순서 기록. 동일 이미지 반복·순서 반전 안정성 측정.
4. 실제 생성 평가: paired 24개 모델 생성 및 validation_20261202 등에서 유효 쌍을 추가. 원본/생성 이미지 나란히, 고/저득점, A high/B low, 오탐·미탐·unknown, 근거를 HTML로 저장. 최소 두 독립 판독자의 일치율을 함께 보고. 실제 KIE 학습 효용과의 상관은 별도 후속 연구로 남긴다.
5. 이후 M2~M5에도 이 구조(의도, 가설, 입력 쌍, 비교 정책, 실패 사례, 사례집)를 동일하게 적용한다.

## 관련 연구 (표현 후보의 배경)
- FUNSD: https://arxiv.org/abs/1905.13538 — semantic entity/link.
- SPADE: https://aclanthology.org/2021.findings-acl.28/ — spatial dependency parsing.
- VRDU: https://arxiv.org/abs/2211.15421 — 반복·계층 필드 문서 추출.
- DocILE: https://arxiv.org/abs/2302.05658 — field와 line item.
이 연구들은 문서 추출 연구이며 생성 이미지 간 의미 동등성을 직접 입증한 논문은 아니다. 현재 실험에서 재검색/원문 검증하지 않았으므로 세부 성능 수치는 인용하지 않는다.

## 재현 및 변경 범위
기존 브랜치 exp-a/u2-gpt-followup의 신규 폴더만 수정. 원천 파일, 기존 v3, 공식 skills 미변경. JSON의 경로는 checkout 루트 기준, HTML은 로컬에서 연다. 아직 별도 자동 VLM 실행, 독립 E1–E4 비교, multi-page 및 H3 ladder 실험을 하지 않았다. 이 제한을 감추지 않고 다음 세션에서 이어서 진행한다.

**후속 반영 (2026-12-04):** 공식 v4 스킬에 evidence-backed 1:1 matching, 단일 role-aware endpoint map, 주변 관계 기반 중복 노드 재조정, near-perfect 소수 오류 재검증을 필수 규칙으로 반영했다. 실험 lexical/alias 엔진 자체는 채택하지 않았다. [소수 오류 및 측정 노이즈 분석과 선행연구](graph_matching/small_defect_resolution.md). F1 산식은 유지, 독립 VLM 반복 실험은 미실행.

**2026-12-05 KST: 소수 의미 오류 원자 검증 파일럿.** [기술보고서](atomic_verification/TECHNICAL_REPORT.md) · [이미지별 HTML](atomic_verification/comparison.html) · [질문·근거·응답](atomic_verification/pilot.json). 실제 이미지 12장, 후보 10건, 72개 질문. 확인된 결함 5/5, 정상 대조 4/4, B16 unknown. 기존 scoped v4와 동일 판정; 독립적 개선/노이즈 추정 미입증. DSG/GrAPES식 질문·의존성·근거 포맷을 공식 v4 targeted review에 반영, 산식 유지. 과거 연구 절의 미변경/미실행 표기는 당시 상태이며 이 후속 기록이 최신이다.

**2026-12-05 KST: M1 v4.1 점수 민감도 실험 및 반영.** [기술보고서](score_sensitivity/TECHNICAL_REPORT.md) · [비교 HTML](score_sensitivity/comparison.html) · [계산 결과](score_sensitivity/results.json). 고정 관측과 구성 그래프로 F1/WL/편집 비용 cap 비교. 41개 필드 중 1개 누락 raw .987654 → adjusted .95, 2개 → .9025. WL은 같은 100개 필드 중 1개 누락에서 그룹별 .497~.994로 과민/둔감해 기본 미채택. v4.1 기본 score=min(raw_score,.95^edit_ops), raw 보존, A/schema FP+FN, instance invalid, B min, unknown null 유지. 5%는 잠정, 독립 VLM 및 학습 효용 검증 미완료. 과거 산식 유지 기록은 당시 상태. M4/M5 자동 관문 변경 없음.

**내부망 검증 데이터 팩:** [validation_pack](validation_pack/README.md) — 주 평가 41쌍 및 과거 진단 8쌍, 68 PNG, 익명 manifest, M1 v4.1 스킬 스냅샷, 결과 비교용 reference_only 포함. 이미지 및 원본 Git blob 일치 확인. 모델에는 inputs와 핵심 스킬만 제공.
