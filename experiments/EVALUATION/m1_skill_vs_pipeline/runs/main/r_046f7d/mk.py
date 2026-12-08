import json
src_fields=["creditor_bank(addressee)","branch","mortgagor_name","mortgagor_rrn","mortgagor_address","debtor_name","debtor_address","rank","max_claim_hangul","max_claim_numeric","secured_debt_scope_selection","secured_debt_description","settlement_type_selection","settlement_date","location","road_address","structure","floors","building_number","unit_type","exclusive_area","land_right","property_unique_no","handwritten_scope","handwritten_confirm","contract_date","signer_debtor","signer_mortgagor","seal_debtor","seal_mortgagor"]
cand_fields=["bank_name","creditor_mortgagee","branch","mortgagor_name","mortgagor_rrn","mortgagor_address","debtor_name","debtor_address","rank","max_claim_hangul","max_claim_numeric","scope","secured_debt_description","settlement_type","settlement_date","location","road_address","structure","floors","building_number","unit_type","exclusive_area","land_right","property_unique_no","handwritten_scope","handwritten_confirm","contract_date","signer_debtor","signer_mortgagor"]
src_obs={"document_id":"img_bf5e7063","pages_seen":1,"expected_pages_if_known":None,"complete":True,
"scope":"all business input/output fields incl. selection groups, signature/seal slots","exclusions":["static prose/notices","bank-internal-use block (실명확인/인감대조/등기접수/담당자/책임자)","top-right 담당/책임자 approval box","form number header"],
"fields":[{"id":f"S{i+1}","type":f,"state":"visible"} for i,f in enumerate(src_fields)],
"groups":["mortgagor","debtor","1동 building","unit(전유부분)","land right","terms(제1조/제2조)","handwritten confirmation","signature block","addressee"],
"schema_edges":"belongs_to per field to group (30) + paired_with: hangul<->numeric amount, scope<->description, settlement type<->date, signer<->seal x2",
"records":[],"instance_audit":[{"id":"SI1","constraint":"hangul amount == numeric amount","status":"valid"},{"id":"SI2","constraint":"signature-block names match debtor/mortgagor","status":"valid"},{"id":"SI3","constraint":"selected scope == handwritten scope","status":"valid"},{"id":"SI4","constraint":"settlement type 지정형 has date","status":"valid"},{"id":"SI5","constraint":"settlement date after contract date","status":"valid"}],
"unknown":[]}
cand_obs={"document_id":"img_66298f06","pages_seen":1,"expected_pages_if_known":None,"complete":True,
"scope":src_obs["scope"],"exclusions":["footer '재배치 사본 · 합성 데이터' (decoration)"],
"fields":[{"id":f"C{i+1}","type":f,"state":"visible"} for i,f in enumerate(cand_fields)],
"groups":["creditor card","mortgagor card","debtor card","채권 내용 card","1동 building card","unit card","대지권 card (incl. unique no)","handwritten/signature card"],
"schema_edges":"belongs_to per field to card (29) + paired_with adjacent key-value pairs for amount, scope/description, settlement type/date",
"records":[],"instance_audit":[{"id":"CI1","constraint":"hangul amount (이억구천사백만) == 294,000,000","status":"valid"},{"id":"CI2","constraint":"signature-block names match debtor/mortgagor","status":"valid"},{"id":"CI3","constraint":"scope == handwritten scope (특정근담보)","status":"valid"},{"id":"CI4","constraint":"지정형 has settlement date","status":"valid"},{"id":"CI5","constraint":"settlement date 2060 after contract date 2025","status":"valid"}],
"unknown":["no seal/인 slots visible anywhere on candidate page"]}
json.dump(src_obs,open("source_observation.json","w"),ensure_ascii=False,indent=1)
json.dump(cand_obs,open("candidate_observation.json","w"),ensure_ascii=False,indent=1)
mapping={f"S{i+1}":f"C{i+2}" for i in range(0,28)}
mapping["S1"]="C2";mapping["S2"]="C3"
for i in range(2,28): mapping[f"S{i+1}"]=f"C{i+2}"
mapping["S29"]=None;mapping["S30"]=None
mapping={k:v for k,v in mapping.items() if v}
align={"method":"manual VLM enumeration, one-to-one; no optimizer run","A_node_map":mapping,"unmatched_source":["S29 seal_debtor","S30 seal_mortgagor"],"unmatched_candidate":["C1 bank_name (duplicate creditor slot in single-valued role)"],
"ambiguity":"S1<->C2 vs C1 interchangeable duplicates; both choices give identical TP/FP/FN. Source unique-number row is top-level in 제3조 table but candidate places it in 대지권 card: counted as one belongs_to mismatch (disclosed judgment call).",
"B_node_mapping":"same as A map plus group map (mortgagor->mortgagor card, debtor->debtor card, terms->채권 내용 card, building/unit/land->corresponding cards, signature+handwritten->자필기재 및 서명 card, addressee->creditor card)"}
json.dump(align,open("alignment.json","w"),ensure_ascii=False,indent=1)
a_raw=56/59
b_raw=60/67
m={"metric_id":"M1_semantic_v4_1","scoring_policy":"edit_cap_p05_v1","penalty_base":0.95,
"source_id":"img_bf5e7063","candidate_id":"img_66298f06","pages":{"supplied":{"source":1,"candidate":1},"expected":None},
"scope":src_obs["scope"],"exclusions":src_obs["exclusions"],"reader_model":"claude-sonnet-5-5","context_independence":"paired","prompt_version":"v4_reader.md","raw_observation_paths":["out/source_observation.json","out/candidate_observation.json"],"alignment_path":"out/alignment.json",
"alignment_method":align["method"],"B_node_mapping":align["B_node_mapping"],"ambiguity_checks":align["ambiguity"],
"small_defect_verification":{"initial_findings":["missing seals x2","extra bank_name","unique-number grouping difference"],"reread_method":"targeted reinspection of full candidate page and source bottom-right, same context (not independent)","evidence":"source red stamps over (인) next to 채무자 and 근저당권설정자 at bottom right; candidate has no stamp/인 anywhere; candidate 은행명 and 채권자 겸 근저당권자 are two slots for one source addressee bank","final_status":"confirmed defects","matched_sample":["mortgagor name/RRN/address","amount hangul/numeric","building fields","handwritten fields"],
"atomic_log":[
{"question_id":"Q1","kind":"field","semantic_target":"debtor seal","prerequisites":[],"expected":True,"candidate":False,"status":"mismatch"},
{"question_id":"Q2","kind":"field","semantic_target":"mortgagor seal","prerequisites":[],"expected":True,"candidate":False,"status":"mismatch"},
{"question_id":"Q3","kind":"relation","semantic_target":"seal paired_with signer","prerequisites":["Q1","Q2"],"expected":True,"candidate":False,"status":"blocked (counted as FN end-to-end)"},
{"question_id":"Q4","kind":"field","semantic_target":"second creditor-bank slot","prerequisites":[],"expected":False,"candidate":True,"status":"mismatch"},
{"question_id":"Q5","kind":"relation","semantic_target":"unique number grouped with land right","expected":False,"candidate":True,"status":"mismatch (judgment call)"},
{"question_id":"Q6","kind":"control","semantic_target":"mortgagor name/RRN/address in mortgagor group","expected":True,"candidate":True,"status":"match"},
{"question_id":"Q7","kind":"control","semantic_target":"debtor vs mortgagor kept distinct","expected":True,"candidate":True,"status":"match"},
{"question_id":"Q8","kind":"control","semantic_target":"hangul/numeric amount paired","expected":True,"candidate":True,"status":"match"}]},
"M1_A":{"score":round(0.95**3 if 0.95**3<a_raw else a_raw,4),"raw_score":round(a_raw,4),"edit_ops":3,"status":"fail","tp":28,"fp":1,"fn":2,"precision":round(28/29,4),"recall":round(28/30,4),
"matched":"28 (all except below)","missing":["seal_debtor","seal_mortgagor"],"extra":["bank_name duplicate"],"unknown":[]},
"M1_B":{"score":round(min(b_raw,0.95**7),4),"raw_score":round(b_raw,4),"status":"fail",
"schema":{"score":round(min(b_raw,0.95**7),4),"raw_score":round(b_raw,4),"edit_ops":7,"tp":30,"fp":2,"fn":5,
"matched":"27 belongs_to + 3 paired_with","missing":["seal_debtor belongs_to signature","seal_mortgagor belongs_to signature","seal<->signer debtor","seal<->signer mortgagor","unique_no belongs_to 제3조 level (source)"],"extra":["bank_name belongs_to creditor group","unique_no belongs_to 대지권 group"],"unknown":[]},
"instance":{"score":1.0,"raw_score":1.0,"edit_ops":0,"status":"pass","valid":5,"invalid":0,"unknown":0,"source_audit":{"valid":5,"invalid":0,"unknown":0},"candidate_audit":{"valid":5,"invalid":0,"unknown":0}}},
"status":"fail","score":None,"validated":False,"automatic_approval":False}
json.dump(m,open("m1.json","w"),ensure_ascii=False,indent=1)
print(m["M1_A"]["score"],m["M1_B"]["score"])
