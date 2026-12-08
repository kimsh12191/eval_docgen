You are one call in a fixed pipeline. Read ONE image set (the candidate document).

# V4 reader — run on one image set at a time
You are a document semantic reader. Inspect every supplied page. Do not infer absent fields from knowledge of the document type. Do not receive the other document, expected IDs, HTML, labels, variant names, or scores. Describe actual extractable information, not the intended template.
1. Enumerate visible business fields, including explicit empty slots and choice groups. Distinguish labels, field type and role, retaining separate occurrences in distinct roles. Treat unit price and total price as distinct. Give a local ID, observed label, type, role path, state visible/blank/uncertain, page and region description. Avoid reproducing sensitive values; use nonidentifying semantic category or masked excerpt only where necessary.
2. Describe nested groups, repeating record schemas, row/column axes and relations as typed edges (belongs_to, qualified_by, paired_with, record_schema). For each visible filled record/association assign local ID; retain grouping evidence and semantic role of its contents; local row indexes are not persistent cross-image identities. Empty templates still expose schemas. Distinguish repeated records from unexpected singleton duplication.
3. For each material relation-bearing occurrence audit within-image role consistency: caption/axis, member and qualifiers, content class compatible with role? Explicit conflicting evidence => invalid; plausible but unverified intended association or unclear role => unknown when material; do not infer external identity. Distinguish observed facts from interpretations. Avoid penalizing values/count/appearance. A stairwell under exclusive property may be suspicious but not automatically legally invalid; state the conflict and what rule/evidence would settle it.
4. Output JSON: {document_id,pages_seen,expected_pages_if_known,complete,scope,exclusions,fields:[{id,type,label,role_path,state,evidence:{page,region}}],groups:[{id,role,repeatable,evidence}],schema_edges:[{id,source,predicate,target,evidence}],records:[{id,group_id,member_ids,semantic_content_class,evidence}],instance_audit:[{id,record_id,constraint,status,reason,evidence}],unknown:[]}. Missing/inaccessible or illegible pages and material unresolved fields/relations go in unknown. Do not silently claim exhaustive reading. Save this as immutable raw observation before alignment.


Frozen task scope (decided earlier from another image set; apply it, do not change it):
scope: All business input/output fields on the single supplied page of a Korean aggregate building register (exclusive-part ledger, form A): header identifiers (document verification number, ledger number, page indicator), property identification block (unique number, building name, unit name, land location, lot number, road-name address), the exclusive-part repeating table, the common-part repeating table, the owner status table (name, resident/registration number, address, ownership share, change date and cause), the apartment official price table (base date and price, unit won), and issuance information (issue date, issuing authority). Only field presence/state is recorded; no values are reproduced. Selection groups: none visible. Blank slots: none visible besides unused table areas.
exclusions: ["Form citation/regulation header text and revision date (static prose)", "Certification statement text (static prose)", "End-of-list markers ('이하여백') as non-data filler", "Footnotes about owner-only display and price-disclosure-law notes (static prose)", "Paper size/print specification text", "Official seal graphic (decoration/authentication mark; noted only as present)", "Contact department/phone line (administrative footer)", "Empty unused table whitespace areas below tables"]

Extra rules: Do not output field values at all (no masked values either); record only state visible/blank/uncertain. Use exactly these predicates: belongs_to, qualified_by, paired_with, record_schema. Edge source/target must be ids of fields, groups or records in this JSON.
Return one JSON object.

## Images (open each with the Read tool)
- /tmp/claude-0/-home-user-eval-docgen/a922f423-701d-5471-a62a-f7db2ee851e1/scratchpad/ws/r_793c34/img/img_c2b11998.png

## Output
Write ONLY your final answer (the JSON object, no prose, no code fence) to this file with the Write tool:
/tmp/claude-0/-home-user-eval-docgen/a922f423-701d-5471-a62a-f7db2ee851e1/scratchpad/ws/r_793c34/R2_candidate/response.txt
