# Scene Graph 평가 연구 재사용 검토 (2026-12-04)

목적: 새로운 지표라는 주장보다 기존 검증된 방법을 재사용한다. 현행 v4는 VLM이 의미 대응을 직접 판단하는 방식이다. 아래 후보를 같은 실제 이미지의 동결된 판독 그래프에서 비교하고, 통과한 방법만 공식 스킬에 반영한다.

## 원문 방법
- SGA (Wu et al., HI-AI@KDD 2024), https://human-interpretable-ai.github.io/assets/pdf/10_SGA_Scene_Graph_Alignment_f.pdf , §2–3: GPT-4o zero-shot 그래프 생성, 노드/관계 직렬화의 embedding 유사도, weighted bipartite assignment(linear_sum_assignment), 별도 global score. 이미지 그래프에는 텍스트 그래프를 조건으로 제공하며 원 논문의 목적은 단방향 text coverage이다.
- PSG-Score (Deng et al., ICCV 2025), https://openaccess.thecvf.com/content/ICCV2025/papers/Deng_Leveraging_Panoptic_Scene_Graph_for_Evaluating_Fine-Grained_Text-to-Image_Generation_ICCV_2025_paper.pdf , §4.2: BERT 기반 의미 대응, GED 유사 그래프 최적 대응, matched/unmatched node/edge TP/FP/FN 및 F1. 전경/배경 구분으로 추가 객체 감점 범위를 정한다.
- SeSS (Fan et al., arXiv 2024), https://arxiv.org/html/2406.03865v2 , §III-B: CLIP 초기 노드 유사도, 인접 노드/관계의 matching 결과를 반복 전파, KM 최대 매칭, 전체 이미지 CLIP 점수와 결합.

## 재사용 우선순위
1. SGA의 의미 유사도 기반 1:1 대응과 unmatched 허용을 우선 비교한다. 임베딩은 후보 검색에 사용하고, 동의어의 실제 의미 동등성은 문맥/근거로 확인한다. 임계값은 문서 검증셋에서 선정한다. 송금인/수취인, 총액/단가 등 유사하지만 다른 타입은 hard negative.
2. PSG-Score의 노드/엣지 삽입·삭제·치환, TP/FP/FN을 유지한다. 단, 별도 A/B와 evidence 및 unknown 정책을 보존한다. B의 edge 대응은 하나의 일관된 role-aware node mapping을 사용하며 각 edge마다 독립적으로 endpoint를 재대응시키지 않는다. 방향/역할이 반대인 relation을 유사도만으로 같다고 하지 않는다.
3. SeSS의 neighborhood-aware mapping을 동명이 필드(성명/주소/계좌번호)에서 시험한다. A는 role qualifier를 제외한 필드 타입 대응을 유지하고, B용 mapping에서만 역할·이웃 관계를 활용한다. 그래프 정렬 때문에 실제 잘못된 소속을 정상으로 재해석하면 실패다.
4. SGA의 조건부 판독은 독립 판독 후 unresolved evidence 재확인에 한정한 비교 후보로 둔다. 기대 그래프를 첫 판독에 주면 누락 환각 위험. SGA의 중요도/전체 점수, SeSS의 전체 이미지 CLIP, PSG의 segmentation·전경 정책은 기본 도입하지 않는다. 값/레이아웃 불변성과 충돌하거나 필요성이 미입증됨.
5. 기존 B-instance는 유지한다. 스키마 그래프가 동일한 급여 지급/공제 오류를 graph matching만으로 해결할 수 없다.

## 비교 실험
같은 이미지, 같은 frozen observation, 같은 semantic scope로 (V0) 현행 VLM alignment, (V1) SGA-style semantic one-to-one alignment, (V2) role-aware endpoint-consistent mapping, (V3) 필요 시 SeSS neighborhood refinement 비교. 후보 매칭에 dummy/unmatched 허용. embedding similarity는 점수 자체가 아니라 대응 후보이며 semantic equivalence 확정 후 F1. 양방향 순서, 동의어/반의 역할, 중복 필드, 정상 행 증가, 잘못된 귀속, 추가/누락, B16 unknown을 검증. 기존 실제 PNG ladder 및 24개 생성본, 별도 holdout 사용. 사람 adjudication 기준을 정하고 matching precision/recall, H1~H3, unknown, 실행 비용을 보고한다. 정확도 또는 안정성이 개선되지 않으면 복잡한 방법은 폐기. 모델 호출/임베딩 실행 및 독립 검증 없이 공식 산식 변경 금지.

## 상태
원문 방법 확인과 적용 설계만 수행. 새로운 matching 구현이나 실험 결과는 아직 없다. PDF 페이지 screenshot은 접근 오류로 확인되지 않았으며 원문 추출 텍스트로 방법을 확인했다. 기존 M1 공식 스킬 미변경.

## 실행 결과 (2026-12-04)
[기술보고서](graph_matching/TECHNICAL_REPORT.md) · [사례 비교 HTML](graph_matching/comparison.html). 1:1 assignment, endpoint consistency, neighborhood refinement 실행 완료. V3의 구조적 개선은 확인됐으나 lexical/alias-only matcher는 raw 관측에 부적절하다. 실제 임베딩과 독립 VLM 대응 비교 미완료. 기존 공식 스킬 산식/매칭 엔진 대체는 하지 않는다.
