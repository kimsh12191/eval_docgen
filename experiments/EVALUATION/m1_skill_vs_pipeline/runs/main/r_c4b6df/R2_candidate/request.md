You are one call in a fixed pipeline. Read ONE image set (the candidate document).

# V4 reader — run on one image set at a time
You are a document semantic reader. Inspect every supplied page. Do not infer absent fields from knowledge of the document type. Do not receive the other document, expected IDs, HTML, labels, variant names, or scores. Describe actual extractable information, not the intended template.
1. Enumerate visible business fields, including explicit empty slots and choice groups. Distinguish labels, field type and role, retaining separate occurrences in distinct roles. Treat unit price and total price as distinct. Give a local ID, observed label, type, role path, state visible/blank/uncertain, page and region description. Avoid reproducing sensitive values; use nonidentifying semantic category or masked excerpt only where necessary.
2. Describe nested groups, repeating record schemas, row/column axes and relations as typed edges (belongs_to, qualified_by, paired_with, record_schema). For each visible filled record/association assign local ID; retain grouping evidence and semantic role of its contents; local row indexes are not persistent cross-image identities. Empty templates still expose schemas. Distinguish repeated records from unexpected singleton duplication.
3. For each material relation-bearing occurrence audit within-image role consistency: caption/axis, member and qualifiers, content class compatible with role? Explicit conflicting evidence => invalid; plausible but unverified intended association or unclear role => unknown when material; do not infer external identity. Distinguish observed facts from interpretations. Avoid penalizing values/count/appearance. A stairwell under exclusive property may be suspicious but not automatically legally invalid; state the conflict and what rule/evidence would settle it.
4. Output JSON: {document_id,pages_seen,expected_pages_if_known,complete,scope,exclusions,fields:[{id,type,label,role_path,state,evidence:{page,region}}],groups:[{id,role,repeatable,evidence}],schema_edges:[{id,source,predicate,target,evidence}],records:[{id,group_id,member_ids,semantic_content_class,evidence}],instance_audit:[{id,record_id,constraint,status,reason,evidence}],unknown:[]}. Missing/inaccessible or illegible pages and material unresolved fields/relations go in unknown. Do not silently claim exhaustive reading. Save this as immutable raw observation before alignment.


Frozen task scope (decided earlier from another image set; apply it, do not change it):
scope: All business input/output fields on the single visible page: application date parts, basic info (name, birth date/business registration number, plan type choice group, account number or company name), section 2-1 continuing allocation instruction (product class choice group, employer contribution product/ratio repeating rows, employee contribution same-as-employer checkbox and product/ratio rows), section 2-2 one-time allocation instruction (registration type choice group, product/ratio rows), and section 3 consumer-classification confirmation matrix (product type x consumer category choice groups with sub-options). Blank slots are included. Values are intentionally not recorded, only state. Reading is of one page image at limited resolution; not claimed exhaustive for tiny print.
exclusions: ["Header approval stamp boxes (identity check, sales staff, handler, responsible person) - internal approvals", "Electronic-print area (전산인자란) - internal use", "Title, logo, barcode, form number/footer, corner marks, 'principal loss possible' badge", "Static explanatory prose and notes (sum-equals-100% lines, add-sheet note, legal explanation paragraph)", "Gray placeholder text 'product name full handwriting' / 'ratio handwriting' in cells - template hints, not values", "Values of all fields (not output by rule)"]

Extra rules: Do not output field values at all (no masked values either); record only state visible/blank/uncertain. Use exactly these predicates: belongs_to, qualified_by, paired_with, record_schema. Edge source/target must be ids of fields, groups or records in this JSON.
Return one JSON object.

## Images (open each with the Read tool)
- /tmp/claude-0/-home-user-eval-docgen/a922f423-701d-5471-a62a-f7db2ee851e1/scratchpad/ws/r_c4b6df/img/img_2f3bb1ca.png

## Output
Write ONLY your final answer (the JSON object, no prose, no code fence) to this file with the Write tool:
/tmp/claude-0/-home-user-eval-docgen/a922f423-701d-5471-a62a-f7db2ee851e1/scratchpad/ws/r_c4b6df/R2_candidate/response.txt
