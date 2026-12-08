import json
S="/tmp/claude-0/-home-user-eval-docgen/a922f423-701d-5471-a62a-f7db2ee851e1/scratchpad/ws/r_e51796/"
def tbl(g,cols): return [{"id":f"{g}.{c}","label":c,"group":g} for c in cols]
src=[{"id":"s.docid","label":"문서확인번호","group":"meta"},{"id":"s.page","label":"쪽 표시(3쪽 중 제1쪽)","group":"meta"},{"id":"s.jangno","label":"장번호","group":"meta"}]
for l in ["고유번호","명칭","호명칭","대지위치","지번","도로명주소"]: src.append({"id":"s.b."+l,"label":l,"group":"building"})
shared=["구분","층별","구조","용도","면적"]
src+=tbl("s.exclusive",shared)+tbl("s.common",shared)+tbl("s.owner",["성명","주민등록번호","주소","소유권지분","변동일","변동원인"])+tbl("s.price",["기준일","공동주택가격"])
for l in ["발급일","발급기관","담당자","전화"]: src.append({"id":"s.i."+l,"label":l,"group":"meta"})
cand=[]
for l in ["고유번호","명칭","호명칭","대지위치","지번","도로명주소"]: cand.append({"id":"c.b."+l,"label":l,"group":"building"})
cand+=tbl("c.exclusive",shared)+tbl("c.common",shared)+tbl("c.owner",["성명","주민등록번호","주소","소유권지분","변동일","변동원인"])+tbl("c.price",["기준일","공동주택가격"])
for l in ["문서확인번호","발급일","발급기관","담당자","전화"]: cand.append({"id":"c.i."+l,"label":l,"group":"meta"})
common={"scope":"business fields incl. doc-level metadata (doc id, page no., 장번호, issuance info); excluded: regulation header line, certification prose, seal, paper-size note, 이하여백 notes, watermark-like footer '재배치 사본·합성 데이터'",
"pages_seen":1,"expected_pages_if_known":"source says 3쪽 중 제1쪽; only page 1 supplied; candidate single page","complete":True}
groups_s=[{"id":g,"repeatable":g in("exclusive","common","owner","price")} for g in["meta","building","exclusive","common","owner","price"]]
json.dump({**common,"document_id":"img_033eab38","fields":src,"groups":groups_s,
"records":[{"group":"exclusive","n":1},{"group":"common","n":3},{"group":"owner","n":1},{"group":"price","n":3}],
"instance_audit":[{"record":"all 8 records","constraint":"row content class compatible with group header/axis","status":"valid"}],
"unknown":["pages 2-3 not supplied"]},open(S+"out/source_observation.json","w"),ensure_ascii=False,indent=1)
json.dump({**common,"document_id":"img_4536ebd7","fields":cand,"groups":groups_s,
"records":[{"group":"exclusive","n":1},{"group":"common","n":4,"note":"includes 부/1층/관리사무소 row"},{"group":"owner","n":1},{"group":"price","n":4}],
"instance_audit":[{"record":"all 10 records","constraint":"row content class compatible with group header/axis","status":"valid"}],
"unknown":[]},open(S+"out/candidate_observation.json","w"),ensure_ascii=False,indent=1)
miss=["s.page","s.jangno"]
align={"method":"manual enumeration; type/role equivalence by label+group (no optimizer); 1:1 by (group,label)","mapping":{s["id"]:s["id"].replace("s.","c.",1) for s in src if s["id"] not in miss},
"meta_group_note":"source 문서확인번호 sits in top header, candidate in 발급 block; treated as one document-level metadata group (placement difference only). Alternative treatment would add 1 FN+1 FP edge (B_schema 0.9444, still capped by edit_ops 4 -> 0.8145). Disclosed ambiguity.",
"unmatched_source":miss,"unmatched_candidate":[]}
json.dump(align,open(S+"out/alignment.json","w"),ensure_ascii=False,indent=1)
def f1(tp,fp,fn): return round(2*tp/(2*tp+fp+fn),4)
a_raw=f1(29,0,2); a_s=round(min(a_raw,.95**2),4)
b_raw=f1(34,0,2); b_s=round(min(b_raw,.95**2),4)
ctl=lambda i,t,k,p,e,a,ev,st:{"question_id":i,"semantic_target":t,"kind":k,"prerequisite_ids":p,"expected":e,"candidate_answer":a,"evidence":ev,"independence":"paired","final_status":st}
out={"metric_id":"M1_semantic_v4_1","scoring_policy":"edit_cap_p05_v1","penalty_base":0.95,
"source_id":"img_033eab38","candidate_id":"img_4536ebd7","pages":{"source_supplied":1,"source_expected":3,"candidate_supplied":1,"note":"source is page 1 of 3; scored on supplied page"},
"scope":common["scope"],"reader_model":"claude-sonnet-5-5","context_independence":"paired","prompt_version":"v4_reader.md/v4.1",
"raw_observation_paths":[S+"out/source_observation.json",S+"out/candidate_observation.json"],"alignment_path":S+"out/alignment.json",
"alignment_method":"manual enumeration, one-to-one by (group,label); no optimizer run","B_node_mapping":"identity over 6 groups and 29 matched fields (see alignment.json); source page/장번호 unmatched",
"ambiguity_checks":["no equivalent duplicate nodes besides 구분/층별/구조/용도/면적 duplicated across 전유/공용 groups, disambiguated by group; meta group merge ambiguity disclosed in alignment.json"],
"small_defect_verification":{"initial_findings":["FN: page indicator '3쪽 중 제1쪽'","FN: 장번호 '1-1'"],
"reread_method":"re-inspected candidate full page (header, all 6 cards, footer) for synonyms/relocation; none found","context_independence":"paired (not independent)",
"final_status":"confirmed missing x2","matched_sample":["고유번호","면적 columns","기준일/가격","발급기관","소유권지분"],
"atomic_log":[ctl("q1","page indicator present","field",[],True,False,"src p1 top-right; cand none","mismatch"),
ctl("q2","장번호 present","field",[],True,False,"src p1 top-right box; cand none","mismatch"),
ctl("q3","공용 구분/층별/구조/용도/면적 columns","control",[],True,True,"cand 공용부분 table","match"),
ctl("q4","owner 6 fields under 소유자현황","control",[],True,True,"cand 소유자현황 table","match"),
ctl("q5","extra business field in candidate","field",[],False,False,"only non-business footer note '재배치 사본·합성 데이터' excluded","match")]},
"M1_A":{"score":a_s,"raw_score":a_raw,"edit_ops":2,"status":"fail","tp":29,"fp":0,"fn":2,"precision":1.0,"recall":round(29/31,4),
"matched":"29 fields (see alignment.json)","missing":["page indicator","장번호"],"extra":[],"unknown":[]},
"M1_B":{"score":min(b_s,1.0),"raw_score":min(b_raw,1.0),"status":"fail",
"schema":{"score":b_s,"raw_score":b_raw,"edit_ops":2,"tp":34,"fp":0,"fn":2,"matched":"29 belongs_to + 1 paired_with(기준일-가격) + 4 record_schema","missing":["belongs_to(page indicator->meta)","belongs_to(장번호->meta)"],"extra":[],"unknown":[]},
"instance":{"score":1.0,"raw_score":1.0,"edit_ops":0,"status":"pass","valid":10,"invalid":0,"unknown":0,
"source_audit":"8 records valid","candidate_audit":"10 records valid (전유 1, 공용 4 incl. 부 row, 소유자 1, 가격 4); roles match headers; no exclusive/common conflict"}},
"status":"fail","score":None,"validated":False,"automatic_approval":False,
"notes":"Counts of A and B_schema findings overlap (same two missing fields); not two unique business defects."}
json.dump(out,open(S+"out/m1.json","w"),ensure_ascii=False,indent=1)
print(a_raw,a_s,b_raw,b_s)
