import json
W=r"C:/Users/hanati/Desktop/김수현/개발/docgen_eval/html_docgen_eval/experiments/EVALUATION/m1_validation_20261203/align/auto_transfer_application/"
# (canonical id, meaning, kind, src field, src evidence, html key, role)
C=[
("branch","handling branch (취급점)","text","F1",["V12","V13"],"branch",None),
("biller.fee_type","fee type (요금종류)","text","F3",["V16","V17"],"biller.fee_type",None),
("loan_product","loan product name (대출상품명)","text","F5",["V20","V21"],"loan_product",None),
("loan_account","payer number / loan account number (납부자번호)","identifier","F6",["V22","V23","V24"],"loan_account",None),
("applicant.name","applicant (payer) name","text","F7",["V25","V26"],"applicant.name","applicant"),
("applicant.birth","applicant birth date","text","F8",["V27","V28"],"applicant.birth","applicant"),
("applicant.phone","applicant contact phone","identifier","F9",["V29","V30"],"applicant.phone","applicant"),
("applicant.address","applicant address","text","F10",["V31","V32"],"applicant.address","applicant"),
("debit.bank","withdrawal bank name","text","F11",["V33","V34"],"debit.bank",None),
("debit.account","withdrawal account number","identifier","F12",["V35","V36"],"debit.account",None),
("debit.holder","account holder (예금주) name","text","F13",["V37","V38"],"debit.holder","holder"),
("debit.holder_birth","account holder birth date","text","F14",["V39","V40"],"debit.holder_birth","holder"),
("debit.holder_phone","account holder mobile phone","identifier","F15",["V41","V42"],"debit.holder_phone","holder"),
("transfer_day","withdrawal day (출금일)","text","F17",["V45","V46"],"transfer_day",None),
("start_month","transfer start (이체개시)","text","F18",["V47","V48"],"start_month",None),
("amount","withdrawal amount (출금금액)","text","F19",["V49","V50"],"amount",None),
("apply_date","application date","text","F21",["V53"],"apply_date",None),
("signature","applicant signer name printed beside signature (신청인)","text","F22",["V54","V55"],"signature","applicant"),
("holder_signature","account holder signer name printed beside signature (예금주)","text","F23",["V56","V57"],"holder_signature","holder"),
]
contract={"schema_version":"docgen-training-contract-v1","input_id":"auto_transfer_application",
 "fields":[{"id":i,"meaning":m,"kind":k,"required":True} for i,m,k,*_ in C],"relations":[]}
for i,m,k,sf,ev,hk,role in C:
    if role:
        contract["relations"].append({"id":i+".role","field":i,"predicate":"role_of","target":role,
          "meaning":"actual visible party role (applicant vs account holder) of "+m})
json.dump(contract,open(W+"contract.json","w",encoding="utf-8"),ensure_ascii=False,indent=1)
der={"schema_version":"docgen-contract-derivation-v1","input_id":"auto_transfer_application","source_document_id":"DPGMBJ",
 "task_scope":"KIE: names, numbers, dates, amounts, addresses, transaction data values; excluding checkbox states, seal/signature images, bank-use blanks, form code/logo, generic notices",
 "fields":[],"relations":[],"excluded":[],"unresolved":[],"adapter_limitations":[]}
for i,m,k,sf,ev,hk,role in C:
    der["fields"].append({"canonical_id":i,"source_field_id":sf,"source_evidence_ids":ev,"html_counterpart":hk,"html_binding_status":"explicit",
      "required":True,"basis":"major source data field; labeled value read in source","kind_reason":"conservative type; text for mixed-format values"})
for i,m,k,sf,ev,hk,role in C:
    if role:
        ent={"applicant":"E1","holder":"E2"}[role]
        der["relations"].append({"rule_id":i+".role","source_field_id":sf,"source_owner_id":ent,"source_evidence_ids":ev+(["V5","V6"] if role=="applicant" else ["V7","V8"]),
         "basis":"source block/heading/label establishes owner role "+role})
ex=[("F2","checkbox option group (신청구분)"),("F4","checkbox option group (이체대상)"),("F16","checkbox option group (관계)"),("F20","checkbox option group (동의 여부)"),
    ("V1/B0","heading '중소기업은행 앞' (biller.name): block heading only, no distinct source field; not required"),
    ("V58","logo/form code/approval box"),("V59","decorative title"),("V60","generic notice"),("V61","generic notice/application sentence"),("V62","signature/seal images"),("V63","bank-use blank")]
der["excluded"]=[{"ref":a,"reason":b} for a,b in ex]
der["unresolved"]=["F11 debit.bank and F12 debit.account: owner not established in source (own=None); no role rule created",
 "signature/holder_signature: printed name beside signature box; source role from labels 신청인/예금주 (E1/E2 assigned by source reader)"]
der["adapter_limitations"]=["No conditional relations; no repeated record groups in this form (belongs_to not applicable)",
 "HTML key bank/biller.name have no source field counterpart (header logo / heading)"]
json.dump(der,open(W+"contract_derivation.json","w",encoding="utf-8"),ensure_ascii=False,indent=1)
