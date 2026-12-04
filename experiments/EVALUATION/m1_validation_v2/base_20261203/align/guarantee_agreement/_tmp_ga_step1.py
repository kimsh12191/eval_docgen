import json, os
W = os.path.dirname(os.path.abspath(__file__))
def dump(name, obj):
    with open(os.path.join(W, name), "w", encoding="utf8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)

# ---------------- html_analysis ----------------
regions = [
 {"id":"H1","parent_id":None,"display_heading":"(page header) 기업은행 / 여신-1401 서식 코드 / 개인보증인용","code_refs":[{"file":"generated.html","selector":".bf-head","snippet":"<div class=\"bf-head\">"}]},
 {"id":"H2","parent_id":None,"display_heading":"보증약정서 (근보증용) + 담당/책임자 결재란","code_refs":[{"file":"generated.html","selector":".bf-titlerow","snippet":"<h1 class=\"title\">보증약정서"}]},
 {"id":"H3","parent_id":None,"display_heading":"중소기업은행 앞 (취급점: ...)","code_refs":[{"file":"generated.html","selector":"[data-field='creditor']","snippet":"data-field=\"creditor\""}]},
 {"id":"H4","parent_id":None,"display_heading":"채무자 (merged th rowspan=2 in top table)","code_refs":[{"file":"generated.html","selector":"table.bf.thick tr:nth-child(1) th[rowspan='2']","snippet":"<th rowspan=\"2\">채무자</th>"}]},
 {"id":"H5","parent_id":None,"display_heading":"보증인 (merged th rowspan=3 in top table)","code_refs":[{"file":"generated.html","selector":"table.bf.thick tr:nth-child(3) th[rowspan='3']","snippet":"<th rowspan=\"3\">보증인</th>"}]},
 {"id":"H6","parent_id":None,"display_heading":"제1조(보증채무의 범위 및 최고액)","code_refs":[{"file":"generated.html","selector":"div.art","snippet":"제1조(보증채무의 범위 및 최고액)"}]},
 {"id":"H7","parent_id":None,"display_heading":"제2조~제5조 notices (general text)","code_refs":[{"file":"generated.html","selector":"div.notice","snippet":"제2조(보증기간)"}]},
 {"id":"H8","parent_id":None,"display_heading":"보증인 자필 기재란 (반드시 보증인이 직접 기재하십시오)","code_refs":[{"file":"generated.html","selector":".bf-sec","snippet":"보증인 자필 기재란"}]},
 {"id":"H9","parent_id":None,"display_heading":"explanation checkbox row + date/signature line (보증인 ... (인감))","code_refs":[{"file":"generated.html","selector":".between","snippet":"data-field=\"contract_date\""}]},
 {"id":"H10","parent_id":None,"display_heading":"※ 은행 사용란 (고객은 기재하지 마십시오)","code_refs":[{"file":"generated.html","selector":".bf-use","snippet":"은행 사용란"}]},
]
def hf(i, region, label, ctx, key, val, line, sel, extra=None, conflicts=None, vis="requires_render", hp=None):
    d = {"id":f"HF{i}","region_id":region,"display_label":label,"display_context":ctx,"header_path":hp or [],
         "repeat_path":None,"declared_key":key,"declared_value":val,"binding_status":"explicit" if key else "absent",
         "code_refs":[{"file":"generated.html","line":line,"selector":sel,"snippet":f"data-field=\"{key}\"" if key else sel}],
         "conflicts":conflicts or [],"visibility_status":vis}
    if extra: d["notes"]=extra
    return d
HEAD=["채무자"]; GU=["보증인"]
fields = [
 hf(1,"H1",None,["page header"],"bank","기업은행",152,"[data-field='bank']","logo/bank name text in header (form identity, out of KIE scope)"),
 hf(2,"H3",None,["중소기업은행 앞"],"creditor","중소기업은행",160,"[data-field='creditor']","addressee line; label is the trailing word '앞'"),
 hf(3,"H3","취급점",["중소기업은행 앞 (취급점: ...)"],"branch","범어지점",160,"[data-field='branch']"),
 hf(4,"H4","상호(법인명)",HEAD,"debtor.name","(주)유니온무역",165,"[data-field='debtor.name']",hp=["채무자","상호(법인명)"]),
 hf(5,"H4","사업자등록번호",HEAD,"debtor.biz_no","264-82-36559",165,"[data-field='debtor.biz_no']",hp=["채무자","사업자등록번호"]),
 hf(6,"H4","대표자",HEAD,"debtor.ceo","박찬연",166,"[data-field='debtor.ceo']",hp=["채무자","대표자"]),
 hf(7,"H4","소재지",HEAD,"debtor.address","서울특별시 중구 다산로 361, 6층",166,"[data-field='debtor.address']",hp=["채무자","소재지"]),
 hf(8,"H5","성 명",GU,"guarantor.name","박찬연",167,"[data-field='guarantor.name']",hp=["보증인","성 명"]),
 hf(9,"H5","실명번호",GU,"guarantor.rrn","900210-1******",167,"[data-field='guarantor.rrn']",hp=["보증인","실명번호"]),
 hf(10,"H5","주 소",GU,"guarantor.address","서울특별시 서초구 방배로 524, 110동 501호",168,"[data-field='guarantor.address']",hp=["보증인","주 소"]),
 hf(11,"H5","연락처",GU,"guarantor.phone","010-5907-7253",169,"[data-field='guarantor.phone']",hp=["보증인","연락처"]),
 hf(12,"H5","채무자와의 관계",GU,"guarantor.relation","대표이사",169,"[data-field='guarantor.relation']",hp=["보증인","채무자와의 관계"]),
 hf(13,"H6","한정근보증 (option text of 보증방법 checkbox row)",["제1조","보증방법 및 피보증채무"],"method","한정근보증",178,"[data-field='method']","value is the label of one checkbox option (■ marks it); selection state is out of task scope",
    conflicts=[{"type":"display_vs_declared_scope","reason":"displayed as a checkbox option label, not a free-text value slot; same words reappear in the handwritten section (handwritten.method)"}]),
 hf(14,"H6","피보증채무",["제1조","보증방법 및 피보증채무"],"secured_debt","일반자금대출 거래",179,"[data-field='secured_debt']"),
 hf(15,"H6","보증채무최고액 (Hangul amount)",["제1조"],"max_amount_korean","금 삼십구억원정",181,"[data-field='max_amount_korean']",
    "same table cell as max_amount; the Hangul and the numeric amount are two declared keys in one cell with one label",
    conflicts=[{"type":"one_display_slot_two_keys","reason":"a single label '보증채무최고액' covers both keys; the source can display them as one combined value"}],hp=["제1조","보증채무최고액"]),
 hf(16,"H6","보증채무최고액 (numeric, in '(₩ ...)')",["제1조"],"max_amount","3,900,000,000",181,"[data-field='max_amount']","no own label; follows the Hangul amount inside parentheses with a ₩ sign",hp=["제1조","보증채무최고액"]),
 hf(17,"H6","보증기간",["제1조"],"period","2026년 2월 3일 ~ 2029년 2월 3일",182,"[data-field='period']",hp=["제1조","보증기간"]),
 hf(18,"H8","보증방법",["보증인 자필 기재란"],"handwritten.method","한정근보증",193,"[data-field='handwritten.method']",hp=["보증인 자필 기재란","보증방법"]),
 hf(19,"H8","보증인 성명",["보증인 자필 기재란"],"handwritten.name","박찬연",193,"[data-field='handwritten.name']",hp=["보증인 자필 기재란","보증인 성명"]),
 hf(20,"H8","보증채무최고액",["보증인 자필 기재란"],"handwritten.max_amount","금 삼십구억원정",194,"[data-field='handwritten.max_amount']",hp=["보증인 자필 기재란","보증채무최고액"]),
 hf(21,"H8","설명 확인",["보증인 자필 기재란"],"handwritten.confirm","충분히 설명듣고 이해함",195,"[data-field='handwritten.confirm']",hp=["보증인 자필 기재란","설명 확인"]),
 hf(22,"H9","보증인은 ... 사본을 수령하였습니다 (예/아니오)",["explanation checkbox row"],"explained","예",198,"[data-field='explained']","checkbox pair '예/아니오'; ■/□ markers use data-box/data-opt attributes (not data-field)"),
 hf(23,"H9",None,["date/signature line"],"contract_date","2026년 02월 03일",201,"[data-field='contract_date']","no label; date left of the 보증인 signature line"),
 hf(24,"H9","보증인",["date/signature line"],"signature","박찬연",202,"[data-field='signature']","printed signer name after the label 보증인; next to a '(인감)' span with data-mark=seal.guarantor (a seal slot, out of scope)"),
]
html_analysis = {
 "schema_version":"docgen-html-analysis-v1","document_id":"guarantee_agreement-template",
 "complete":True,"regions":regions,"fields":fields,
 "includes_macros_loops":"none; single static template with example values inside data-field spans. No repeat containers, no conditionals.",
 "render_checks":[
   "overflow:hidden .page 794x1123 may clip long content (page may be clipped at bottom)",
   ".pg-repeat.bf-cont header is display:none unless JS adds pg-repeated; duplicate DOM of 기업은행/서식 코드 text",
   ".hand rotated handwriting-style text; .inmark seal overlays",
   "checkbox glyphs (■/□) are plain text in .opt/.chk and data-box spans"],
 "unresolved":["Example values in the template are not a binding to any candidate; candidate values are injected elsewhere and not accessible.",
               "Visibility of every slot requires render; DOM presence is not treated as visibility."]
}
dump("html_analysis.json", html_analysis)

# ---------------- contract ----------------
F = [
 ("debtor.name","name (상호/법인명) of the debtor party","text"),
 ("debtor.biz_no","business registration number of the debtor party","identifier"),
 ("debtor.ceo","representative of the debtor party","text"),
 ("debtor.address","location/address (소재지) of the debtor party","text"),
 ("guarantor.name","name of the guarantor party (성명 in the guarantor section)","text"),
 ("guarantor.rrn","identity number (실명번호) of the guarantor party","identifier"),
 ("guarantor.address","address of the guarantor party","text"),
 ("guarantor.phone","contact phone number of the guarantor party","identifier"),
 ("guarantor.relation","guarantor's relationship to the debtor (채무자와의 관계)","text"),
 ("secured_debt","guaranteed debt (피보증채무) description in Article 1","text"),
 ("max_amount","maximum guaranteed amount (보증채무최고액) in Article 1, Hangul and/or numeric rendering as one value","text"),
 ("period","guarantee period (보증기간) in Article 1","text"),
 ("handwritten.method","guarantee method entered in the guarantor handwritten section","text"),
 ("handwritten.name","guarantor name entered in the handwritten section (보증인 성명)","text"),
 ("handwritten.max_amount","maximum guaranteed amount entered in the handwritten section","text"),
 ("handwritten.confirm","explanation confirmation phrase entered in the handwritten section","text"),
 ("contract_date","contract/signing date on the signature line","text"),
 ("signature","signer name printed next to the label 보증인 on the signature line","text"),
]
contract = {"schema_version":"docgen-training-contract-v1","input_id":"guarantee_agreement",
  "fields":[{"id":i,"meaning":m,"kind":k,"required":True} for i,m,k in F],
  "relations":[]}
REL = [("debtor.name","debtor"),("debtor.biz_no","debtor"),("debtor.ceo","debtor"),("debtor.address","debtor"),
       ("guarantor.name","guarantor"),("guarantor.rrn","guarantor"),("guarantor.address","guarantor"),
       ("guarantor.phone","guarantor"),("guarantor.relation","guarantor"),
       ("handwritten.name","guarantor"),("signature","guarantor")]
for f,t in REL:
    contract["relations"].append({"id":f+".role","field":f,"predicate":"role_of","target":t,
        "meaning":"actual visible party role (debtor or guarantor) of this field"})
dump("contract.json", contract)

# ---------------- derivation ----------------
SRC = {  # canonical: (source field ids, evidence ids, html field ids, html key note)
 "debtor.name":(["F1"],["X9","X10","X1","X2"],["HF4"],"debtor.name"),
 "debtor.biz_no":(["F2"],["X11","X12","X1","X2"],["HF5"],"debtor.biz_no"),
 "debtor.ceo":(["F3"],["X13","X14","X1","X2"],["HF6"],"debtor.ceo"),
 "debtor.address":(["F4"],["X15","X16","X1","X2"],["HF7"],"debtor.address"),
 "guarantor.name":(["F5"],["X17","X18","X3","X4"],["HF8"],"guarantor.name"),
 "guarantor.rrn":(["F6"],["X19","X20","X3","X4"],["HF9"],"guarantor.rrn"),
 "guarantor.address":(["F7"],["X21","X22","X3","X4"],["HF10"],"guarantor.address"),
 "guarantor.phone":(["F8"],["X23","X24","X3","X4"],["HF11"],"guarantor.phone"),
 "guarantor.relation":(["F9"],["X25","X26","X3","X4"],["HF12"],"guarantor.relation"),
 "secured_debt":(["F10"],["X27","X28","X5","X6"],["HF14"],"secured_debt"),
 "max_amount":(["F11"],["X29","X30","X5","X6"],["HF15","HF16"],"max_amount_korean + max_amount (one source value shows both)"),
 "period":(["F12"],["X31","X32","X5","X6"],["HF17"],"period"),
 "handwritten.method":(["F13"],["X33","X34","X7","X8"],["HF18"],"handwritten.method"),
 "handwritten.name":(["F14"],["X35","X36","X7","X8"],["HF19"],"handwritten.name"),
 "handwritten.max_amount":(["F15"],["X37","X38","X7","X8"],["HF20"],"handwritten.max_amount"),
 "handwritten.confirm":(["F16"],["X39","X40","X7","X8"],["HF21"],"handwritten.confirm"),
 "contract_date":(["F17"],["X41","X7","X8"],["HF23"],"contract_date"),
 "signature":(["F18"],["X42","X43","X7","X8"],["HF24"],"signature"),
}
fm = {i:(m,k) for i,m,k in F}
fd = []
for cid,(sf,ev,hfs,hk) in SRC.items():
    fd.append({"canonical_id":cid,"meaning":fm[cid][0],"kind":fm[cid][1],"source_field_ids":sf,"source_evidence_ids":ev,
      "html_counterpart":hfs,"html_declared_keys":hk,"included":True,"required":True,
      "basis":"major data value in source observation; in task scope (name/number/date/amount/address/transaction info)"})
fd[10]["note"]="Source reads the Hangul and numeric amounts as ONE value; HTML declares two keys. Contract keeps one source-grounded field; a candidate that splits them is combined into one fact (multi-span, enclosing box) in comparison mode."
fd[16]["note"]="Source date has no label; meaning from position on signature line (X41). kind=text because date formats may vary."
fd[17]["note"]="Printed signer name (not the signature/seal image). Label 보증인 (X42) on the signature line."
rd = []
src_owner = {"debtor":("E1",["X1","X2"]),"guarantor":("E2",["X3","X4"])}
for f,t in REL:
    sf = SRC[f][0][0]
    if f.startswith("debtor."): ent,evs="E1",["X1","X2"]
    elif f.startswith("guarantor."): ent,evs="E2",["X3","X4"]
    else: ent,evs="E3",["X7","X8"]+(["X35"] if f=="handwritten.name" else ["X42"])
    rd.append({"rule_id":f+".role","field":f,"predicate":"role_of","target":t,"source_field_ids":[sf],
        "source_owner_entity":ent,"source_evidence_ids":evs,
        "basis":"source merged row heading / section heading and label establish the party role (reader entity "+ent+")"})
excluded = [
 {"item":"서식 코드 / IBK 로고 / 개인보증인용","source_evidence_ids":["X44"],"reason":"form code and logo are out of KIE scope","html_keys":["bank"]},
 {"item":"중소기업은행 앞 (취급점: 범어지점)","source_evidence_ids":["X45"],"reason":"source reader treated it as an addressee notice; not a source data field in the frozen contract (not added because HTML has keys creditor/branch)","html_keys":["creditor","branch"]},
 {"item":"제1조 보증방법 체크박스 3종 / 설명 확인 예·아니오","source_evidence_ids":["X46"],"reason":"checkbox selection state out of scope","html_keys":["method","explained"]},
 {"item":"서문 및 제2~5조 약관 전문","source_evidence_ids":["X47"],"reason":"general terms text out of scope","html_keys":[]},
 {"item":"(인감) 표기","source_evidence_ids":["X48"],"reason":"seal/stamp out of scope","html_keys":["seal.guarantor (data-mark)"]},
 {"item":"은행 사용란","source_evidence_ids":["X49"],"reason":"bank-use blank area out of scope","html_keys":[]},
]
deriv = {"schema_version":"docgen-contract-derivation-v1","input_id":"guarantee_agreement","source_document_id":"DUNT78","mode":"source-contract",
 "task_scope":"학습용 KIE: 이름, 번호, 날짜, 금액, 주소, 거래·품목 정보 등 데이터 값. 체크박스, 도장·서명 이미지, 은행 사용란, 서식 코드·로고, 일반 안내문/약관 제외",
 "fields":fd,"relations":rd,"excluded":excluded,
 "role_separation":"채무자 대표자 and 보증인 성명 share the value 박찬연 in the source; kept as separate fields/roles (source uncertainty entry notes this).",
 "html_only_fields":["bank","creditor","branch","method","explained"],
 "unresolved":[],
 "adapter_limitations":[
   "No conditional relation support needed: all 11 relation rules are for fields present in the source.",
   "Handwritten method/max_amount/confirm and contract_date have owner_id=null in the source observation, so no role_of rules were made for them (not silently required).",
   "max_amount: one combined source value vs two HTML keys; handled as one contract field."],
 "preparation":"ready"}
dump("contract_derivation.json", deriv)
print(len(contract["fields"]),len(contract["relations"]))
