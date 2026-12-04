import json
W="C:/Users/hanati/Desktop/김수현/개발/docgen_eval/html_docgen_eval/experiments/EVALUATION/m1_validation_20261203/align/auto_transfer_application/"
c=json.load(open(W+"_tmp_at_prep.json",encoding="utf-8"))
p={"form":"auto_transfer_application","source":"DPGMBJ","status":"partial",
"status_reasons":["D42L9V: branch value visible only inside excluded header evidence V39; correspondence unresolved so observed complete=false (per-candidate partial)",
 "Contract has no conditional relations; debit.bank/debit.account owner not established in source so no role rule (documented adapter limitation)",
 "Element and relation reads share the same observation evidence (shared_evidence=true)"],
"artifacts":{"html_analysis":"html_analysis.json","contract":"contract.json","contract_derivation":"contract_derivation.json",
  "alignments":["alignment_%s.json"%k for k in c],"observed":["observed_%s.json"%k for k in c]},
"inputs":{"html":"generated.html (template rendered with example values; static analysis only)","observations":"reads/<id>.json frozen, not modified; no images, render, labels or scores viewed"},
"scope":"KIE data values; checkbox states, seal/signature images, bank-use blanks, form code/logo, notices excluded; contract frozen before candidate comparison",
"label_provenance":"none (no annotation.json produced)",
"reader_aligner_independence":"Raw observations were produced by separate blind readers; the aligner saw source observation, HTML and all candidate observations but not images, blind_key or scores. Mapping done by label/block/role; values not used for matching (DLXPVN values that look shifted between fields were mapped by label and preserved).",
"candidates":c,
"notes":["DPELCJ signature rows: observation owner_id null but resolved interpretation with literal labels 신청인/예금주; relation target taken from the label",
 "No candidate observation showed a role swap between applicant and holder labels"]}
json.dump(p,open(W+"preparation.json","w",encoding="utf-8"),ensure_ascii=False,indent=1)
