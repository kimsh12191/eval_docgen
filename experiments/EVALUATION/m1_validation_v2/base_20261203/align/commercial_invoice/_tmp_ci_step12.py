import json
E_ = '../..'
src = json.load(open(E_ + '/reads/DLBKLW.json', encoding='utf-8'))


def dump(o, fn):
    json.dump(o, open(fn, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


# ---------- HTML analysis ----------
regions = [
    ("H0", None, "COMMERCIAL INVOICE (title)"),
    ("H1", None, "① Shipper/Exporter"), ("H2", None, "② For account & risk of Messrs. (Consignee)"),
    ("H3", None, "③ Notify party"), ("H4", None, "④ Port of loading"), ("H5", None, "⑤ Final destination"),
    ("H6", None, "⑥ Carrier"), ("H7", None, "⑦ Sailing on or about"), ("H8", None, "⑧ No. & date of invoice"),
    ("H9", None, "⑨ No. & date of L/C"), ("H10", None, "⑩ L/C issuing bank"), ("H11", None, "⑪ Remarks"),
    ("H12", None, "Goods table (Marks / Description / Quantity-Unit / Unit-price / Amount)"),
    ("H13", "H12", "Repeated goods row (tr per item; description + MODEL, quantity, unit price, amount)"),
    ("H14", "H12", "TOTAL row"), ("H15", None, "Signed by block"),
    ("H16", None, "Hidden repeated header (.cont-hd, display:none unless pg-repeated)")]
regs = [{"id": i, "parent_id": p, "display_heading": t, "code_refs": []} for i, p, t in regions]


def F(i, reg, label, ctx, key, val, rp=None, hp=None, extra=None, conf=None):
    sel = "[data-field='%s']" % key if key else (extra or "")
    return {"id": i, "region_id": reg, "display_label": label, "display_context": ctx, "header_path": hp or [], "repeat_path": rp,
            "declared_key": key, "declared_value": val, "binding_status": "explicit" if key else "absent",
            "code_refs": [{"file": "generated.html", "selector": sel, "snippet": ("data-field=%s" % key if key else extra)}],
            "conflicts": conf or [], "visibility_status": "requires_render"}


flds = [
    F("HF1", "H1", "Shipper/Exporter", ["Shipper/Exporter"], "shipper.name", "Mekong Garment JSC"),
    F("HF2", "H1", "Shipper/Exporter (second line of cell)", ["Shipper/Exporter"], "shipper.address", "45 Le Loi St, District 1, Ho Chi Minh City, VIETNAM"),
    F("HF3", "H8", "No. & date of invoice", ["No. & date of invoice"], "invoice_no", "MGJ-2512-054"),
    F("HF4", "H8", "No. & date of invoice (second line)", ["No. & date of invoice"], "invoice_date", "30 DEC 2025"),
    F("HF5", "H2", "For account & risk of Messrs. (Consignee)", ["(Consignee)"], "consignee.name", "UNION TRADING CO., LTD."),
    F("HF6", "H2", "For account & risk of Messrs. (Consignee) (second line)", ["(Consignee)"], "consignee.address", "6F, GREEN KNOWLEDGE INDUSTRY CENTER, 361 DASAN-RO, JUNG-GU, SEOUL 04766, KOREA"),
    F("HF7", "H9", "No. & date of L/C", ["No. & date of L/C"], None, None, extra="td under label no. 9 (empty cell)"),
    F("HF8", "H10", "L/C issuing bank", ["L/C issuing bank"], None, None, extra="td under label no. 10 (empty cell)"),
    F("HF9", "H3", "Notify party", ["Notify party"], "notify", "SAME AS ABOVE"),
    F("HF10", "H11", "Terms of delivery:", ["Remarks"], "terms.delivery", "FOB HO CHI MINH CITY (CAT LAI), VIETNAM (INCOTERMS 2020)"),
    F("HF11", "H11", "Terms of payment:", ["Remarks"], "terms.payment", "T/T 60 DAYS AFTER B/L DATE"),
    F("HF12", "H11", "Country of origin:", ["Remarks"], "origin", "VIETNAM"),
    F("HF13", "H4", "Port of loading", ["Port of loading"], "port_of_loading", "HO CHI MINH CITY (CAT LAI), VIETNAM"),
    F("HF14", "H5", "Final destination", ["Final destination"], "final_destination", "BUSAN, KOREA"),
    F("HF15", "H6", "Carrier", ["Carrier"], "carrier", "CORAL VOYAGER V.126S"),
    F("HF16", "H7", "Sailing on or about", ["Sailing on or about"], "sailing_date", "01 JAN 2026"),
    F("HF17", "H12", "Marks and numbers of PKGS", ["Marks and numbers of PKGS"], "marks", "UNION / BUSAN, KOREA / C/NO. 1-488 / MADE IN VIETNAM", hp=["Marks and numbers of PKGS"]),
    F("HF18", "H12", "(static) FOB HO CHI MINH CITY under Unit-price/Amount columns", ["Unit-price", "Amount"], None, None,
      extra="tr 2 of table.gd: td.c.small.bold colspan=2 literal text 'FOB HO CHI MINH CITY' (no data-field; hardcoded)",
      conf=[{"type": "static_text_not_binding", "reason": "price-term text is literal markup, not a declared data slot"}]),
]
n = len(flds)
rows = {0: ("Men's Cotton Crew Neck T-Shirt", "MT-277A", "18,100 PCS", "USD 3.70", "USD 66,970.00"),
        1: ("Men's Chino Pants", "CP-237", "8,240 PCS", "USD 11.00", "USD 90,640.00"),
        2: ("Women's Cotton Knit Cardigan", "KC-517", "3,030 PCS", "USD 11.81", "USD 35,784.30")}
heads = {"description": "Description of goods", "model": "MODEL:", "quantity": "Quantity/Unit", "unit_price": "Unit-price", "amount": "Amount"}
for k, vals in rows.items():
    for nm, v in zip(["description", "model", "quantity", "unit_price", "amount"], vals):
        n += 1
        flds.append(F("HF%d" % n, "H13", heads[nm], [heads[nm]], "items.%d.%s" % (k, nm), v, rp="items.%d" % k, hp=[heads[nm]]))
for key, lab, v in [("total_quantity", "TOTAL :", "488 CTNS"), ("total_amount", "(TOTAL row, Amount column)", "USD 193,394.30")]:
    n += 1
    flds.append(F("HF%d" % n, "H14", lab, ["TOTAL row"], key, v))
for key, lab, v in [("signed_by", "Signed by", "Mekong Garment JSC"), ("signer", "(printed name under signature line, no label)", "Nguyen Van An")]:
    n += 1
    flds.append(F("HF%d" % n, "H15", lab, ["Signed by"], key, v))
ha = {"schema_version": "docgen-html-analysis-v1", "document_id": "commercial_invoice_generated", "complete": True,
      "regions": regs, "fields": flds,
      "unresolved": [
          {"id": "U1", "about": "H13", "reason": "Goods rows are written out explicitly (items.0-items.2) in the example; the template loop/count is not visible, so the row count is dynamic/unresolved. Ten blank padding rows follow."},
          {"id": "U2", "about": "HF7,HF8", "reason": "L/C number-date and L/C issuing bank cells have no data-field binding; blank in the template."},
          {"id": "U3", "about": "H16", "reason": ".cont-hd repeats title, invoice no. and date as static text without data-field; hidden by CSS (display:none) unless class pg-repeated is applied; requires render confirmation."},
          {"id": "U4", "about": "H15", "reason": "Signature text in .sig is a static decorative signature (no binding); the printed name has data-field signer."},
          {"id": "U5", "about": "HF1-HF6,HF3,HF4", "reason": "Name+address and invoice no.+date share one cell separated by <br/>; code binds them as separate keys but the visible grouping is one block per cell."},
          {"id": "U6", "about": "total_quantity", "reason": "Declared value carries unit CTNS and sits in the TOTAL label cell; unit/qualifier relation is not declared in code."}]}
dump(ha, 'html_analysis.json')

# ---------- Contract ----------
fields = [
    ("shipper.name", "name of the shipper/exporter", "text", True),
    ("shipper.address", "address of the shipper/exporter", "text", True),
    ("consignee.name", "name of the consignee (for account & risk of Messrs.)", "text", True),
    ("consignee.address", "address of the consignee", "text", True),
    ("notify", "notify party entry", "text", True),
    ("port_of_loading", "port of loading", "text", True),
    ("final_destination", "final destination", "text", True),
    ("carrier", "carrier / vessel and voyage", "text", True),
    ("sailing_date", "sailing on or about date", "text", True),
    ("invoice_no", "invoice number", "identifier", True),
    ("invoice_date", "invoice date", "text", True),
    ("lc_no_date", "L/C number and date (blank slot in source)", "text", False),
    ("lc_issuing_bank", "L/C issuing bank (blank slot in source)", "text", False),
    ("terms.delivery", "terms of delivery", "text", True),
    ("terms.payment", "terms of payment", "text", True),
    ("origin", "country of origin", "text", True),
    ("marks", "marks and numbers of packages", "text", True),
    ("price_term", "price term printed above the unit-price/amount columns", "text", False),
    ("items.*.description", "description of goods of this item", "text", True),
    ("items.*.model", "model number of this item", "text", True),
    ("items.*.quantity", "quantity with unit of this item", "text", True),
    ("items.*.unit_price", "unit price of this item", "text", True),
    ("items.*.amount", "line amount of this item", "text", True),
    ("total_quantity", "total package quantity in TOTAL row", "text", True),
    ("total_amount", "total amount in TOTAL row", "text", True),
    ("signed_by", "company named under Signed by", "text", True),
    ("signer", "printed name of the signer under the signature line", "text", True)]
cf = []
for i, m, k, r in fields:
    d = {"id": i, "meaning": m, "kind": k}
    if r:
        d["required"] = True
    else:
        d["required"] = False
    cf.append(d)
c = {"schema_version": "docgen-training-contract-v1", "input_id": "commercial_invoice", "fields": cf}
rel = []


def R(i, f, t, m):
    rel.append({"id": i, "field": f, "predicate": "belongs_to" if t.startswith("items") else "role_of", "target": t, "meaning": m})


for f in ["shipper.name", "shipper.address"]:
    R(f + ".role", f, "shipper", "actual visible party role of this entry")
for f in ["consignee.name", "consignee.address"]:
    R(f + ".role", f, "consignee", "actual visible party role of this entry")
for f in ["signed_by", "signer"]:
    R(f + ".role", f, "signatory", "actual visible role of this entry in the signature block")
for f in ["description", "model", "quantity", "unit_price", "amount"]:
    R("item.%s.owner" % f, "items.*.%s" % f, "items.*", "actual visible item record owning this %s" % f)
c["relations"] = rel
dump(c, 'contract.json')

# ---------- Derivation ----------
sf = {f['id']: f for f in src['fields']}


def vev(ids):
    out = []
    for i in ids:
        out += sf[i]['observation']['value_evidence_ids'] + sf[i]['observation']['label_evidence_ids']
    return sorted(set(out))


srcmap = {"shipper.name": ["F1"], "shipper.address": ["F2"], "consignee.name": ["F3"], "consignee.address": ["F4"], "notify": ["F5"],
          "port_of_loading": ["F6"], "final_destination": ["F7"], "carrier": ["F8"], "sailing_date": ["F9"], "invoice_no": ["F10"], "invoice_date": ["F11"],
          "lc_no_date": ["F12"], "lc_issuing_bank": ["F13"], "terms.delivery": ["F14"], "terms.payment": ["F15"], "origin": ["F16"], "marks": ["F17"],
          "price_term": ["F21", "F26", "F31"], "items.*.description": ["F18", "F23", "F28"], "items.*.model": ["F19", "F24", "F29"],
          "items.*.quantity": ["F20", "F25", "F30"], "items.*.unit_price": ["F21", "F26", "F31"], "items.*.amount": ["F22", "F27", "F32"],
          "total_quantity": ["F33"], "total_amount": ["F34"], "signed_by": ["F35"], "signer": ["F36"]}
hmap = {k: k for k in ["shipper.name", "shipper.address", "consignee.name", "consignee.address", "notify", "port_of_loading", "final_destination",
                       "carrier", "sailing_date", "invoice_no", "invoice_date", "terms.delivery", "terms.payment", "origin", "marks",
                       "total_quantity", "total_amount", "signed_by", "signer"]}
for nm in ["description", "model", "quantity", "unit_price", "amount"]:
    hmap["items.*." + nm] = "items.N." + nm
hmap["price_term"] = "absent (static literal text HF18, no data-field)"
der_fields = []
for i, m, k, r in fields:
    ids = srcmap[i]
    ev = vev(ids)
    if i == "price_term":
        ev = ["U15"]
    d = {"canonical_id": i, "meaning": m, "kind": k, "source_field_ids": ids, "source_evidence_ids": ev,
         "html_counterpart": hmap.get(i, "absent"), "required": r}
    if i in ("lc_no_date", "lc_issuing_bank"):
        d["decision"] = "included optional; source shows an empty slot. Blank slots are outside required scope and evaluate_empty=false per task scope; HTML has no binding"
        d["html_counterpart"] = "absent (empty cell without data-field)"
    elif i == "price_term":
        d["decision"] = "included optional; in source it is a qualifier (U15) printed under Unit-price/Amount headers, not a separate field; HTML has it only as literal text. Not required, no relation."
    elif i == "notify":
        d["decision"] = "required; relation rule not created: single-field block, source observation has no owner entity for it"
    elif i == "marks":
        d["decision"] = "required; table-level shipping marks, not owned by an item record (source record_id null)"
    elif i in ("total_quantity", "total_amount"):
        d["decision"] = "required; TOTAL row, singleton, not item-owned"
    elif i in ("invoice_date", "sailing_date"):
        d["decision"] = "required; kind text because dates are written as 'DD MON YYYY'"
    elif i.startswith("items."):
        d["decision"] = "required repeated record field; wildcard record schema, count/order/values not fixed"
    elif i in ("signed_by", "signer"):
        d["decision"] = "required; signature IMAGE excluded by scope, printed names kept"
    else:
        d["decision"] = "required major data field"
    der_fields.append(d)
srcev = {"shipper": ("E1", ["H1", "C1"], "label of bordered cell 1 (Shipper/Exporter) contains name and address"),
         "consignee": ("E2", ["H2", "C2"], "label of bordered cell 2 (Consignee) contains name and address"),
         "signatory": ("E3", ["SL", "SV", "SN"], "under Signed by label: company and printed name"),
         "items.*": ("R1,R2,R3", ["TH12", "TH13", "TH14", "TH15", "TH16", "R1d", "R1q"], "goods-table logical rows (description/model, quantity, unit price, amount on the same horizontal band under the table headers)")}
der_rel = []
for r in rel:
    e, evs, why = srcev[r["target"]]
    der_rel.append({"rule_id": r["id"], "field": r["field"], "predicate": r["predicate"], "target": r["target"], "source_owner_ids": [e],
                    "source_evidence_ids": evs, "basis": why, "inferred_from_field_id_string": False})
der = {"schema_version": "docgen-contract-derivation-v1", "input_id": "commercial_invoice", "source_document_id": "DLBKLW",
       "inputs": ["reads/DLBKLW.json", "html_analysis.json", "task scope (KIE)"],
       "fields": der_fields, "relations": der_rel,
       "exclusions": [{"item": "signature image (SG)", "reason": "task scope: stamp/signature images excluded"},
                      {"item": "document title (T0) and circled form-code numbers", "reason": "task scope: titles/form codes excluded"}],
       "html_only_not_added": [], "unresolved": [],
       "adapter_limitations": ["Each relation rule needs >=1 occurrence; all rules have source occurrences.",
                               "items.*.model is required per source (each source record had MODEL); candidates that omit it show as missing."],
       "preparation": "ready"}
dump(der, 'contract_derivation.json')
print('ok', len(cf), len(rel))
