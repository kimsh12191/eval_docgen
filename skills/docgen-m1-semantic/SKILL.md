---
name: docgen-m1-semantic
description: Evaluate M1 for government/bank KIE documents from source images and generated HTML. Extract grounded observations before semantic alignment, then check semantic elements, role/ownership relations and image-label agreement.
---

# M1 Semantic evaluation

Inputs: all source page images and generated HTML/assets; optional training labels and task scope. contract.json is an internal artifact, not required user input. The agent performs image/HTML analysis; Python scores normalized evidence. No automatic VLM/API driver is bundled.

## Workflow

1. Read [preparation procedure](references/prepare_inputs.md). Observe the SOURCE with [image reader prompt](references/reader_prompt.md), saving source_observation.json. Use local block/field/entity IDs, literal labels, grouping evidence and a separate interpretation. Do not start by filling canonical contract IDs.
2. Analyze HTML with [HTML analysis prompt](references/html_analysis_prompt.md), saving html_analysis.json. Keep code-declared meaning separate from displayed labels/context. Source-derived material fields cannot disappear from scope merely because HTML omits them.
3. Follow [alignment prompt](references/alignment_prompt.md) to derive source semantic scope and internal contract.json from frozen source observations plus HTML alias/binding evidence. Save contract_derivation.json. The source role structure is authoritative; candidate values/count/order/layout may change.
4. Render exact candidate HTML/assets or reuse provenance-verified renders of all pages. Observe the CANDIDATE with the same image reader prompt, saving candidate_observation.json. Reader inputs are images and neutral task scope only: do not expose source reads, expected IDs/targets, HTML values, labels or scores before the observation is frozen.
5. Apply the alignment prompt to the frozen observations and HTML analysis. Save alignment.json, then produce calculator inputs observed.json and optional annotation.json following [calculator spec](references/spec.md). Preserve source/candidate evidence IDs for every mapping. Do not resolve relation targets by copying expected targets or canonical field names.
6. Calculate:

       python <skill-dir>/scripts/semantic_calculator.py --contract contract.json --observed observed.json --annotation annotation.json --output m1.json

   Omit --annotation if genuine labels or explicit HTML bindings are unavailable. Spatial label tasks additionally require --annotation-mode box --box-reads and actual independent crop reads.
7. Return m1.json, preparation.json and artifact paths. Report semantic_elements, semantic_relations and image_label_agreement separately. required_structure is an alias of semantic_elements. Top score is label F1, not overall Semantic. All three checks must pass for calculator overall pass; unresolved material preparation/alignment also prevents a skill-level pass.

## Execution boundaries

Use source/image evidence for field roles, not generator keys as truth. HTML declarations are intended bindings, not proof of visibility. Forms metadata such as fields.json/FORM.md can aid analysis if available, but record its use and conflicts; it cannot replace image observation or become a hidden answer key.

Keep original observations immutable; new evidence-backed reads get a new version. Do not silently repair labels or narrow scope after scoring. Unknown ownership/coverage remains partial. Record context independence honestly; use a separate context only when available and authorized, and do not spawn agents without authorization.

Scope includes major data fields and discriminating roles/qualifiers. Checkbox selection, blank-state accuracy, spatial labels, arithmetic and full prose semantics are not universal requirements. The current calculator supports field presence and explicit role_of/belongs_to constraints, not general graph reasoning, automatic anonymous row alignment or arbitrary business rules.

The value-free --catalog-only output is a later alignment aid, not the blind image reader's input. Blind reading now emits raw observations, not calculator-ready canonical facts. Prompt behavior and real-image extraction validity remain unvalidated.

## Legacy mode

Only for exact source/input preservation use --expected instead of --contract, following [legacy spec](references/legacy_source_fidelity.md) and [legacy reader](references/legacy_reader_prompt.md). Historical results and M4/M5 eligibility gates are not automatically migrated.
