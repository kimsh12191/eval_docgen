import json,re,sys
E="C:/Users/hanati/Desktop/김수현/개발/docgen_eval/html_docgen_eval/experiments/EVALUATION/m1_validation_20261203/"
W=E+"align/auto_transfer_application/"
FORM="auto_transfer_application"; SRC="DPGMBJ"
CANDS="D42L9V D94HFA DLXPVN DPELCJ DQ39JQ DU7CEB DVFWLU".split()
contract=json.load(open(W+"contract.json",encoding="utf-8"))
cids=[f["id"] for f in contract["fields"]]
rolefields={r["field"]:r["target"] for r in contract["relations"]}
def ns(s): return re.sub(r"\s+","",s or "")
def canon(f,blk):
    o=f["observation"]; l=ns(o["label"]); h=ns(blk.get("heading") if blk else "")
    if o["control"]!="text": return None
    if o["label"] is None or l=="(일자)": return "apply_date"
    if l=="취급점": return "branch"
    if l=="요금종류": return "biller.fee_type"
    if l=="대출상품명": return "loan_product"
    if l.startswith("납부자번호"): return "loan_account"
    if l=="신청인(납부자)": return "applicant.name"
    if l=="생년월일": return "applicant.birth"
    if l=="연락처": return "applicant.phone"
    if l=="주소": return "applicant.address"
    if l=="출금은행": return "debit.bank"
    if l=="출금계좌번호": return "debit.account"
    if l=="예금주생년월일": return "debit.holder_birth"
    if l=="예금주휴대전화": return "debit.holder_phone"
    if l=="출금일": return "transfer_day"
    if l=="이체개시": return "start_month"
    if l=="출금금액": return "amount"
    if l=="신청인": return "signature"
    if l=="예금주": return "debit.holder" if "출금이체" in h else "holder_signature"
    return "??"+l
def role_of(text):
    t=text or ""
    return "holder" if "예금주" in t else ("applicant" if "신청인" in t else None)
prep_c={}
for c in CANDS:
    d=json.load(open(E+"reads/"+c+".json",encoding="utf-8"))
    blocks={b["id"]:b for b in d["blocks"]}; ents={e["id"]:e for e in d["entities"]}
    mp={}; extras=[]
    for f in d["fields"]:
        k=canon(f,blocks.get(f["observation"]["block_id"]))
        if k is None:
            extras.append((f["id"],"non-text control excluded")); continue
        if k.startswith("??") or k in mp:
            extras.append((f["id"],"UNMAPPED/dup "+k)); continue
        mp[k]=f
    facts=[];rels=[];em=[];rm=[];unres=[]; relations_complete=True; complete=True
    for cid in cids:
        f=mp.get(cid)
        if f is None:
            st="missing"; basis="no corresponding labelled/positioned field in the candidate inventory (inventory_complete=true)"
            if c=="D42L9V" and cid=="branch":
                st="ambiguous"; complete=False
                basis="text '(취급점: 둔산지점)' appears only inside excluded header evidence V39 (logo/approval/수신처 blob); the reader did not extract it as a field, so the in-scope correspondence is unresolved"
                unres.append("branch: value visible only within excluded evidence V39; no field/bbox; complete=false")
            em.append({"canonical_id":cid,"source_field_ids":[],"candidate_field_ids":[],"status":st,"source_evidence_ids":[],"candidate_evidence_ids":[],"basis":basis,"alternatives":[]})
            continue
        o=f["observation"]; i=f["interpretation"]
        loc=o["value_locations"][0]; evids=o["label_evidence_ids"]+o["value_evidence_ids"]
        facts.append({"id":cid,"state":o["state"],"value":o["value"],"page":loc["page"],"bbox":loc["bbox"],
          "evidence":"%s field %s; label_ev %s; value_ev %s"%(c,f["id"],",".join(o["label_evidence_ids"]) or "-",",".join(o["value_evidence_ids"]))})
        if o["label"]:
            basis="label '%s' + block '%s'"%(o["label"],(blocks.get(o["block_id"]) or {}).get("heading"))
        else:
            basis="unlabeled date between application sentence and signature rows (semantic_name: %s)"%i["semantic_name"]
        em.append({"canonical_id":cid,"source_field_ids":[],"candidate_field_ids":[f["id"]],"status":"matched","source_evidence_ids":[],
          "candidate_evidence_ids":evids,"basis":basis,"alternatives":i["alternatives"]})
        if cid in rolefields:
            ent=ents.get(i["owner_id"]) if i["owner_id"] else None
            tgt=None
            if ent and ent["interpretation"]["status"]=="resolved":
                tgt=role_of(ent["interpretation"]["role"]); basis_ev=ent["interpretation"]["basis_evidence_ids"]+o["label_evidence_ids"]
                note="owner entity "+ent["id"]
            elif i["status"]=="resolved" and o["label"] in ("신청인","예금주"):
                tgt=role_of(o["label"]); basis_ev=i["basis_evidence_ids"]
                note="owner_id null in observation; role stated by resolved interpretation and literal label '%s'"%o["label"]
            if tgt is None:
                rels.append({"rule_id":cid+".role","field_id":cid,"state":"unreadable","target":None})
                rm.append({"rule_id":cid+".role","candidate_field_id":f["id"],"candidate_owner_id":None,"actual_role":None,"canonical_actual_target":None,"candidate_evidence_ids":i["basis_evidence_ids"],"status":"ambiguous","shared_evidence":True})
                relations_complete=False
            else:
                seen=[]
                for x in basis_ev+o["value_evidence_ids"]:
                    if x not in seen: seen.append(x)
                rels.append({"rule_id":cid+".role","field_id":cid,"state":"observed","target":tgt,"page":loc["page"],"bbox":loc["bbox"],
                  "evidence":"%s %s role from %s; evidence %s"%(c,f["id"],note,",".join(seen))})
                rm.append({"rule_id":cid+".role","candidate_field_id":f["id"],"candidate_owner_id":i["owner_id"],"actual_role":(ent["interpretation"]["role"] if ent else o["label"]),
                  "canonical_actual_target":tgt,"candidate_evidence_ids":seen,"status":"matched" if tgt==rolefields[cid] else "mismatch","shared_evidence":True})
    mapped_ids={m["candidate_field_ids"][0] for m in em if m["candidate_field_ids"]}
    for f in d["fields"]:
        if f["id"] not in mapped_ids and not any(x[0]==f["id"] for x in extras): extras.append((f["id"],"?"))
    obs={"schema_version":"docgen-semantic-v1","input_id":FORM,"document_id":c,"page_count":1,"complete":complete,"facts":facts,"relations_complete":relations_complete,"relations":rels}
    json.dump(obs,open(W+"observed_%s.json"%c,"w",encoding="utf-8"),ensure_ascii=False,indent=1)
    al={"schema_version":"docgen-semantic-alignment-v1","source_document_id":SRC,"candidate_document_id":c,"element_mappings":em,"relation_mappings":rm,
        "html_binding_mappings":[{"html_declared_key":cid,"declared_value":None,"code_refs":[{"file":"generated.html","selector":"[data-field='%s']"%cid}],
           "candidate_field_id":mp[cid]["id"],"actual_candidate_meaning":mp[cid]["interpretation"]["semantic_name"],"candidate_evidence_ids":mp[cid]["observation"]["label_evidence_ids"]+mp[cid]["observation"]["value_evidence_ids"],"conflict":False}
           for cid in cids if cid in mp],
        "unresolved":unres,"adapter_limitations":["relation and element reads share observation evidence (shared_evidence=true); not independent confirmations",
          "excluded checkbox/seal/bank-use/notice regions not mapped (task scope)"],"extras_or_excluded_fields":[{"field":a,"note":b} for a,b in extras]}
    json.dump(al,open(W+"alignment_%s.json"%c,"w",encoding="utf-8"),ensure_ascii=False,indent=1)
    miss=[m["canonical_id"] for m in em if m["status"]=="missing"]
    print(c,"complete=%s relations_complete=%s facts=%d rels=%d missing=%s extras=%s"%(str(complete).lower(),str(relations_complete).lower(),len(facts),len(rels),miss,extras))
    prep_c[c]={"complete":complete,"relations_complete":relations_complete,"facts":len(facts),"relations":len(rels),"missing":miss,"unresolved":unres}
json.dump(prep_c,open(W+"_tmp_at_prep.json","w",encoding="utf-8"),ensure_ascii=False)
