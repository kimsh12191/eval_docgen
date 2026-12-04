> **Historical specification only.** The default M1 is now [v4 field/relations](v4_spec.md). Do not invoke this old contract/annotation workflow unless explicitly reproducing historical results.

# M1 Semantic — training-data contract v1

M1 checks three separate aspects: semantic elements, semantic role/ownership relations, and image-label agreement. Matching labels do not prove that the generated document preserves the source's semantic roles. Source values, counts, order and layout may change. [Legacy source fidelity](legacy_source_fidelity.md) remains opt-in.

## Contract
The skill's external inputs are source images and generated HTML (plus optional real labels/task instructions). The agent derives contract.json internally following [preparation procedure](prepare_inputs.md). The calculator's --contract argument is an internal interface, not a required user-authored input. Source-visible major fields define required scope; HTML refines aliases/groups/bindings without removing fields absent from HTML. Freeze across the same source/task candidates. Save preparation.json and contract_derivation.json; unresolved material source scope prevents overall validation even if resolved-subset calculation passes.

See [example](contract.example.json). schema_version=docgen-training-contract-v1, input_id, nonempty fields required. Fields have id, meaning, kind (text/identifier/decimal/date/relation), optional required=false and evaluate_empty=false. No expected values. IDs allow at most one wildcard occupying a whole dot-separated segment: items.*.quantity. Wildcards identify candidate-local records. Rules must not overlap on actual IDs.

required=true requires an identified field, including a verified empty slot. Field presence and blank-state label accuracy are separate: evaluate_empty=true includes empty slots in image-label scoring, while the default excludes paired empty slots. Wildcard fields sharing the prefix before * form one record group. Required fields are instantiated for every record present in any scoped image OR label field in that group. If no record is found, a required group fails (unknown on incomplete coverage). Optional groups may have zero records.

No min/max counts, fixed values, arithmetic or ordering constraints are implemented. Missing a whole record in BOTH image and labels cannot be detected without a trusted count constraint. Relations may be explicit relation facts; their truth depends on independent visual reading.

Scope is field-based. Unrelated titles/footnotes are ignored, but new occurrences of scoped fields must be read. Do not hide scoped hallucinations as unrelated text. Empty slots are excluded by default; evaluate_empty opts in. If either image or label has a filled/unreadable value, the ID stays in scope, catching invented labels on empty slots. Checkbox presence/state is evaluated only through explicit task fields. Freeze scope/types before reading outputs.

## Image and label schema
The full-page reader now emits raw docgen-image-observation-v1, not the calculator schema below. Use [reader prompt](reader_prompt.md) and [observation format](observation_format.md) independently for source/candidate images, then [alignment prompt](alignment_prompt.md) to create alignment.json and normalized calculator inputs. Freeze literal observations before semantic matching. HTML is separately analyzed with [HTML prompt](html_analysis_prompt.md). Do not feed the expected-ID catalog to the blind full-page reader. Record evidence references, uncertain mappings and adapter limitations; partial preparation cannot become a skill-level pass merely because the normalized subset passes.

Real training labels are preferred. Explicit HTML-declared bindings may supply candidate annotations with provenance html_declared in preparation.json; plain DOM text and values copied from the image read are not independent labels. HTML-declared agreement validates bindings against the render, not an absent training-label export. No usable labels/bindings => not_run.

Reuse schema_version=docgen-semantic-v1, input_id, document_id, complete, facts. Image reads require page_count; readable facts require page/bbox/evidence. Labels require location only in box mode. Facts have id, state=filled/empty/unreadable and value=nonempty string/empty string/null. Page starts at 1, bbox is [left,top,right,bottom] normalized to [0,1].

Records are candidate-local; every distinct occurrence has its own ID, including duplicate values. Establish image/label identity independently of tested values. Do not optimize matching to maximize scores or silently deduplicate. Unresolved alignment means complete=false. The calculator compares supplied IDs; automatic anonymous record alignment is not implemented.

## Source-derived relations and independent evidence
Contract relations is a list of rules, each with unique id, field (exactly one contract field pattern), predicate=role_of/belongs_to, target (structural role/owner ID or pattern), and neutral meaning. The source analysis establishes these constraints with evidence; HTML cannot erase them. For example supplier.name has role_of target=supplier, and items.*.quantity has belongs_to target=items.*. These are role/ownership constraints, not fixed original values. Each rule requires at least one candidate occurrence; omit rules for genuinely optional groups unless their presence is intended. For each visible field occurrence the relation is checked independently. All material role/ownership distinctions must be covered or preparation remains partial.

observed.json may carry `absent`: a list of {id, evidence} for concrete required IDs the adapter searched for and verified as not shown while the overall inventory remains incomplete. These count as missing (elements), missing_field (relations) and extra_annotation (labels) instead of unknown. An absent ID cannot also be a fact. Field identity follows the intended binding (label key / HTML declaration); relation targets follow only the visible role evidence (alignment_prompt §B-1).

observed.json has relations_complete (boolean) and relations list. Each read has rule_id, concrete field_id, state=observed/unreadable, target (actual structural ID/null), and for observed states page/bbox/evidence. Target may differ from expected: preserve the actual observed role. Each rule/field pair must be unique. These fields are produced by alignment after the raw image observation is frozen; the expected-ID catalog is not an image-reader input. A canonical fact ID, label value or DOM marker alone does not prove ownership. Role/grouping evidence references must survive the adapter; unclear relationships stay unknown. Shared element/relation evidence must not be presented as independent confirmation. Candidate record IDs are independently established; no automatic alignment or graph extraction occurs.

If rules or independent relation reads are absent, relation evaluation is not_run and overall consistency cannot pass. Supplied closed empty reads produce missing_relation failures; incomplete reads produce unknowns. An unreadable/missing image field cannot be rescued by relation evidence. Wrong target is wrong_role_or_binding. Unknown/partial image or relation coverage => null relation score. Otherwise relation score=correct checked relations / total checked relations. Known missing fields/relations count as failures. Unknown checks remain in the denominator of diagnostics rather than silently passing. This is scoped deterministic role/owner comparison, not a general semantic entailment model.

## Results and formulas
semantic_elements reports required-ID correct/missing/unknown and consistency pass/fail/unknown. A verified empty slot is present, not missing. required_structure remains an identical compatibility alias. Missing in complete coverage is failure; unreadable/absent in incomplete coverage is unknown.

semantic_relations reports per_relation evidence, expected/observed targets, correct count, failures, unknowns and relation_accuracy. It compares source-derived relation constraints against independent candidate image reads, separately from labels.

image_label_agreement: I=scoped image facts, A=scoped labels, T=IDs whose states and typed values agree (plus spatial checks if requested).
P=T/|A|, R=T/|I|, F1=2T/(|I|+|A|).
Wrong values/bindings count as FP and FN; missing/extra labels are penalized. Empty inventories on both sides => not_applicable, null score. Unknown/incomplete inventory => null P/R/F1. Known failures remain visible. No labels => not_run.

Top score remains explicitly scoped to image_label_agreement F1, not an overall Semantic number. Report all three checks; element/relation failures may coexist with label F1=1. Overall consistency passes only if ALL THREE checks pass. No labels or missing relation evaluation => overall unknown unless a known failure already exists. Any partial check makes final score null. Do not average checks. validated=false; automatic_approval=false. Preparation-level unresolved source scope also prevents a skill-level pass.

Existing normalization is reused: NFC/whitespace text, trim-exact identifiers/relations, strict Decimal, supported numeric/Korean dates. No paraphrase inference, spelling repair or unit conversion. Mismatch alone does not distinguish value corruption from incorrect binding.

Box mode is opt-in: same page, provisional IoU>=0.5 and an independent transcription of the exact annotated crop must agree. Missing crop evidence is unknown. Spatial threshold and multi-span locations remain unvalidated.

## Execution
    python <skill-dir>/scripts/semantic_calculator.py --contract contract.json --catalog-only --output catalog.json
    python <skill-dir>/scripts/semantic_calculator.py --contract contract.json --observed observed.json --annotation annotation.json --output m1.json

--contract and --expected are mutually exclusive. API: training_semantic.score_training()/contract_catalog(). Output calculator_version=docgen-training-semantic-v3 (v3 adds optional observed `absent`), evaluation_mode=training_data. Contract/fact container versions stay unchanged for additive fields; old contracts can still calculate elements/labels but cannot yield overall pass without relations. Old source-fidelity score()/catalog() remain unchanged for reproduction. Historical results and M4/M5 gates are not automatically migrated.
