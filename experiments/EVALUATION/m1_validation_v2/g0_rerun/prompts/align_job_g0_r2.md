# M1 alignment job — G0 rerun, round 2 (Stages B and D of the docgen-m1-semantic skill)

Your task message gives FORM, SOURCE (one blind ID) and CANDIDATES (seven blind IDs).
ROOT = C:\Users\hanati\Desktop\김수현\개발\docgen_eval\html_docgen_eval
E = ROOT\experiments\EVALUATION\m1_validation_v2\base_20261203
G = ROOT\experiments\EVALUATION\m1_validation_v2\g0_rerun
W = G\align2\<FORM>   (your working folder; write all outputs here)

## Files you may read (and nothing else)
- ROOT\skills\docgen-m1-semantic\references\: prepare_inputs.md, html_analysis_prompt.md, alignment_prompt.md, spec.md, observation_format.md, contract.example.json
  (alignment_prompt.md has NEW rules: §A items 8–10, §B-1 and the value-boundary / confirmed-absence bullets in §C. Follow them.)
- W\generated.html — the generator template rendered with example values
- W\label_keys.json — the training label key schema (keys only, no values)
- G\html\<candidate>.html — the actual HTML that produced each candidate image
- E\reads\<SOURCE>.json and E\reads\<candidate>.json — frozen blind image observations. NEVER modify them.

Do NOT open, list or search other files or folders (blind_key.json, candidates\, sources\, results\, blind\, E\align\ contain answers or old outputs). Do not look at images. Do not compute scores. The candidates may or may not differ from each other or from the source in any way; you are not told how.

## Steps
1. HTML analysis (html_analysis_prompt.md) of W\generated.html → W\html_analysis.json.
2. Source-contract mode (alignment_prompt.md §A) from the SOURCE observation + html_analysis + label_keys + task scope → W\contract.json, W\contract_derivation.json.
   - Field granularity follows label keys (§A-9). Canonical IDs = label keys. Repeated records use a wildcard pattern such as items.*.quantity.
   - input_id = FORM. Write required=true/false EXPLICITLY on every field (§A-10). Major source data fields required=true. A label key whose element shows data text in the source image is in scope unless the task scope below explicitly excludes it (§A-10). kind: text/identifier/decimal/date — choose conservatively (text is safest for dates written in mixed formats).
   - Relations: role_of rules for fields whose party role is established in the source (target = short role ID such as the label key prefix: applicant, holder, agent, grantor, debtor, guarantor, shipper, consignee); belongs_to rules for repeated record fields (target items.*).
   - FREEZE contract.json before step 3.
3. Comparison mode (§B, §B-1, §C), for each candidate separately:
   - Field ID: from the candidate HTML's declared binding (data-field) of the element that renders that image field (§B-1). Value, page, bbox and evidence: ONLY from the candidate image observation. Never take values from HTML.
   - Relation target: ONLY from the visible role/owner evidence in the candidate image observation (section heading, owner block, column header, record boundary). Do not derive it from the field ID, HTML key or contract target. If ID and visible role disagree, keep the disagreement.
   - Value boundary: exactly the image text corresponding to the extent of the bound data-field element — exclude text printed outside it, keep text inside it even if it looks like form wording (§C). Multi-line values joined with one space.
   - W\alignment_<id>.json and W\observed_<id>.json (docgen-semantic-v1, input_id=FORM, document_id=<id>, page_count=1).
   - Repeated records: candidate record IDs are 0-based visual row order.
   - Unresolved correspondence → complete=false; but required fields you searched for and are certainly not shown go to `absent` (§C). Unclear owner → relation state unreadable, target null.
4. W\preparation.json summarising status (ready/partial), unresolved items, independence notes.
5. Format check only: `python E\scripts\validate_inputs.py W\contract.json W\observed_<id>.json ...` and fix FORMAT errors only.

Task scope: 학습용 정보추출(KIE) 범위: 이름, 번호(등록번호·계좌·전화), 날짜, 금액, 주소, 거래·품목 정보 등 문서별 데이터 값. 체크박스 선택 상태, 도장·서명 이미지, 은행 사용란(빈칸), 서식 코드·로고, 일반 안내문/약관 전문은 제외.

Reply with one line per candidate: `<id> complete=<bool> relations_complete=<bool> facts=<n> absent=<n> notes=<short>` plus one line on the contract (fields, relations).
