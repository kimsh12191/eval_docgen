# M5 v2: semantic component layout diversity (experimental)

## Scope / decision
The user example contains variations of the same landlord fields (vertical, header/value rows, inline, 2×2, wide address), changes to signature placement, and landlord/tenant side-by-side vs stacked blocks. It is a montage of separate patterns, not one page. The earlier physical-only M5 cannot detect semantic field permutations in identical grids or swaps of equal-sized blocks. Retain it for historical comparison, not as a substitute for v2. M4 and M6 remain unchanged. Four separate axes; no weighted scalar, no calibrated thresholds, no automatic approval.

## Input
The CLI accepts a JSON object with family_id, mode, schema, contracts and candidates. See the [fixture experiment](../experiments/m5_component_20261202/README.md). Use a frozen trusted schema mapping component types to required and optional semantic anchor IDs; contracts maps each known input_id to exact instance-ID → type inventory. Candidate fields: id, input_id, complete (bool), page_count (positive int), components (list of {id,type,page,bbox,anchors}), audit {fields,values,annotation,render,evidence}, damage (audited object; {} only after audit). Example:
```json
{"family_id":"lease","mode":"fixed_input",
 "schema":{"landlord":{"required":["role","address.value"],"optional":["address.label"]}},
 "contracts":{"lease_001":{"landlord:1":"landlord"}},
 "candidates":[{"id":"v1","input_id":"lease_001","complete":true,"page_count":1,
 "components":[{"id":"landlord:1","type":"landlord","page":1,"bbox":[5,10,45,30],
 "anchors":{"role":[5,10,10,30],"address.label":[10,10,25,30],"address.value":[25,10,45,30]}}],
 "audit":{"fields":"pass","values":"pass","annotation":"pass","render":"pass","evidence":"independent adjudicated fixture audit"},"damage":{}}]}
```
This minimal example has one candidate, so diversity is insufficient. Real lease schema must require every core field. Anchor bbox is the visible field slot, not glyph extent; implicit label omission permitted only when schema and independent semantic audit support it. Signature required for signed variants. A component is a semantic subform/role, not any visual rectangle. Use stable instance IDs from frozen input, not location-based renaming or score-maximizing matching. Repeated indistinguishable instances with ambiguous mapping are incomplete reads. No HTML executed by evaluator. Do not infer missing visible anchors from HTML or expected values.
fixed_input requires exactly one input_id. family_count is a separate explicitly authorized experiment for differing trusted inputs of the same schema; only a matching contract can admit a changed count. Never reward omitted required instances as count diversity. No audit proof is synthesized by the calculator.

## Distance (0 identical, 1 maximal)
- Inventory: 1 - sum typewise minimum counts / sum typewise maximum counts.
- Local Pattern: map common instance IDs and types. Independently normalize each anchor bbox within its component (both axes). Per component, mean 1-IoU of matched semantic anchor boxes over the union of anchor IDs. An optional anchor observed only on one side gets distance 1. Average over common components. This includes changes to relative geometry, labels and positions, not just permutations.
- Placement: mean 1-IoU of corresponding component page-relative boxes, or 1 for a corresponding component on a different page. This responds to position and size. No page matching by score.
- Relation: compare directional relation for each unordered pair of common instance IDs in a stable ID order. If pages differ, compare page ordering; same page: normalized axis projection overlap >=0.5 of smaller extent distinguishes same row/column; both axes overlap => overlap; otherwise diagonal. Mean 0/1 mismatch. Less than two common instances => N/A. Threshold 0.5 is a provisional explicit convention, not calibrated.
Missing instances are handled by inventory, not a fabricated local or placement penalty. No common instances => local/placement N/A. These distances are not guaranteed metric axioms and may correlate; no average across axes. For an incomplete read, raw pair distances are null. Raw pair() is diagnostic; summarize() enforces group/contract and eligibility.

## Aggregation and gate
Explicit audit failure or confirmed damage => rejected. Missing or contradictory audit, incomplete read, unknown/missing required anchor or inventory inconsistent with the frozen contract => unverified. All four supplied passes, evidence, exact contract and audited empty damage required for eligible. Audit is an externally supplied assertion, not authenticated by this script; current U2 M1/M2/M7 gates have known flaws. Only eligible pairs participate. Report mean pairwise, mean nearest-neighbor, exact-zero nearest fraction (<=1e-12) per axis only if full pair matrix available. Partial applicability gets conditional mean and coverage, no invented full score. Exact equivalence is not image identity or near-duplicate rate. Report valid_yield separately. Compare sets at equal sizes and same input/approved experiment policy. Unverified attachment montage never counted as eligible.
CLI:
```bash
python skills/docgen-eval/scripts/m5_component_diversity.py --input candidates.json --output m5_component.json
python -m unittest discover -s tests -p test_m5_component.py -v
```
Standalone experimental v2; score7.py legacy peer path unchanged. Reader instructions: [m5_component_reader_prompt.md](../skills/docgen-eval/references/m5_component_reader_prompt.md). 
