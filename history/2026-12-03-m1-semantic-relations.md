# M1 의미 관계 검사 추가 — 2026-12-03

사용자는 필수 필드 존재와 이미지–라벨 일치만으로 Semantic을 대표할 수 없다고 지적했고, 의미 요소·의미 관계·학습 주석의 세 검사로 업데이트를 요청했다.

training_semantic v2는 semantic_elements, semantic_relations, image_label_agreement를 별도 보고한다. required_structure는 요소 검사의 호환 별칭이다. 새 semantic_relations.py는 소스에서 판독한 role_of/belongs_to 규칙과 생성 렌더에서 별도로 판독한 실제 역할/소속을 비교한다. 값·행 수·순서를 원천에 고정하지 않는다. 반복 관계의 대상은 후보별 레코드 변수로 치환한다.

contract.relations에는 id/field/predicate/target/meaning을, observed.relations에는 rule_id/field_id/state/target/page/bbox/evidence를 기록한다. relations_complete로 관계 판독 범위를 구분한다. 판독 카탈로그는 기대 target을 제외한다. HTML ID나 라벨 일치만으로 관계를 증명하지 않는다. 스킬은 소스 이미지+HTML에서 내부 contract를 작성하며 별도 source_relations.json과 관계 도출 근거를 보존한다.

라벨 F1=1이어도 잘못된 역할/귀속이면 전체 fail이다. 규칙/판독 누락은 not_run/unknown이며 자동 pass로 전환하지 않는다. 미판독/불완전 관계는 partial, 최종 score=null. 상위 score는 라벨 F1 범위이고 세 검사의 평균이 아니다. 실제 이미지 판독의 타당성, 자동 그래프 추출/익명 행 매칭, 일반 문장 의미 추론은 검증하거나 구현한 것이 아니다. 기존 --expected 원천 보존 API와 다른 지표는 변경하지 않았다.

검증: M1 52개(기존 원천 보존 29개 + 학습데이터/관계 검사 23개), 전체 회귀 138개가 python -X utf8 -m unittest discover -s tests -p 'test_*.py'로 통과했다. git diff --check 통과. 새 사례는 라벨 일치와 동시에 역할 오류, 동일 값의 다른 항목 귀속, 관계 판독 누락/불완전/미판독, 증거·좌표·규칙 검증, CLI 및 기대 target 비공개를 확인한다. 실제 이미지로 새 관계 판독을 검증한 결과는 아니다.
