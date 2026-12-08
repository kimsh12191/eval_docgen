import json
O="/tmp/claude-0/-home-user-eval-docgen/a922f423-701d-5471-a62a-f7db2ee851e1/scratchpad/ws/r_52822f/out/"
S=[("s_creditor","creditor_name","creditor"),("s_branch","branch","creditor"),("s_mg_name","name","mortgagor"),("s_mg_addr","address","mortgagor"),("s_mg_rrn","id_number","mortgagor"),
("s_db_name","name","debtor"),("s_db_addr","address","debtor"),("s_rank","rank","claim"),("s_amt_ko","max_claim_amount_text","claim"),("s_amt_num","max_claim_amount_numeric","claim"),
("s_scope","secured_debt_scope_selection","claim"),("s_debt","secured_debt_description","claim"),("s_stl_type","settlement_type_selection","claim"),("s_stl_date","settlement_date","claim"),
("s_loc","location","building"),("s_road","road_address","building"),("s_struct","structure","building"),("s_floors","floors","building"),
("s_unitno","unit_number","unit"),("s_utype","unit_type","unit"),("s_area","exclusive_area","unit"),("s_land","land_right","land"),("s_uid","property_unique_number","collateral"),
("s_hw_scope","handwritten_scope","handwriting"),("s_hw_conf","handwritten_confirmation","handwriting"),("s_cdate","contract_date","signing"),("s_sig_db","signature_name","signing_debtor"),("s_sig_mg","signature_name","signing_mortgagor")]
C=[("c_bank","bank_name","creditor"),("c_creditor","creditor_name","creditor"),("c_branch","branch","creditor"),("c_db_name","name","debtor"),("c_db_rrn","id_number","debtor"),("c_db_addr","address","debtor"),
("c_mg_name","name","mortgagor"),("c_mg_addr","address","mortgagor"),("c_rank","rank","claim"),("c_amt_ko","max_claim_amount_text","claim"),("c_amt_num","max_claim_amount_numeric","claim"),
("c_scope","secured_debt_scope_selection","claim"),("c_debt","secured_debt_description","claim"),("c_stl_type","settlement_type_selection","claim"),("c_stl_date","settlement_date","claim"),
("c_loc","location","building"),("c_road","road_address","building"),("c_struct","structure","building"),("c_floors","floors","building"),
("c_unitno","unit_number","unit"),("c_utype","unit_type","unit"),("c_area","exclusive_area","unit"),("c_land","land_right","land"),("c_uid","property_unique_number","land"),
("c_hw_scope","handwritten_scope","handwriting"),("c_hw_conf","handwritten_confirmation","handwriting"),("c_cdate","contract_date","signing"),("c_sig_db","signature_name","signing_debtor"),("c_sig_mg","signature_name","signing_mortgagor")]
def obs(did,L,extra):
    f=[{"id":i,"type":t,"role_path":r,"state":"visible","evidence":{"page":1}} for i,t,r in L]
    e=[{"id":"e_"+i,"source":i,"predicate":"belongs_to","target":"grp_"+r} for i,t,r in L]
    e.append({"id":"e_pair","source":L[8][0],"predicate":"paired_with","target":L[9][0]})
    return {"document_id":did,"pages_seen":1,"complete":True,"scope":"all business fields; excludes decoration, static prose, bank-internal approval/use boxes, form header/footer, seals","exclusions":["bank-use box","approval boxes","footer note","seals"],"fields":f,"schema_edges":e,"records":[],"instance_audit":extra,"unknown":[]}
src_audit=[("a1","hangul vs numeric amount (삼억팔천만=380,000,000)","valid"),("a2","contract date equals debt agreement date","valid"),("a3","settlement type 지정형 has date","valid"),("a4","handwritten scope equals selected scope","valid"),("a5","signature names equal party names","valid"),("a6","location and road address same region","valid"),("a7","unit 2104호 vs 17 floors","unknown")]
cand_audit=[("a1","hangul vs numeric amount (이억구천사백만=294,000,000)","valid"),("a2","contract date equals debt agreement date","valid"),("a3","settlement type 지정형 has date","valid"),("a4","handwritten scope equals selected scope","valid"),("a5","signature names equal party names","valid"),("a6","location and road address same region","valid"),("a7","creditor name consistent with bank name","valid"),("a8","unit 2004호 vs 14 floors","unknown")]
def au(l): return [{"id":a,"constraint":c,"status":s,"reason":"domain assumption on floor vs unit number, not a trusted rule; same pattern in source" if s=="unknown" else "visible evidence consistent"} for a,c,s in l]
json.dump(obs("src",S,au(src_audit)),open(O+"source_observation.json","w"),ensure_ascii=False,indent=1)
json.dump(obs("cand",C,au(cand_audit)),open(O+"candidate_observation.json","w"),ensure_ascii=False,indent=1)
m={ "s_creditor":"c_creditor","s_branch":"c_branch","s_mg_name":"c_mg_name","s_mg_addr":"c_mg_addr","s_mg_rrn":"c_db_rrn","s_db_name":"c_db_name","s_db_addr":"c_db_addr"}
for s,_,_ in S[7:]:
    m[s]="c_"+s[2:]
fix={"s_loc":"c_loc"}
m=dict(m)
alignment={"method":"manual one-to-one enumeration (no optimizer run)","A_map":m,"A_unmatched_candidate":["c_bank"],
"A_notes":"A removes owner qualifiers: only RRN occurrence on each side matches. c_bank (bank_name) duplicates creditor in a single-valued slot -> FP; source creditor 중소기업은행 matched to c_creditor (c_bank alternative gives identical score).",
"B_node_mapping":{**m,"s_mg_rrn":"c_db_rrn (role mismatch, group edge differs)"},
"B_edge_defects":[{"edge":"RRN belongs_to mortgagor (source)","status":"FN"},{"edge":"RRN belongs_to debtor (candidate)","status":"FP"},{"edge":"property_unique_number belongs_to collateral (source, separate full-width row)","status":"FN"},{"edge":"property_unique_number belongs_to land (candidate, inside 대지권 card)","status":"FP"},{"edge":"bank_name belongs_to creditor","status":"FP"}],
"ambiguity_checks":"creditor/bank name alternative assignment gives same counts; names across roles disambiguated by group; sig names by signing role."}
json.dump(alignment,open(O+"alignment.json","w"),ensure_ascii=False,indent=1)
tp=28;fp=1;fn=0
Araw=2*tp/(2*tp+fp+fn)
E=29;stp=27;sfp=3;sfn=2
Sraw=2*stp/(2*stp+sfp+sfn)
res={"metric_id":"M1_semantic_v4_1","scoring_policy":"edit_cap_p05_v1","penalty_base":0.95,
"source_id":"img_14f9a63b","candidate_id":"img_d74f40bf","pages":{"source_supplied":1,"candidate_supplied":1,"expected":1},
"scope":"all business input/output fields incl. selection groups","exclusions":["bank-use box","approval boxes","footer","seals","static prose"],
"reader_model":"claude-sonnet-5-5","context_independence":"paired (single context, source read before candidate)","prompt_version":"v4_reader.md",
"raw_observation_paths":[O+"source_observation.json",O+"candidate_observation.json"],"alignment_path":O+"alignment.json",
"alignment_method":alignment["method"],"B_node_mapping":alignment["B_node_mapping"],"ambiguity_checks":alignment["ambiguity_checks"],
"small_defect_verification":{"initial_findings":["extra bank_name field","RRN attached to debtor instead of mortgagor","property_unique_number grouped under land-right card instead of collateral-level row"],"reread_method":"targeted reinspection of both images in same context","independent":False,
"evidence":"source: RRN only in mortgagor row, debtor row has name/address only; source 부동산 고유번호 is its own full-width row outside 대지권 row; candidate has 은행명 and 채권자 겸 근저당권자 as separate rows and RRN in 채무자 card only","final_status":"confirmed defects",
"matched_sample":["names","amounts","scope","settlement","building fields","signatures"],"atomic_propositions":[
{"question_id":"q1","target":"mortgagor has id_number","kind":"field","candidate_answer":False,"status":"mismatch"},
{"question_id":"q2","target":"debtor has no id_number","kind":"relation","candidate_answer":False,"status":"mismatch"},
{"question_id":"q3","target":"unique number at collateral level","kind":"relation","candidate_answer":False,"status":"mismatch"},
{"question_id":"q4","target":"single creditor/bank name slot","kind":"field","candidate_answer":False,"status":"mismatch"},
{"question_id":"q5","target":"amount text/numeric pair","kind":"control","candidate_answer":True,"status":"match"},
{"question_id":"q6","target":"scope selection and handwritten scope","kind":"control","candidate_answer":True,"status":"match"}]},
"M1_A":{"score":round(min(Araw,0.95**1),6),"raw_score":round(Araw,6),"edit_ops":1,"status":"fail","tp":tp,"fp":fp,"fn":fn,"precision":round(28/29,6),"recall":1.0,"matched":m,"missing":[],"extra":["c_bank (bank_name)"],"unknown":[]},
"M1_B":{"score":None,"raw_score":None,"status":"fail",
"schema":{"score":round(min(Sraw,0.95**5),6),"raw_score":round(Sraw,6),"edit_ops":5,"tp":stp,"fp":sfp,"fn":sfn,"matched":"27 belongs_to/paired_with edges","missing":["RRN->mortgagor","unique_number->collateral"],"extra":["RRN->debtor","unique_number->land","bank_name->creditor"],"unknown":[]},
"instance":{"score":None,"raw_score":None,"edit_ops":0,"status":"unknown","valid":7,"invalid":0,"unknown":1,
"source_audit":au(src_audit),"candidate_audit":au(cand_audit)},
"note":"instance null due to unresolved floor-vs-unit-number check (domain assumption, same pattern in source); B null per component-min rule; fail from confirmed schema defects"},
"status":"fail","score":None,"validated":False,"automatic_approval":False}
json.dump(res,open(O+"m1.json","w"),ensure_ascii=False,indent=1)
print(Araw,Sraw)
