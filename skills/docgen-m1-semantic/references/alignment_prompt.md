# Semantic alignment and calculator adapter prompt

Use AFTER raw image observations are saved. This stage may see source/candidate observations, HTML analysis and labels. It must preserve them and reference evidence instead of editing them. No VLM/API adapter is bundled: the agent prepares these artifacts, then the existing Python calculator scores them.

## A. Source-contract mode

Inputs: source_observation.json, user task scope and html_analysis.json.

1. 원천의 로컬 field/entity/record와 근거를 읽고 의미 목록을 만든다.
   기본 대상은 주요 데이터 필드다. 역할 구분과 한정어·단위를 보존한다.
   일반 안내문·장식·약관 전문은 기본 필수 요소로 추가하지 않는다.
2. source_observation의 실제 문구와 역할 근거로 canonical 필드 ID와 meaning을 정한다.
   HTML 키는 대응/별칭 후보일 뿐이다. 소스 근거보다 우선하지 않는다.
3. 이름이 같아도 신청인/예금주/대리인처럼 역할이 다르면 필드를 분리한다.
   표의 각 물리 행 대신 논리 레코드 스키마를 반복 패턴으로 만든다.
   원천 레코드 개수/값/순서를 고정하지 않는다.
4. 소스의 중요한 필드는 HTML 대응이 없어도 required 기준에 남긴다.
   원천에 없는 필드를 해당 문서라면 있을 법하다는 이유로 추가하지 않는다.
   조건부/선택적 영역은 그 근거를 남기고 일괄 필수화하지 않는다.
5. 소스에서 확인된 역할/소속을 role_of/belongs_to 규칙으로 만든다.
   필드 ID 문자열에서 추론한 관계가 아니라 소스 구획·명칭·머리글 근거를 인용한다.
   반복 field/owner 패턴은 같은 레코드 변수를 사용한다.
   현재 계산기는 relation rule마다 최소 1개 발생을 요구하므로,
   부재가 허용되는 그룹은 관계 규칙으로 몰래 필수화하지 않는다.
   조건부 관계를 표현하지 못하면 adapter_limitations와 준비 미확인에 남긴다.
6. contract에는 예상 데이터 값을 넣지 않는다. value 타입은 보수적으로 고정한다.
   선택 상태·빈칸 정답·업무 계산식·위치 일치는 요청된 범위일 때만 고려한다.
7. contract_derivation.json에 각 필드/관계의 source local ID와 evidence ID,
   HTML counterpart/absent, canonical ID, 포함/필수/제외 근거와 unresolved를 기록한다.
   주요 관계를 표현할 수 없거나 근거가 불명확하면 preparation=partial이다.

8. (G0-d) 원천이 여러 장이면(같은 서식의 서로 다른 인스턴스) 모두 관찰한 뒤 범위를 정한다.
   모든 원천에 보이는 주요 필드는 required=true, 일부 원천에만 보이는 조건부 필드는
   required=false로 범위에 넣는다. 원천 한 장에 안 보였다는 이유로 범위에서 빼지 않는다.
9. (G0-a 값 단위) 실제 학습 라벨의 키 목록(값 없이)이 주어지면 contract 필드의 단위는
   라벨 키를 따른다: 라벨 키 하나 = contract 필드 하나. 화면에서 한 덩어리로 보이는 값이
   라벨 키 둘에 걸치면(예: 한글 금액 + 숫자 금액) 필드를 둘로 나눈다. 라벨에 없는 주요
   원천 필드는 그대로 범위에 남기되 derivation에 `label_key: null`로 적는다.
10. (G0 2차) 모든 contract 필드에 required를 true/false로 **명시**한다(생략 금지: 생략은 false로 읽혀 요소 검사가 비게 된다).
    라벨 키에 대응하는 요소가 원천 이미지에 데이터 글자로 보이면 범위에 넣는다. 과제 범위가 명시적으로 제외한
    것(체크박스 선택 상태, 도장·서명 이미지, 로고)만 뺀다. '안내문 같다'는 판단만으로 보이는 라벨 키를 빼지 않는다.
    과제 범위에서 제외한 라벨 키는 contract 필드로 넣지 않는다(required=false 로도 넣지 않는다: 넣으면 그 라벨이
    채점 범위에 들어와 extra 로 계산된다). required=false 는 '범위 안이지만 일부 인스턴스에만 나타나는 필드'에만 쓴다.

Output: contract.json per spec.md and contract_derivation.json.
Freeze the source/task scope across candidates. Do not narrow it after a poor candidate or score.

## B. Comparison mode

Inputs: frozen source/candidate observations, contract/derivation, HTML analysis and optional real labels.

1. 먼저 각 이미지의 로컬 의미 그래프를 그대로 재구성한다.
   역할·한정어·표 머리글·논리 레코드 경계를 기준으로 대응 후보를 만든다.
   좌표 동일성, 원천과 같은 값, HTML 키 동일성을 의미 대응의 정답으로 쓰지 않는다.
2. 결과를 matched/missing/extra/ambiguous로 기록한다.
   의미가 동등한 필드명 변화는 근거를 기록하고 허용한다.
   '성명'처럼 일반적인 명칭은 구획/소속 근거를 함께 사용해야 한다.
   신청인 성명을 예금주 성명으로 억지 대응시키지 않는다.
3. 반복 항목은 소스 개별 행과 일대일 대응시키지 않는다.
   후보의 논리 레코드마다 독립 로컬 record ID를 유지하고 canonical 후보 레코드로 변환한다.
   같은 값의 서로 다른 발생은 보존한다. 값으로 매칭하거나 최고 점수의 매칭을 고르지 않는다.
4. HTML의 intended binding과 화면의 actual interpretation을 분리한다.
   화면이 예금주 생년월일이고 코드 키는 신청인 생년월일이면 충돌을 보존한다.
   그 필드를 실제 화면 의미로 매핑하고, 원본 annotation의 잘못된 선언을 수정하지 않는다.
   따라서 필요한 요소 누락/추가 또는 라벨 불일치로 나타날 수 있다.
   단지 관계 실패 예시를 만들려고 없는 의도/필드 연결을 발명하지 않는다.
5. 실제 관계의 target은 후보 관찰의 owner/role 근거에서 변환한다.
   canonical 필드 ID나 contract.target을 복사해 관계 일치를 만들지 않는다.
   field와 관계 판단이 같은 관찰 근거를 쓰면 이를 shared_evidence로 기록한다.
   그것을 독립된 두 번의 확인이라고 주장하지 않는다.
6. 후보 관찰의 빈칸/미판독을 보존한다. 원천에만 있는 필드는 후보에 생성하지 않는다.
   owner가 모호하면 값이 읽혀도 관계는 unknown이다.
   새 in-scope 발생은 보존하고, out-of-scope 제외는 이유를 남긴다.
7. 자료 구조의 필드/증거 참조, 문서 ID/페이지, 모든 scope 항목의 대응 상태를 확인한다.
   형식 보정은 원문 관찰을 바꾸지 않는 별도 변환이다.
   다시 읽기가 필요하면 새 관찰 버전을 저장하고 변경 근거를 남긴다.

Output alignment.json:
{
  "schema_version":"docgen-semantic-alignment-v1",
  "source_document_id":"...",
  "candidate_document_id":"...",
  "element_mappings":[
    {
      "canonical_id":"applicant.name",
      "source_field_ids":["F1"],
      "candidate_field_ids":["F8"],
      "status":"matched",
      "source_evidence_ids":["V1"],
      "candidate_evidence_ids":["V12"],
      "basis":"구획 제목과 필드 문구가 같은 역할",
      "alternatives":[]
    }
  ],
  "relation_mappings":[
    {
      "rule_id":"applicant.name.role",
      "candidate_field_id":"F8",
      "candidate_owner_id":"E3",
      "actual_role":"신청인",
      "canonical_actual_target":"applicant",
      "candidate_evidence_ids":["V10","V12"],
      "status":"matched",
      "shared_evidence":true
    }
  ],
  "html_binding_mappings":[],
  "unresolved":[],
  "adapter_limitations":[]
}

IDs in this example are illustrative. Use actual observation references. Relation status can be matched/mismatch/missing/ambiguous. HTML binding mappings must retain original declared key/value and code_refs plus actual candidate meaning and evidence, not a repaired label.

### B-1. 필드 ID(정체성)와 역할(관계)을 서로 다른 근거로 정한다 (G0-b)

- **canonical ID = 그 값이 무엇으로 의도되었는가.** 후보 HTML이 주어지면, 이미지 필드를
  렌더한 HTML 요소의 선언 바인딩(data-field 등 라벨 키)을 ID로 쓴다. 이미지 필드와 HTML 요소의
  대응은 화면 위치·필드 문구·표시 텍스트로 찾는다(값은 이미지 판독값을 쓰고 HTML 값으로 바꾸지 않는다).
  선언 바인딩이 없으면 필드 문구(캡션)로 정하고, 문구가 '성명'처럼 일반적이면 블록 순서를 쓴다.
- **relation target = 화면이 그 값을 누구의 것으로 보여주는가.** 이미지의 구획 제목·소유자 블록·
  표 머리글·레코드 경계만으로 정한다. ID·HTML 키·contract target에서 추론하지 않는다.
- 둘이 다르면 그대로 둔다. 예: HTML은 grantor.name인데 화면 구획 제목이 '수임인'이면
  ID=grantor.name, target=agent → wrong_role_or_binding. 이것이 관계 검사가 잡아야 하는 결함이다.
  역할을 보고 ID를 바꾸면 관계 검사가 항상 통과하는 동어반복이 되므로 금지한다.

## C. Convert frozen mappings into calculator JSON

Follow spec.md for full schemas. This is a constrained adapter, not a new image read.

- observed.json facts: mapped candidate fields -> canonical ID, exact candidate state/value, actual candidate page/bbox/evidence. Each evidence string identifies original field/evidence references. Missing fields remain absent. Known additional in-scope occurrences get distinct IDs preserving semantic scope. Do not flatten all extras into out-of-scope IDs.
- Value boundary (G0-a, revised after the first G0 rerun): a fact value is exactly the visible text that corresponds to the extent of the bound element (the data-field / label-key element), no more and no less. Text printed outside that element (e.g. `대표이사 ` before the name span) is excluded; text inside it (e.g. `금 … 원정`, a leading `1. ` number, a trailing `귀중`) is kept even if it looks like form wording. Apply this when converting candidate reads too: if the frozen read includes text outside the bound element (e.g. `대표이사 강순준` while the span holds only the name), the fact value drops that outside text; record the trim in alignment.json and leave the raw read unchanged. Without HTML bindings, follow the label key's meaning. Multi-line values are joined with a single space; do not insert new separators such as ` / `. When one visible span carries several label keys, emit one fact per key citing the same evidence and record shared_evidence.
- Confirmed absence (G0-c): when the inventory stays incomplete because of an unrelated ambiguity but a required field was searched for and is certainly not shown, list it in observed.json `absent` as {"id": concrete ID, "evidence": what was searched}. It is then scored as missing instead of unknown. Never list a field that is merely unreadable or ambiguous.
- complete=false if candidate inventory or material field correspondence is unresolved. A complete inventory can include an explicit unreadable value. Do not erase ambiguity to get a score.
- observed.json relations: rule_id, canonical concrete field_id, actual target transformed from independently observed candidate role/owner, state=observed, page/bbox/evidence. Do not copy expected target. Unknown relationships use state=unreadable,target=null; no invented relation for an absent field.
- relations_complete=false when material relation inventory, record boundaries or owner correspondence is unresolved. Omission with a closed inventory means a confirmed missing relation.
- annotation.json: genuine training labels, or explicit HTML declarations with provenance html_declared, preserving original field meaning/value errors. Only record identity remapping supported by separate evidence is allowed. Do not canonicalize a mislabeled role into the correct role. Without usable labels/bindings omit this input.
- Raw multi-span values cannot be silently presented as a verified single spatial box. Preserve all locations in alignment. For value-only scoring use an evidence-backed enclosing box on one page with the limitation recorded; when that is not possible mark the fact unreadable/incomplete and report adapter limitation. Spatial tasks require the proper independent crop evidence and cannot claim verification from enclosing boxes.
- A source blank slot proves field presence; blank-state accuracy is not automatically requested. Keep this distinction in contract/derivation and output.
- preparation.json is partial for unresolved material source/candidate semantics or adapter limitations. A subset calculator pass never overrides this.
