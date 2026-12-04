import json, os
W = os.path.dirname(os.path.abspath(__file__))
E = os.path.abspath(os.path.join(W, "..", ".."))
FORM = "guarantee_agreement"
contract = json.load(open(os.path.join(W, "contract.json"), encoding="utf8"))
CF = [f["id"] for f in contract["fields"]]
RULES = {r["field"]: r["id"] for r in contract["relations"]}

# candidate field ids per canonical id (mapped by label wording + section; see alignment basis)
MAP = {
 "D4EAEP": {"debtor.name":["F2"],"debtor.biz_no":["F3"],"debtor.ceo":["F4"],"debtor.address":["F5"],
   "guarantor.name":["F6"],"guarantor.rrn":["F7"],"guarantor.address":["F8"],"guarantor.phone":["F9"],"guarantor.relation":["F10"],
   "secured_debt":["F11"],"max_amount":["F12","F13"],"period":["F14"],"handwritten.method":["F15"],"handwritten.name":["F16"],
   "handwritten.max_amount":["F17"],"handwritten.confirm":["F18"],"contract_date":["F19"],"signature":["F20"]},
 "D5VEW9": {"debtor.name":["F2"],"debtor.ceo":["F3"],"debtor.address":["F4"],
   "guarantor.name":["F5"],"guarantor.rrn":["F6"],"guarantor.address":["F7"],
   "max_amount":["F8"],"handwritten.method":["F9"],"handwritten.name":["F10"],"handwritten.max_amount":["F11"],
   "contract_date":["F12"],"signature":["F13"]},
 "DAU8H9": {"debtor.name":["F1"],"debtor.biz_no":["F2"],"debtor.ceo":["F3"],"debtor.address":["F4"],
   "guarantor.name":["F5"],"guarantor.rrn":["F6"],"guarantor.address":["F7"],"guarantor.phone":["F8"],"guarantor.relation":["F9"],
   "secured_debt":["F10"],"max_amount":["F11"],"period":["F12"],"handwritten.method":["F13"],"handwritten.name":["F14"],
   "handwritten.max_amount":["F15"],"handwritten.confirm":["F16"],"contract_date":["F17"],"signature":["F18"]},
 "DGS7N8": {"debtor.name":["F1"],"debtor.biz_no":["F2"],"debtor.ceo":["F3"],"debtor.address":["F4"],
   "guarantor.name":["F5"],"guarantor.rrn":["F6"],"guarantor.address":["F7"],"guarantor.phone":["F8"],"guarantor.relation":["F9"],
   "secured_debt":["F10"],"max_amount":["F11","F12"],"period":["F13"],"handwritten.method":["F14"],"handwritten.name":["F15"],
   "handwritten.max_amount":["F16"],"handwritten.confirm":["F17"],"contract_date":["F18"],"signature":["F19"]},
 "DKCH93": {"debtor.name":["F2"],"debtor.biz_no":["F1"],"debtor.ceo":["F4"],"debtor.address":["F3"],
   "guarantor.name":["F5"],"guarantor.rrn":["F6"],"guarantor.address":["F7"],"guarantor.phone":["F8"],"guarantor.relation":["F9"],
   "secured_debt":["F10"],"max_amount":["F11","F12"],"period":["F13"],"handwritten.method":["F14"],"handwritten.name":["F15"],
   "handwritten.max_amount":["F16"],"handwritten.confirm":["F17"],"contract_date":["F18"],"signature":["F19"]},
 "DSGWZ9": {"debtor.name":["F2"],"debtor.biz_no":["F3"],"debtor.ceo":["F4"],"debtor.address":["F5"],
   "guarantor.name":["F6"],"guarantor.rrn":["F7"],"guarantor.address":["F8"],"guarantor.phone":["F9"],"guarantor.relation":["F10"],
   "secured_debt":["F12"],"max_amount":["F13","F14"],"period":["F15"],"handwritten.method":["F16"],"handwritten.name":["F17"],
   "handwritten.max_amount":["F18"],"handwritten.confirm":["F19"],"contract_date":["F21"],"signature":["F22"]},
 "DUEUMW": {"debtor.name":["F2"],"debtor.biz_no":["F3"],"debtor.ceo":["F4"],"debtor.address":["F5"],
   "guarantor.name":["F6"],"guarantor.rrn":["F7"],"guarantor.address":["F8"],"guarantor.phone":["F9"],"guarantor.relation":["F10"] if False else ["F9"],
   "secured_debt":["F10"],"max_amount":["F11"],"period":["F12"],"handwritten.method":["F13"],"handwritten.name":["F14"],
   "handwritten.max_amount":["F15"],"handwritten.confirm":["F16"],"contract_date":["F17"],"signature":["F18"]},
}
# DUEUMW has its own ordering (F9 = 채무자와의 관계, F6..F8 = 성명/실명번호/주소, no 연락처 field) -> override explicitly
MAP["DUEUMW"] = {"debtor.name":["F2"],"debtor.biz_no":["F3"],"debtor.ceo":["F4"],"debtor.address":["F5"],
   "guarantor.name":["F6"],"guarantor.rrn":["F7"],"guarantor.address":["F8"],"guarantor.relation":["F9"],
   "secured_debt":["F10"],"max_amount":["F11"],"period":["F12"],"handwritten.method":["F13"],"handwritten.name":["F14"],
   "handwritten.max_amount":["F15"],"handwritten.confirm":["F16"],"contract_date":["F17"],"signature":["F18"]}

# candidate fields deliberately outside the frozen contract (reason)
EXCL = {
 "D4EAEP":{"F1":"취급점 branch note: same item as source addressee/branch notice, not in frozen contract (X45 excluded)"},
 "D5VEW9":{"F1":"취급점 branch note: same as source X45, excluded"},
 "DAU8H9":{"F0":"취급점 branch note: same as source X45, excluded"},
 "DGS7N8":{},
 "DKCH93":{"F20":"취급점 branch note: same as source X45, excluded"},
 "DSGWZ9":{"F1":"취급점 branch note: same as source X45, excluded",
           "F11":"보증방법 option group (checkbox, empty value): selection state out of scope",
           "F20":"explanation-received checkbox pair: out of scope"},
 "DUEUMW":{"F1":"취급점 branch note: same as source X45, excluded"},
}

def union(bbs):
    return [round(min(b[0] for b in bbs),4),round(min(b[1] for b in bbs),4),round(max(b[2] for b in bbs),4),round(max(b[3] for b in bbs),4)]

def role_to_target(role):
    if role is None: return None
    if "보증인" in role: return "guarantor"
    if "채무자" in role: return "debtor"
    return None

summary = {}
for cid, mp in MAP.items():
    d = json.load(open(os.path.join(E, "reads", cid + ".json"), encoding="utf8"))
    flds = {f["id"]: f for f in d["fields"]}
    ents = {e["id"]: e for e in d["entities"]}
    evs = {e["id"]: e for e in d["evidence"]}
    facts, rels, elem_maps, rel_maps = [], [], [], []
    unresolved, limits = [], []
    rels_complete = True
    for canon in CF:
        ids = mp.get(canon)
        if not ids:
            elem_maps.append({"canonical_id":canon,"source_field_ids":[],"candidate_field_ids":[],"status":"missing",
              "source_evidence_ids":[],"candidate_evidence_ids":[],
              "basis":"no field with the corresponding wording/section in the candidate observation (inventory_complete=true)","alternatives":[]})
            continue
        obs = [flds[i]["observation"] for i in ids]
        vals = [o["value"] for o in obs]
        bbs = [loc["bbox"] for o in obs for loc in o["value_locations"]]
        assert all(o["state"] == "filled" for o in obs)
        value = " ".join(vals)
        bbox = union(bbs)
        ev = []
        for i,o in zip(ids,obs):
            ev.append(f"{i}: label {','.join(o['label_evidence_ids']) or 'none'} value {','.join(o['value_evidence_ids'])}")
        evstr = "; ".join(ev)
        if len(ids) > 1 or len(bbs) > 1:
            evstr += " | multi-span value joined in visual order with a space; bbox = enclosing box of all spans"
            limits.append(f"{canon}: multi-span value ({', '.join(ids)}) presented with an enclosing box; not a verified single spatial box")
        facts.append({"id":canon,"state":"filled","value":value,"page":1,"bbox":bbox,"evidence":evstr})
        elem_maps.append({"canonical_id":canon,"source_field_ids":SRC_IDS[canon] if False else [],"candidate_field_ids":ids,"status":"matched",
            "source_evidence_ids":[],"candidate_evidence_ids":sum([o["label_evidence_ids"]+o["value_evidence_ids"] for o in obs],[]),
            "basis":"; ".join(f"{i}: label '{flds[i]['observation']['label']}' / meaning '{flds[i]['interpretation']['semantic_name']}'" for i in ids),
            "alternatives":[]})
        # relation
        if canon in RULES:
            f0 = flds[ids[0]]; i0 = f0["interpretation"]; o0 = f0["observation"]
            owner = i0["owner_id"]; target = None; why = ""
            if i0["status"] == "unknown":
                state = "unreadable"; why = "reader marked owner unknown: " + i0["reason"]
                rels_complete = False
                unresolved.append(f"{canon}: owner unclear in candidate observation ({ids[0]})")
            elif owner:
                role = ents[owner]["interpretation"]["role"]
                target = role_to_target(role)
                state = "observed" if target else "unreadable"
                why = f"owner {owner} role '{role}' evidence {','.join(ents[owner]['evidence_ids'])}"
                if state == "unreadable": rels_complete = False
            else:
                lab = o0["label"]
                target = role_to_target(lab)
                state = "observed" if target else "unreadable"
                why = f"no owner entity; label '{lab}' (evidence {','.join(o0['label_evidence_ids'])}) names the party"
                if state == "unreadable": rels_complete = False
            rm = {"rule_id":RULES[canon],"candidate_field_id":ids[0],"candidate_owner_id":owner,
                  "actual_role":(ents[owner]["interpretation"]["role"] if owner else o0["label"]),
                  "canonical_actual_target":target,"candidate_evidence_ids":(ents[owner]["evidence_ids"] if owner else [])+o0["label_evidence_ids"]+o0["value_evidence_ids"],
                  "status":None,"shared_evidence":True,"basis":why}
            exp = next(r["target"] for r in contract["relations"] if r["id"]==RULES[canon])
            rm["status"] = "ambiguous" if state=="unreadable" else ("matched" if target==exp else "mismatch")
            rel_maps.append(rm)
            if state == "observed":
                rels.append({"rule_id":RULES[canon],"field_id":canon,"state":"observed","target":target,"page":1,"bbox":union([l["bbox"] for l in o0["value_locations"]]),
                             "evidence":f"candidate {ids[0]}: {why}; shares the field observation evidence"})
            else:
                rels.append({"rule_id":RULES[canon],"field_id":canon,"state":"unreadable","target":None})
    # fill source ids
    sd = json.load(open(os.path.join(W,"contract_derivation.json"),encoding="utf8"))
    sm = {f["canonical_id"]:f for f in sd["fields"]}
    for em in elem_maps:
        em["source_field_ids"] = sm[em["canonical_id"]]["source_field_ids"]
        em["source_evidence_ids"] = sm[em["canonical_id"]]["source_evidence_ids"][:2]
    # coverage check: every candidate field accounted for
    used = {i for ids in mp.values() for i in ids}
    excl = EXCL[cid]
    unaccounted = [i for i in flds if i not in used and i not in excl]
    assert not unaccounted, (cid, unaccounted)
    observed = {"schema_version":"docgen-semantic-v1","input_id":FORM,"document_id":cid,"page_count":1,
                "complete":True,"facts":facts,"relations_complete":rels_complete,"relations":rels}
    alignment = {"schema_version":"docgen-semantic-alignment-v1","source_document_id":"DUNT78","candidate_document_id":cid,
      "element_mappings":elem_maps,"relation_mappings":rel_maps,"html_binding_mappings":[],
      "excluded_candidate_fields":[{"candidate_field_id":k,"reason":v} for k,v in excl.items()],
      "unresolved":unresolved,
      "adapter_limitations":limits+["html_binding_mappings empty: generated.html is a template with example values; no per-candidate declared bindings or html_declared annotations are available",
        "Canonical field IDs follow the field wording; relation targets follow the observed section heading/owner, so a swapped heading appears as a relation mismatch rather than a renamed field"]}
    with open(os.path.join(W,f"observed_{cid}.json"),"w",encoding="utf8") as f: json.dump(observed,f,ensure_ascii=False,indent=1)
    with open(os.path.join(W,f"alignment_{cid}.json"),"w",encoding="utf8") as f: json.dump(alignment,f,ensure_ascii=False,indent=1)
    summary[cid] = dict(complete=True, relations_complete=rels_complete, facts=len(facts), rels=len(rels),
        missing=[c for c in CF if c not in mp], unresolved=unresolved, interp_complete=d["interpretation_complete"],
        mism=[(m["rule_id"],m["canonical_actual_target"]) for m in rel_maps if m["status"]=="mismatch"])
print(json.dumps(summary,ensure_ascii=False,indent=1))
json.dump(summary,open(os.path.join(W,"_tmp_ga_summary.json"),"w",encoding="utf8"),ensure_ascii=False)
