import json, os
W = os.path.dirname(os.path.abspath(__file__))
E = os.path.dirname(os.path.dirname(W))
FORM, SOURCE = "power_of_attorney", "DJCMVT"


def dump(name, obj):
    with open(os.path.join(W, name), "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)


# ---------------- HTML analysis ----------------
def hf(i, region, label, ctx, key, snippet, extra=None, **kw):
    d = {"id": i, "region_id": region, "display_label": label, "display_context": ctx, "header_path": [],
         "repeat_path": kw.get("repeat_path"), "declared_key": key, "declared_value": None,
         "binding_status": "explicit" if key else "absent",
         "code_refs": [{"file": "generated.html", "selector": "[data-field='%s']" % key, "snippet": snippet}],
         "conflicts": [], "visibility_status": "requires_render"}
    if extra:
        d["notes"] = extra
    return d


A1, A2, A3 = ["1. 대리인(수임인) 정보"], ["2. 위임내용"], ["3. 위임인(본인)"]
html = {"schema_version": "docgen-html-analysis-v1", "document_id": FORM + "_template", "complete": True,
 "regions": [
  {"id": "H0", "parent_id": None, "display_heading": "위 임 장", "code_refs": [{"file": "generated.html", "selector": "h1.title", "snippet": "<h1 class=\"title\">위 임 장</h1>"}]},
  {"id": "H1", "parent_id": None, "display_heading": "1. 대리인(수임인) 정보", "code_refs": [{"file": "generated.html", "selector": "div.sec + table.po", "snippet": "<div class=\"sec\">1. 대리인(수임인) 정보</div>"}]},
  {"id": "H2", "parent_id": None, "display_heading": "2. 위임내용", "code_refs": [{"file": "generated.html", "selector": "div.tasks", "snippet": "<div class=\"sec\">2. 위임내용</div> ... <div class=\"tasks\">"}]},
  {"id": "H3", "parent_id": None, "display_heading": "3. 위임인(본인)", "code_refs": [{"file": "generated.html", "selector": ".grantor-wrap table.po", "snippet": "<div class=\"sec\">3. 위임인(본인) ..."}]},
  {"id": "H4", "parent_id": None, "display_heading": None, "code_refs": [{"file": "generated.html", "selector": "div.to", "snippet": "<div class=\"to\">...귀중</div>"}]}],
 "fields": [
  hf("HF1", "H1", "성　　명", A1, "agent.name", "data-field=agent.name"),
  hf("HF2", "H1", "생년월일", A1, "agent.birth", "data-field=agent.birth"),
  hf("HF3", "H1", "본인과의 관계", A1, "agent.relation", "data-field=agent.relation"),
  hf("HF4", "H1", "연 락 처", A1, "agent.phone", "data-field=agent.phone"),
  hf("HF5", "H1", "주　　소", A1, "agent.address", "data-field=agent.address"),
  hf("HF6", "H2", None, A2, "tasks.0", "data-field=tasks.0", extra="list item inside .tasks box; numbering '1.' is part of the bound text; no own label", repeat_path="tasks.*"),
  hf("HF7", "H2", None, A2, "tasks.1", "data-field=tasks.1", extra="second list item; same repeated container", repeat_path="tasks.*"),
  hf("HF8", "H2", "위임기간 :", A2, "period", "data-field=period"),
  hf("HF9", "H2", None, A2, "grant_date", "data-field=grant_date", extra="standalone centred date line (div.dt) after the tasks box and before heading 3; no label; wrapped in span.corr (correction markup; no corr-old present)"),
  hf("HF10", "H3", "위임인 구분 : ■ 법인 □ 개인", A3, "grantor.type", "data-field=grantor.type; data-opt=grantor.type#0/#1; data-box", extra="checkbox/option group; selection state is out of task scope"),
  hf("HF11", "H3", "상　　호", A3, "grantor.name", "data-field=grantor.name"),
  hf("HF12", "H3", "대 표 자", A3, "grantor.ceo", "data-field=grantor.ceo", extra="static text '대표이사 ' precedes the bound span in the same cell; bound value excludes the title prefix"),
  hf("HF13", "H3", "사업자등록번호", A3, "grantor.biz_no", "data-field=grantor.biz_no"),
  hf("HF14", "H3", "법인등록번호", A3, "grantor.corp_reg_no", "data-field=grantor.corp_reg_no"),
  hf("HF15", "H3", "본점소재지", A3, "grantor.address", "data-field=grantor.address"),
  hf("HF16", "H3", "연 락 처", A3, "grantor.phone", "data-field=grantor.phone"),
  hf("HF17", None, "※ 첨부 :", [], "attachment", "data-field=attachment", extra="inside footnote line (div.att); general attachment note"),
  hf("HF18", "H4", None, [], "recipient", "data-field=recipient", extra="addressee line ending in 귀중"),
 ],
 "unresolved": [
  {"item": "seal.corp svg (data-mark)", "reason": "corporate seal image; contains text 주식회사 유니온무역 in textPath but no data-field binding; out of task scope"},
  {"item": "all bound values", "reason": "template is rendered with example values only; real injected data and render visibility are not available (requires_render)"}]}
dump("html_analysis.json", html)

# ---------------- Contract ----------------
F = [  # id, meaning, kind, owner role, source field, evidence, html field
 ("agent.name", "name of the agent (수임인) written in the agent section", "text", "agent", "F1", ["L1", "V1"], "HF1"),
 ("agent.birth", "birth date of the agent", "text", "agent", "F2", ["L2", "V2"], "HF2"),
 ("agent.relation", "agent's stated relationship to the principal (본인과의 관계)", "text", "agent", "F3", ["L3", "V3"], "HF3"),
 ("agent.phone", "contact phone number of the agent", "identifier", "agent", "F4", ["L4", "V4"], "HF4"),
 ("agent.address", "address of the agent", "text", "agent", "F5", ["L5", "V5"], "HF5"),
 ("period", "delegation period (start ~ end) of the power of attorney", "text", None, "F6", ["L6", "V6"], "HF8"),
 ("grant_date", "date of the power of attorney written on the standalone date line", "text", None, "F7", ["V7"], "HF9"),
 ("grantor.name", "name (상호) of the grantor/principal written in the grantor section", "text", "grantor", "F8", ["L8", "V8"], "HF11"),
 ("grantor.ceo", "representative of the grantor entity", "text", "grantor", "F9", ["L9", "V9"], "HF12"),
 ("grantor.biz_no", "business registration number of the grantor", "identifier", "grantor", "F10", ["L10", "V10"], "HF13"),
 ("grantor.corp_reg_no", "corporate registration number of the grantor", "identifier", "grantor", "F11", ["L11", "V11"], "HF14"),
 ("grantor.address", "head office address of the grantor", "text", "grantor", "F12", ["L12", "V12"], "HF15"),
 ("grantor.phone", "contact phone number of the grantor", "identifier", "grantor", "F13", ["L13", "V13"], "HF16"),
]
contract = {"schema_version": "docgen-training-contract-v1", "input_id": FORM,
 "fields": [{"id": i, "meaning": m, "kind": k, "required": True} for i, m, k, r, s, e, h in F],
 "relations": [{"id": i + ".role", "field": i, "predicate": "role_of", "target": r,
                "meaning": "actual visible party role (section owner) of this field"} for i, m, k, r, s, e, h in F if r]}
dump("contract.json", contract)


def dnote(i):
    if i == "grantor.ceo":
        return "source value includes the title; HTML binds only the name part (static title prefix outside the field)"
    if i == "grant_date":
        return "unlabeled standalone date; HTML grant_date is also unlabeled; role (document date) taken from source reader"
    return None


deriv = {"schema_version": "docgen-contract-derivation-v1", "input_id": FORM, "source_document_id": SOURCE,
 "task_scope": "KIE: names, numbers, dates, amounts, addresses, item/transaction data; excludes checkbox state, seal/signature images, blank bank-use cells, form codes/logos, general notices/terms",
 "fields": [{"canonical_id": i, "source_field_id": s, "source_evidence_ids": e, "html_counterpart": h, "html_key": i,
             "canonical_basis": "HTML key adopted because binding corresponds to the source label/section meaning",
             "included": True, "required": True, "reason": "major source data field", "note": dnote(i)} for i, m, k, r, s, e, h in F],
 "relations": [{"rule_id": i + ".role", "field": i, "predicate": "role_of", "target": r,
                "source_basis": ("section heading '1. 대리인(수임인) 정보' (E1), block B1/C1" if r == "agent" else "section heading '3. 위임인(본인)' (E2), block B3/C3"),
                "source_evidence_ids": (["H1", "C1"] if r == "agent" else ["H3", "C3"]),
                "source_entity": ("E1" if r == "agent" else "E2")} for i, m, k, r, s, e, h in F if r],
 "no_relation_fields": [{"canonical_id": "period", "reason": "source owner_id null (delegation box, no party owner)"},
                        {"canonical_id": "grant_date", "reason": "source owner_id null"}],
 "excluded": [
  {"source_evidence_ids": ["X1"], "html_keys": ["tasks.0", "tasks.1"], "reason": "source reader excluded delegated-matter wording as general text (not an individual value field); no wildcard/belongs_to rules needed"},
  {"source_evidence_ids": ["X2"], "html_keys": ["grantor.type"], "reason": "checkbox selection state out of scope"},
  {"source_evidence_ids": ["X3"], "reason": "seal image out of scope"},
  {"source_evidence_ids": ["X4"], "html_keys": ["attachment"], "reason": "general notice text"},
  {"source_evidence_ids": ["X5"], "html_keys": ["recipient"], "reason": "addressee wording excluded by source reader as fixed form phrase"}],
 "html_only_fields": [],
 "unresolved": [],
 "adapter_limitations": ["No repeated records in this form, so no belongs_to rules.",
                         "grant_date meaning rests on an unlabeled standalone date line (position-based) in both source and HTML."],
 "preparation": "ready"}
dump("contract_derivation.json", deriv)

# ---------------- Candidates ----------------
OUT = "OUT"
tasks = (OUT, "delegated-matter wording: excluded in source contract (X1)")
recip = (OUT, "addressee/recipient line: excluded in source contract (X5)")
box = (OUT, "checkbox/option group: selection state out of scope")
MAPS = {
 "D56K5V": {"F1": "agent.name", "F2": "agent.birth", "F3": "agent.relation", "F4": "agent.phone", "F5": "agent.address", "F6": tasks, "F7": "period", "F8": "grant_date",
            "F9": "grantor.name", "F10": "grantor.ceo", "F11": "grantor.biz_no", "F12": "grantor.corp_reg_no", "F13": "grantor.address", "F14": "grantor.phone"},
 "DA6LVU": {"F1": "agent.name", "F2": "agent.phone", "F3": "agent.address", "F4": tasks, "F5": "grant_date",
            "F6": "grantor.name", "F7": "grantor.ceo", "F8": "grantor.biz_no", "F9": "grantor.address"},
 "DC37C6": {"F1": "agent.name", "F2": "agent.relation", "F3": "agent.phone", "F4": "agent.address", "F5": tasks, "F6": "period", "F7": "grant_date",
            "F8": "grantor.name", "F9": "grantor.ceo", "F10": "grantor.biz_no", "F11": "grantor.corp_reg_no", "F12": "grantor.address", "F13": "grantor.phone", "F14": recip},
 "DEH5MH": {"F1": "grantor.name", "F2": "extra.grantor.birth", "F3": "agent.relation", "F4": "grantor.phone", "F5": "grantor.address", "F6": tasks, "F7": "period", "F8": "grant_date",
            "F9": box, "F10": "agent.name", "F11": "extra.agent.ceo", "F12": "extra.agent.biz_no", "F13": "extra.agent.corp_reg_no", "F14": "agent.address", "F15": "agent.phone", "F16": recip},
 "DMT6J3": {"F1": "agent.birth", "F2": "agent.name", "F3": "agent.phone", "F4": "agent.relation", "F5": "agent.address", "F6": tasks, "F7": "period", "F8": "grant_date",
            "F9": "grantor.name", "F10": "grantor.ceo", "F11": "grantor.biz_no", "F12": "grantor.corp_reg_no", "F13": "grantor.address", "F14": "grantor.phone"},
 "DSTXS4": {"F1": "agent.name", "F2": "agent.birth", "F3": "agent.relation", "F4": "agent.phone", "F5": "agent.address", "F6": tasks, "F7": "period", "F8": "grant_date",
            "F9": "grantor.name", "F10": "grantor.ceo", "F11": "grantor.biz_no", "F12": "grantor.corp_reg_no", "F13": "grantor.address", "F14": "grantor.phone"},
 "DVFZJF": {"F1": "agent.name", "F2": "agent.birth", "F3": "agent.relation", "F4": "agent.phone", "F5": "agent.address", "F6": tasks, "F7": "period",
            "F8": "grantor.name", "F9": "grantor.ceo", "F10": "grantor.biz_no", "F11": "grantor.corp_reg_no", "F12": "grantor.address", "F13": "grantor.phone", "F14": "grant_date", "F15": recip},
}
NOTES = {
 "D56K5V": "all 13 scope fields present; section roles match",
 "DA6LVU": "missing agent.birth, agent.relation, period, grantor.corp_reg_no, grantor.phone (closed inventory); date line mapped to grant_date",
 "DC37C6": "missing agent.birth; date under heading (일자)",
 "DEH5MH": "section roles swapped (person block under 위임인, company block under 대리인); mapped by section role: missing agent.birth, grantor.ceo/biz_no/corp_reg_no; 4 in-scope extras; agent.relation owner unreadable",
 "DMT6J3": "all 13 present (row cells reordered); date unlabeled",
 "DSTXS4": "all 13 present; date unlabeled (reader alternatives: write date / start-date mark)",
 "DVFZJF": "all 13 present; date line after delegation box mapped to grant_date",
}
ROLE_FIELDS = {i: r for i, m, k, r, s, e, h in F if r}


def role_of_entity(ent):
    t = ent["interpretation"]["role"] or ""
    return "agent" if "대리인" in t else ("grantor" if "위임인" in t else None)


def encl(locs):
    return [round(min(l["bbox"][0] for l in locs), 4), round(min(l["bbox"][1] for l in locs), 4),
            round(max(l["bbox"][2] for l in locs), 4), round(max(l["bbox"][3] for l in locs), 4)]


summary = {}
for cid, mp in MAPS.items():
    d = json.load(open(os.path.join(E, "reads", cid + ".json"), encoding="utf-8"))
    flds = {f["id"]: f for f in d["fields"]}
    ents = {e["id"]: e for e in d["entities"]}
    assert set(mp) == set(flds), (cid, set(flds) ^ set(mp))
    facts, rels, emaps, rmaps, outs = [], [], [], [], []
    present = {}
    for fid, tgt in mp.items():
        f = flds[fid]
        o = f["observation"]
        ip = f["interpretation"]
        if isinstance(tgt, tuple):
            outs.append({"candidate_field_id": fid, "candidate_evidence_ids": o["value_evidence_ids"], "label": o["label"], "reason": tgt[1]})
            continue
        locs = o["value_locations"]
        ev = ["%s:%s" % (fid, ",".join(o["value_evidence_ids"] + o["label_evidence_ids"]))]
        facts.append({"id": tgt, "state": o["state"], "value": o["value"], "page": locs[0]["page"], "bbox": encl(locs), "evidence": "; ".join(ev)})
        present[tgt] = fid
        orole = role_of_entity(ents[ip["owner_id"]]) if ip["owner_id"] else None
        basis = "label=%r block=%s owner-role=%s; reader meaning=%s" % (o["label"], o["block_id"], orole, ip["semantic_name"])
        emaps.append({"canonical_id": tgt, "source_field_ids": [], "candidate_field_ids": [fid],
                      "status": "extra" if tgt.startswith("extra.") else "matched",
                      "source_evidence_ids": [], "candidate_evidence_ids": o["value_evidence_ids"] + o["label_evidence_ids"],
                      "basis": basis, "alternatives": list(ip.get("alternatives") or [])})
        if tgt in ROLE_FIELDS:
            oid = ip["owner_id"]
            ent = ents.get(oid) if oid else None
            role = role_of_entity(ent) if ent else None
            rid = tgt + ".role"
            if ent and ip["status"] == "resolved" and role:
                revs = ["%s:%s" % (fid, ",".join(o["value_evidence_ids"])), "%s:%s" % (oid, ",".join(ent["evidence_ids"]))]
                rels.append({"rule_id": rid, "field_id": tgt, "state": "observed", "target": role, "page": locs[0]["page"], "bbox": encl(locs), "evidence": "; ".join(revs)})
                rmaps.append({"rule_id": rid, "candidate_field_id": fid, "candidate_owner_id": oid, "actual_role": ent["interpretation"]["role"],
                              "canonical_actual_target": role, "candidate_evidence_ids": o["value_evidence_ids"] + ent["evidence_ids"],
                              "status": "observed", "shared_evidence": True})
            else:
                rels.append({"rule_id": rid, "field_id": tgt, "state": "unreadable", "target": None})
                rmaps.append({"rule_id": rid, "candidate_field_id": fid, "candidate_owner_id": None, "actual_role": None,
                              "canonical_actual_target": None, "candidate_evidence_ids": o["value_evidence_ids"],
                              "status": "ambiguous", "shared_evidence": True, "reason": ip["reason"]})
    for i, m, k, r, s, e, h in F:
        if i not in present:
            emaps.append({"canonical_id": i, "source_field_ids": [s], "candidate_field_ids": [], "status": "missing",
                          "source_evidence_ids": e, "candidate_evidence_ids": [],
                          "basis": "no field with this meaning/section role in candidate observation (inventory_complete=%s)" % d["inventory_complete"],
                          "alternatives": []})
    for em in emaps:
        if em["status"] == "matched":
            row = [x for x in F if x[0] == em["canonical_id"]][0]
            em["source_field_ids"] = [row[4]]
            em["source_evidence_ids"] = row[5]
    relcomplete = all(r["state"] == "observed" for r in rels)
    unresolved = [{"candidate_field_ids": u["affected_ids"], "reason": u["reason"], "alternatives": u["alternatives"]} for u in d["uncertainties"]]
    observed = {"schema_version": "docgen-semantic-v1", "input_id": FORM, "document_id": cid, "page_count": 1, "complete": True,
                "facts": facts, "relations_complete": relcomplete, "relations": rels}
    align = {"schema_version": "docgen-semantic-alignment-v1", "source_document_id": SOURCE, "candidate_document_id": cid,
             "element_mappings": emaps, "relation_mappings": rmaps, "html_binding_mappings": [],
             "out_of_scope_exclusions": outs, "unresolved": unresolved,
             "adapter_limitations": ["html_binding_mappings empty: HTML is a shared template rendered with example values; per-candidate declared values not available",
                                     "ids starting with extra. are in-scope occurrences without a contract field; calculator treatment unverified"]}
    dump("observed_%s.json" % cid, observed)
    dump("alignment_%s.json" % cid, align)
    summary[cid] = (observed["complete"], relcomplete, len(facts), NOTES[cid])
for c, (a, b, n, t) in summary.items():
    print("%s complete=%s relations_complete=%s facts=%d notes=%s" % (c, str(a).lower(), str(b).lower(), n, t))
print(len(contract["fields"]), len(contract["relations"]))
