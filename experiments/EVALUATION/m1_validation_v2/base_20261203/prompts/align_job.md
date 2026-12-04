# M1 alignment job (Stages B and D of the docgen-m1-semantic skill)

Your task message gives FORM, SOURCE (one blind ID) and CANDIDATES (seven blind IDs).
ROOT = C:\Users\hanati\Desktop\김수현\개발\docgen_eval\html_docgen_eval
E = ROOT\experiments\EVALUATION\m1_validation_20261203
W = E\align\<FORM>   (your working folder; write all outputs here)

## Files you may read (and nothing else)
- ROOT\skills\docgen-m1-semantic\references\: prepare_inputs.md, html_analysis_prompt.md, alignment_prompt.md, spec.md, observation_format.md, contract.example.json
- W\generated.html — the generator's HTML template rendered with example values (the same template generates every candidate)
- E\reads\<SOURCE>.json and E\reads\<candidate>.json — frozen blind image observations. NEVER modify them.

Do NOT open, list or search other files or folders (blind_key.json, candidates\, sources\, results\, blind\ contain answers). Do not look at images. Do not compute scores. The candidates may or may not differ from each other or from the source in any way; you are not told how.

## Steps
1. HTML analysis (html_analysis_prompt.md) of W\generated.html → W\html_analysis.json.
2. Source-contract mode (alignment_prompt.md §A) from the SOURCE observation + html_analysis + task scope below → W\contract.json, W\contract_derivation.json.
   - Canonical field IDs: use the HTML data-field key when its binding corresponds to the source field's meaning (HTML informs aliases). Repeated records use a wildcard pattern such as items.*.quantity.
   - input_id = FORM. Fields are required=true when they are major source data fields. kind: text/identifier/decimal/date — choose conservatively (text is safest for dates written in mixed formats).
   - Relations: role_of rules for fields whose party role is established in the source (target = a short role ID, e.g. the HTML key prefix such as applicant, holder, agent, grantor, debtor, guarantor, shipper, consignee); belongs_to rules for repeated record fields (target items.*).
   - FREEZE contract.json before step 3. Do not change it afterwards.
3. Comparison mode (§B, §C), for each candidate separately, using only its observation, the frozen contract/derivation and html_analysis:
   - W\alignment_<id>.json and W\observed_<id>.json (docgen-semantic-v1, input_id=FORM, document_id=<id>, page_count=1, facts with page/bbox/evidence from the candidate observation, relations_complete + relations).
   - Map by the candidate's ACTUAL visible meaning (field wording + block/heading role + record boundaries), never by values, never by copying the contract target. Relation target = the role/owner observed in the candidate image, in the same role-ID vocabulary as the contract.
   - Repeated records: candidate record IDs are 0-based visual row order (items.0, items.1, ...), established from the candidate observation's records.
   - Unresolved inventory/correspondence → complete=false; unclear owner → relation state unreadable, target null. Keep extras as distinct in-scope IDs when they are in scope.
4. W\preparation.json summarising status (ready/partial), unresolved items, reader/aligner independence notes.
5. Format check only (no scoring): `python E\scripts\validate_inputs.py W\contract.json W\observed_<id>.json ...` and fix FORMAT errors only (never change mappings to influence outcomes).

Task scope: 학습용 정보추출(KIE) 범위: 이름, 번호(등록번호·계좌·전화), 날짜, 금액, 주소, 거래·품목 정보 등 문서별 데이터 값. 체크박스 선택 상태, 도장·서명 이미지, 은행 사용란(빈칸), 서식 코드·로고, 일반 안내문/약관 전문은 제외.

Reply with one line per candidate: `<id> complete=<bool> relations_complete=<bool> facts=<n> notes=<short>` plus one line on the contract (fields, relations).
