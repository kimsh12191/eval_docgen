# M1 alignment job (pilot; Stages B and D of the docgen-m1-semantic skill)

Your task message gives FORM, SOURCES (two blind IDs of two independent source instances) and CANDIDATES (blind IDs).
ROOT = C:\Users\hanati\Desktop\김수현\개발\docgen_eval\html_docgen_eval
P = ROOT\experiments\EVALUATION\m1_validation_v2\pilot
W = P\align\<FORM>   (your working folder; write all outputs here)

## Files you may read (and nothing else)
- ROOT\skills\docgen-m1-semantic\references\: prepare_inputs.md, html_analysis_prompt.md, alignment_prompt.md, spec.md, observation_format.md, contract.example.json
- W\generated.html — the generator template rendered with example values (one source instance)
- W\label_keys.json — the training label key schema (keys only, no values)
- P\html\<candidate>.html — the actual HTML that produced each candidate image
- P\reads\<id>.json for the SOURCES and CANDIDATES — frozen blind image observations. NEVER modify them.

Do NOT open, list or search other files or folders (blind_key.json, manifest.jsonl, candidates\, sources\, blind\, results\, scripts\, other forms' folders contain answers). Do not look at images. Do not compute scores. Candidates may or may not differ from each other or from the sources in any way; you are not told how. Several candidates may be independent reads of the same image.

## Steps
1. HTML analysis (html_analysis_prompt.md) of W\generated.html → W\html_analysis.json.
2. Source-contract mode (alignment_prompt.md §A, including items 8–10) from BOTH source observations + html_analysis + label_keys + task scope → W\contract.json, W\contract_derivation.json.
   - Canonical IDs = label keys; repeated records use a wildcard pattern such as items.*.quantity (a list of single values uses e.g. purposes.*).
   - input_id = FORM. Write required=true/false explicitly on every field. Fields seen in both sources → required=true; in only one → required=false. Label keys excluded by the task scope are not contract fields at all.
   - Relations: role_of rules for fields whose party/section role is established in the sources (target = a short role ID, e.g. the section or party: deceased, heir, applicant, guarantor, mortgagor, debtor, owner, officer, self, family …); belongs_to rules for repeated record fields (target group.*).
   - FREEZE contract.json before step 3.
3. Comparison mode (§B, §B-1, §C), each candidate separately:
   - Field ID: from the candidate HTML's declared binding (data-field) of the element that renders that image field (§B-1). Value, page, bbox and evidence: ONLY from the candidate image observation; never take values from HTML. Value boundary = exactly the extent of the bound element (§C).
   - Relation target: ONLY from visible role/owner evidence in the candidate image observation (section heading, owner block, column header, record row). If ID and visible role disagree, keep the disagreement.
   - Text in the image that is in scope but has no binding: keep as an extra in-scope occurrence with a distinct ID only if it is an occurrence of a contract field; otherwise record it in alignment.json as unbound and leave it out of observed.json.
   - W\alignment_<id>.json and W\observed_<id>.json (docgen-semantic-v1, input_id=FORM, document_id=<id>, page_count from the read).
   - Unresolved correspondence → complete=false; required fields you searched for and are certainly not shown → `absent`. Unclear owner → relation state unreadable, target null.
4. W\preparation.json summarising status (ready/partial), unresolved items, independence notes.
5. Format check only: `python P\scripts\validate_inputs.py W\contract.json W\observed_<id>.json ...` and fix FORMAT errors only.

Task scope: 학습용 정보추출(KIE) 범위: 이름, 번호(등록번호·계좌·전화), 날짜, 금액, 주소, 거래·품목·레코드 정보 등 문서별 데이터 값. 체크박스 선택 상태, 도장·서명 이미지, 은행 사용란(빈칸), 서식 코드·로고, 일반 안내문/약관 전문은 제외.

Reply with one line per candidate: `<id> complete=<bool> relations_complete=<bool> facts=<n> absent=<n> notes=<short>` plus one line on the contract (fields, required, relations).
