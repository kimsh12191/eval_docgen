# VLM 실험용 프롬프트 초안 (미실행, 독립 평가용)

실험 원칙: 실제 이미지가 모델 입력이다. 생성 HTML, 라벨, 변형 이름, 원천 form fields.json, 기존 점수는 입력하지 않는다. 원본과 후보는 익명 ID로 서로 독립적으로 판독한다. 동의어 매칭 단계에서는 두 결과를 제공할 수 있다. 출력 원문/모델/해상도/반복/프롬프트 해시를 저장한다.

## Common extraction instructions (English)
You are analyzing one document image. Describe the extractable information schema actually visible on the supplied page(s), not a generic schema of this document type. Values may be changed freely in other instances; do not use them as persistent identifiers across documents. Do not transcribe private values. Identify explicitly visible blank input fields, selection groups, nested groups, row and column roles, and repeatable records. Distinguish field types from semantic roles. Preserve repeated semantic field types when they belong to distinct roles. Collapse repetitions of the same record schema but preserve evidence of within-document record membership and header semantics. Do not infer missing fields from prior knowledge. Ignore decoration, typography, absolute geometry and non-informational boilerplate. Mark illegible or ambiguous items as unknown, and distinguish observed from inferred. Do not silently merge fields with different roles.

E1: Return JSON {"fields":[{"type":"...","observed_label":"..."}],"unknown":[]}. No role paths. 
E2: Return JSON {"groups":[{"id":"...","role":"...","repeatable":true,"fields":[{"type":"...","observed_label":"..."}],"groups":[]}],"unknown":[]}. Preserve hierarchy.
E3: Return JSON {"nodes":[{"id":"...","kind":"field|group|record|axis","type":"...","observed_label":"..."}],"edges":[{"source":"...","type":"belongs_to|record_member|qualified_by","target":"..."}],"unknown":[]}. Use local record IDs; do not match row indexes across images. Only express relationships supported by image evidence.
E4: Same as E3, and for each node/edge include evidence {"page":1,"region_description":"...","visible_label":"...","certainty":"observed|inferred|unknown"}. Region is evidence, not a score. Do not guess coordinates. Explicitly identify evidence conflicts within the image (e.g. role heading vs contents).

## Alignment prompt (English)
Compare two independently extracted information schemas. Establish one-to-one semantic field type matches with multiplicity, ignoring instance values and layout. Then separately compare role paths, typed relations, and within-document record/group membership. Different display labels may match only when they express the same role/type in context. Row count is not a defect by itself. Do not assume the same row ID or changed value across documents indicates a relation error. If a relation defect cannot be established from the visible evidence, return unknown. Provide matched, missing, extra, role_changed and unknown lists with evidence for each decision. Return counts and reasoned differences, not an arbitrary holistic rating. Flag the case where all schema edges match but a record-level mismatch is plausible. Report this separately; do not silently return a full pass.

## H3 and human review
Use identical visual bases and independently confirmed cumulative defects. Hide variant IDs. Keep both the score and the defect list. Human review sees the images and rubric but not scores before assessment. This is not an oracle-score track; independent review is an external validity check.
