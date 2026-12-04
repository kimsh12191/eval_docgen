# Raw image observation format v1

This is an intermediate reader response, NOT calculator input. Use docgen-image-observation-v1 for source_observation.json and candidate_observation.json. No canonical source/task field IDs or score/verdict appear here.

## Required structure
- schema_version, document_id, document_role (source/candidate), page_count.
- inventory_complete: all pages/field candidates checked, not a claim that all values are readable.
- interpretation_complete: material roles/owners/record boundaries resolved.
- evidence: unique local id, page (1-based), bbox [left,top,right,bottom] in [0,1], literal text or geometric description, kind.
- blocks: local id, parent_id (or null), heading as observed (or null), evidence_ids.
- entities: local id, block_id, observation evidence_ids, interpretation with role (free text/null), status=resolved/unknown, basis_evidence_ids, alternatives and reason.
- record_groups: local id, block_id, literal headers, evidence_ids.
- records: local id, group_id, evidence_ids for logical boundaries; status=resolved/unknown. One record may span physical rows/pages.
- fields: local id, observation object, interpretation object as below.
- exclusions: evidence_ids and reason for excluded candidate regions/text.
- uncertainties: affected local IDs, reason and alternatives.

All evidence references must exist. IDs are local to this document and unique within their collection. Source E1 and candidate E1 do not imply correspondence. Never infer page/bbox from source positions. Evidence should distinguish the label, value/slot and grouping cues where they differ.

## Field observation vs interpretation
observation:
- label: literal visible field wording, or null if absent/illegible;
- block_id, record_id (null for singleton), label_evidence_ids, context_evidence_ids;
- state=filled/empty/unreadable; value=nonempty exact text/empty string/null;
- value_locations: one or more actual page/bbox locations of value or empty slot;
- value_evidence_ids;
- qualifiers: literal discriminating qualifiers/units, with evidence_ids;
- control: text/checkbox/signature/other; options for a checkbox group;
- selection: not_evaluated unless the user task requests state extraction.

interpretation:
- semantic_name: descriptive field meaning, not a canonical contract key;
- owner_id: local entity or record ID, or null;
- status=resolved/unknown, basis_evidence_ids, alternatives, reason.

A readable value may have unknown owner. Preserve the value while marking interpretation unknown. Multi-span observations may retain multiple locations; this does not automatically satisfy the calculator's single-box spatial mode.

## Complete illustrative response for a one-field fragment

```json
{
  "schema_version": "docgen-image-observation-v1",
  "document_id": "candidate-01",
  "document_role": "candidate",
  "page_count": 1,
  "inventory_complete": true,
  "interpretation_complete": true,
  "evidence": [
    {"id":"V1","page":1,"bbox":[0.1,0.1,0.4,0.15],"text":"신청인","kind":"heading"},
    {"id":"V2","page":1,"bbox":[0.1,0.2,0.2,0.25],"text":"성명","kind":"label"},
    {"id":"V3","page":1,"bbox":[0.21,0.2,0.4,0.25],"text":"김하나","kind":"value"},
    {"id":"V4","page":1,"bbox":[0.08,0.08,0.6,0.3],"text":"제목과 성명 필드가 하나의 구획 테두리 안에 있음","kind":"containment"}
  ],
  "blocks": [
    {"id":"B1","parent_id":null,"heading":"신청인","evidence_ids":["V1","V4"]}
  ],
  "entities": [
    {"id":"E1","block_id":"B1","evidence_ids":["V1","V4"],"interpretation":{"role":"신청인","status":"resolved","basis_evidence_ids":["V1","V4"],"alternatives":[],"reason":"구획 제목이 신청인"}}
  ],
  "record_groups": [],
  "records": [],
  "fields": [
    {
      "id":"F1",
      "observation":{
        "label":"성명","block_id":"B1","record_id":null,
        "label_evidence_ids":["V2"],"context_evidence_ids":["V1","V4"],
        "state":"filled","value":"김하나",
        "value_locations":[{"page":1,"bbox":[0.21,0.2,0.4,0.25]}],
        "value_evidence_ids":["V3"],"qualifiers":[],
        "control":"text","options":[],"selection":"not_evaluated"
      },
      "interpretation":{"semantic_name":"신청인 성명","owner_id":"E1","status":"resolved","basis_evidence_ids":["V1","V2","V4"],"alternatives":[],"reason":"성명이 신청인 구획에 포함됨"}
    }
  ],
  "exclusions": [],
  "uncertainties": []
}
```

Allowed evidence kinds include heading, label, value, empty_slot, table_header, merged_cell, containment, explicit_relation and unit. Exact label transcription and region scope matter more than the particular ID spelling. A geometric evidence description must identify a visible grouping, not merely repeat a proposed semantic role.
