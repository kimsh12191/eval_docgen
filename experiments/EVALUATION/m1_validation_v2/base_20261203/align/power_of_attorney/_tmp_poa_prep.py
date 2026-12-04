import json
p={"schema_version":"docgen-preparation-v1","input_id":"power_of_attorney","source_document_id":"DJCMVT",
"candidates":["D56K5V","DA6LVU","DC37C6","DEH5MH","DMT6J3","DSTXS4","DVFZJF"],
"status":"partial",
"contract":{"status":"ready","fields":13,"relations":11,"frozen_before_comparison":True},
"unresolved":[
 {"doc":"DEH5MH","item":"agent.relation owner unreadable (reader: unknown owner of relationship field under principal section); relation state=unreadable, relations_complete=false"},
 {"doc":"DEH5MH","item":"section roles are swapped relative to source; mapping chosen by section role + field wording (principal 성명/연락처/주소 -> grantor.name/phone/address; agent 상호/본점소재지/연락처 -> agent.name/address/phone); principal birth and agent ceo/biz_no/corp_reg_no kept as in-scope extra.* IDs. Alternative wording-only mapping (person fields -> agent.*) would give different results and was not used."},
 {"doc":"D56K5V,DMT6J3,DSTXS4,DA6LVU","item":"unlabeled standalone date mapped to grant_date by meaning (reader owner unknown / alternatives write date vs start-date mark); no relation rule on grant_date"},
 {"doc":"DSTXS4","item":"reader interpretation_complete=false only because of the unlabeled date"}],
"out_of_scope_exclusions_in_candidates":"delegated-matter text (source X1), recipient line (source X5), checkbox group (DEH5MH F9 empty option group), seals/notices, consistent with source exclusions",
"adapter_limitations":["extra.* IDs are in-scope occurrences outside contract patterns; calculator treatment not verified (format check only)","html_binding_mappings empty: HTML is one shared template with example values","element and relation facts share the same observation evidence (shared_evidence=true), not independent confirmations"],
"independence":{"reader_aligner":"Aligner read only frozen blind observations (reads/*.json), HTML template and skill references; no images, labels, keys, results or scores seen. Source/candidate readers were separate earlier jobs (not controlled here).",
 "html_vs_source":"HTML keys only used for canonical IDs/aliases; source readings define scope. Candidate mapping never used contract targets or values.",
 "contract_frozen":"contract derived from source observation + HTML analysis only; caveat: candidate observations had been read (not used for the contract) before the contract file was written, then contract was not changed afterwards"},
"format_check":"validate_inputs.py OK for contract and all 7 observed files"}
json.dump(p,open("preparation.json","w",encoding="utf-8"),ensure_ascii=False,indent=1)
