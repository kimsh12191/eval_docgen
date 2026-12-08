You are an independent checker. Image 1 is the source document, image 2 the
candidate. You have not seen any previous analysis or score. Decide each proposition from the
images only.

## 5. Small-defect verification
F1 measures proportion preserved, not a reliable binary distinction for isolated defects. List all proposed missing/extra/misrelated nodes/edges and invalid instance checks even when the score is near one. Reinspect their original and candidate image regions with surrounding headers/roles; search the complete candidate page set for a proposed missing field, including synonyms and changed placement; verify extra nodes against all source pages. Where possible use an independent fresh read that does not expose the proposed error or prior score; targeted reread in the same context is not independent. When one or two discrepancies drive the score, also verify the matching alternatives and sample matched nodes/relations for false positives. Apply the same audit to apparent perfect cases (duplicate/role consistency and a documented sample of matched items); a spot check is not proof of full independent coverage. Log first-pass finding, reread evidence, final decision, and context independence. Confirmed observable defect remains fail regardless of F1; material unresolved disagreement becomes unknown, with null applicable score and known findings retained. Do not average away confirmed defects or invent weights beyond the explicitly specified provisional v4.1 edit cap. No arbitrary noise tolerance or automatic acceptance at 0.99/0.98.

Propositions:
- A_FN:f02: The candidate (image 2) contains a field equivalent to source field "생년월일" (type date, role agent/birth_date, {'page': 1, 'region': 'section 1 table, row 1 right'}).
- A_FP:f10: The source (image 1) contains a field equivalent to candidate field "위임인 구분" (type choice_group, role principal/type_selection, {'page': 1, 'region': 'section 3 heading line'}).
- A_FP:f2: The source (image 1) contains a field equivalent to candidate field "(no label)" (type unlabeled_cell, role agent/row1 unlabeled label cell, {'page': 1, 'region': 'section 1 table, row 1, third cell'}).
- A_FP:f3: The source (image 1) contains a field equivalent to candidate field "(no label)" (type unlabeled_cell, role agent/row1 unlabeled value cell, {'page': 1, 'region': 'section 1 table, row 1, fourth cell'}).
- B_FN:e02: The candidate (image 2) shows the relation equivalent to source: field "생년월일" (type date, role agent/birth_date, {'page': 1, 'region': 'section 1 table, row 1 right'}) --belongs_to--> group "agent information block" (type -, role agent information block, section 1 table).
- B_FN:e20: The candidate (image 2) shows the relation equivalent to source: field "성명" (type text, role agent/name, {'page': 1, 'region': 'section 1 table, row 1 left'}) --paired_with--> field "생년월일" (type date, role agent/birth_date, {'page': 1, 'region': 'section 1 table, row 1 right'}).
- B_FN:e21: The candidate (image 2) shows the relation equivalent to source: field "본인과의 관계" (type text, role agent/relationship_to_principal, {'page': 1, 'region': 'section 1 table, row 2 left'}) --paired_with--> field "연락처" (type phone, role agent/contact, {'page': 1, 'region': 'section 1 table, row 2 right'}).
- B_FN:e22: The candidate (image 2) shows the relation equivalent to source: field "위임내용 (delegated matter)" (type text, role delegation/scope_of_authority, {'page': 1, 'region': 'section 2 box, first line'}) --paired_with--> field "위임기간" (type date_range, role delegation/period, {'page': 1, 'region': 'section 2 box, second line'}).
- B_FP:e5: The source (image 1) shows the relation equivalent to candidate: field "(no label)" (type unlabeled_cell, role agent/row1 unlabeled label cell, {'page': 1, 'region': 'section 1 table, row 1, third cell'}) --belongs_to--> group "agent information table" (type -, role agent information table, section 1 table).
- B_FP:e6: The source (image 1) shows the relation equivalent to candidate: field "(no label)" (type unlabeled_cell, role agent/row1 unlabeled value cell, {'page': 1, 'region': 'section 1 table, row 1, fourth cell'}) --paired_with--> field "(no label)" (type unlabeled_cell, role agent/row1 unlabeled label cell, {'page': 1, 'region': 'section 1 table, row 1, third cell'}).
- B_FP:e9: The source (image 1) shows the relation equivalent to candidate: group "numbered scope item list" (type -, role numbered scope item list, numbered item '1.' in section 2 box; only one item seen) --record_schema--> field "(numbered delegation scope text slot)" (type free_text, role delegation/scope_of_authority, {'page': 1, 'region': 'section 2 box, first line'}).
- B_FP:e22: The source (image 1) shows the relation equivalent to candidate: field "(execution date, year/month/day)" (type date, role execution_date, {'page': 1, 'region': 'centered line between section 2 and 3'}) --qualified_by--> group "delegation content box" (type -, role delegation content box, section 2 bordered box).
- CTRL:f14|f16: Source field "법인등록번호" (type id_number, role principal/corporate_registration_no, {'page': 1, 'region': 'section 3 table, row 2 right'}) and candidate field "법인등록번호" (type id_number, role principal/corporate_registration_number, {'page': 1, 'region': 'section 3 table row 2 right'}) are the same business field.
- CTRL:f08|f9: Source field "작성일 (date line)" (type date, role document/execution_date, {'page': 1, 'region': 'centered line below section 2'}) and candidate field "(execution date, year/month/day)" (type date, role execution_date, {'page': 1, 'region': 'centered line between section 2 and 3'}) are the same business field.
- CTRL:f05|f6: Source field "주소" (type address, role agent/address, {'page': 1, 'region': 'section 1 table, row 3'}) and candidate field "주 소" (type address, role agent/address, {'page': 1, 'region': 'section 1 table, row 3'}) are the same business field.

Answer "true", "false" or "unknown" for each. Return one JSON object:
{"answers": {"<qid>": {"answer": "true|false|unknown", "evidence": "page/region"}}}

## Images (open each with the Read tool)
- /tmp/claude-0/-home-user-eval-docgen/a922f423-701d-5471-a62a-f7db2ee851e1/scratchpad/smoke/r_smoke/img/img_a1.png
- /tmp/claude-0/-home-user-eval-docgen/a922f423-701d-5471-a62a-f7db2ee851e1/scratchpad/smoke/r_smoke/img/img_b2.png

## Output
Write ONLY your final answer (the JSON object, no prose, no code fence) to this file with the Write tool:
/tmp/claude-0/-home-user-eval-docgen/a922f423-701d-5471-a62a-f7db2ee851e1/scratchpad/smoke/r_smoke/V_verify/response.txt
