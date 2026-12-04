# NLP semantic graph 연구와 M1의 연결 (2026-12-04)

## 한 줄 정의
M1은 원본과 생성 문서의 실제 이미지에서 의미 요소와 의미 관계를 VLM으로 추출하여, 값과 레이아웃의 변화에 불변인 정보 구조 보존도를 평가하는 지표다.

## 선행 연구 (ACL Anthology 서지 및 공개 설명 확인)
| 연구 | 핵심 개념 | M1과 연결 |
|---|---|---|
| [Banarescu et al., Abstract Meaning Representation for Sembanking, LAW 2013](https://aclanthology.org/W13-2322/) | 문장의 의미를 개념과 관계 그래프로 추상화 | 표면 표현과 의미 구조 분리 |
| [Cai & Knight, Smatch, ACL 2013](https://aclanthology.org/P13-2131/) | 그래프 변수 대응 후 triple 일치 F1 최대화 | 의미 요소 및 관계 대응을 별도 평가하는 기반 아이디어 |
| [Opitz et al., AMR Similarity Metrics from Principles, TACL 2020](https://aclanthology.org/2020.tacl-1.34/) | Smatch/SemBleu 비교 및 S²match의 개념 유사성 반영 | 동의 표현 대응, 과도한 의미 일반화 검증 |
| [Opitz et al., Weisfeiler-Leman in the Bamboo, TACL 2021](https://aclanthology.org/2021.tacl-1.85/) | 의미 보존/변경 그래프 변환에 대한 stress test | H1 불변성·H2 민감도 검증의 직접적인 비교 대상 |
| [Opitz, SMATCH++, Findings EACL 2023](https://aclanthology.org/2023.findings-eacl.118/) | 의미 그래프 평가 표준화와 세부 의미 측면별 점수 | A/B 분리 평가 및 대응 정책 검토 |

## 차별화와 주의점
AMR은 자연어 문장의 실제 사건·개체·의미를 표현하지만 M1은 문서 이미지의 추출 가능한 정보 스키마와 역할 관계를 평가한다. 원본 값과 허용된 반복 레코드 수는 바뀌어도 된다. VLM이 실제 이미지 근거와 함께 의미 필드 및 관계를 읽으며, M1-A는 역할을 제외한 필드 타입의 multiplicity-aware F1, M1-B는 typed schema relation F1과 candidate-local instance relation audit를 별도로 보고한다. 현행 min 집계는 잠정적이다. M1은 AMR 표준 그래프나 Smatch/S²match 구현을 그대로 사용하지 않는다. Grounded Semantic Graph/E4도 이번 연구의 표현 후보 이름이지 NLP 표준 알고리즘 명칭이 아니다. 근거 위치는 관계 관측을 확인하기 위한 것이며 외형 일치 점수는 아니다. 이미지에서 확인할 수 없는 관계는 unknown. 학습 라벨 정합성은 M1 범위 밖이다.

## 설명 예시
외화송금신청서의 송금인·수취인 이름과 계좌번호가 보존되면 값과 표 배치가 바뀌어도 M1은 높아야 한다. 계좌번호 필드가 누락되면 A가 낮아지고, 계좌번호의 송금인/수취인 귀속이 의미적으로 잘못되면 B가 낮아져야 한다. 이 예시는 개념 설명이며 실제 점수를 단정하지 않는다.

## 후속 검증
1. Smatch류 정렬에서 동의어 허용과 role swap 감점의 균형을 검토한다. 단어 유사도만으로 buyer/seller 등 반대 역할을 동일하게 취급하지 않는다.
2. Bamboo의 의미 보존/변경 stress test 설계와 기존 M1 H1/H2/H3를 대조한다.
3. 이미지 기반 evidence-grounded 표현과 관계 audit가 독립 VLM 판독에서 얼마나 유효한지 비교한다. 현행 paired pilot만으로 독립 타당성이나 KIE 학습 효용은 입증되지 않았다.
4. 기존 공식 스킬의 산식이나 프롬프트 변경은 별도 실험 후 수행한다.

이 기록은 관련 연구 연결 및 설명을 위한 문서이며, 새로운 실험 실행 또는 지표 변경 기록이 아니다.
