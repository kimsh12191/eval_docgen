# M1 Semantic — canonical fact comparator v1

New five-metric taxonomy, not old M1. Standalone experimental calculator. No HTML execution or model API calls. Standard library only.

## Scope and inputs
Freeze the evaluated information units once from an adjudicated original or trusted injected input. Scope includes facts required for the target KIE task, blank fields, repeating entity occurrences and material logical relations. Do not count presentation-only headers or decorative repetitions as new facts. A whole document semantic claim is not supported unless the scope includes all its meaningful content.

```json
{
  "schema_version": "docgen-semantic-v1",
  "input_id": "invoice-01",
  "facts": [
    {"id":"item.r1.quantity","meaning":"quantity of independently identified item r1","kind":"decimal","state":"filled","value":"1.25"},
    {"id":"item.r1.currency","meaning":"currency governing item r1","kind":"identifier","state":"filled","value":"USD"}
  ]
}
```
Expected: immutable input_id, unique opaque semantic fact ID, meaning (no expected value), kind, state and raw value. IDs encode logical owner, field and occurrence, not page/row position. Explicit cross-entity relations and meaning-bearing ordering may be encoded as additional facts using kind relation. This is equality of already identified facts, not general graph isomorphism or automatic semantic extraction. Establish stable record identity independently of the field being tested; when ambiguous, mark incomplete/unreadable. Multiple truly distinct occurrences need distinct IDs, including identical values. Repeated display of one logical fact is not automatically another fact. Contradictory repetitions must not be silently deduplicated. V1 does not solve anonymous record alignment or multi-span annotation. No expected-value matching or legacy reconcile.
Observed: independently read all actual rendered pages. Catalog exposes IDs, kinds, meanings, not values. New facts use extra: IDs. State filled requires nonempty raw string, empty requires exactly "", unreadable requires null. Missing in complete read is missing; missing in incomplete read unknown. complete means inventory coverage, not confidence in every value. Each readable observed fact includes page (1-based), normalized bbox [0,1] and nonempty visual evidence string. Empty visible slot has evidence and bbox. Unreadable fact may omit location. input_id/document_id identify the exact render. The calculator checks IDs and structure, not authenticity of evidence.
```json
{
  "schema_version":"docgen-semantic-v1",
  "input_id":"invoice-01",
  "document_id":"candidate-01",
  "complete":true,
  "page_count":1,
  "facts":[
    {"id":"item.r1.quantity","state":"filled","value":"1.250","page":1,"bbox":[0.1,0.2,0.3,0.25],"evidence":"quantity in the first identified item block"},
    {"id":"item.r1.currency","state":"filled","value":"USD","page":1,"bbox":[0.35,0.2,0.5,0.25],"evidence":"currency printed for that item"}
  ]
}
```

## Equality policy
Type fixed by Expected: text (NFC, trim and collapse whitespace, case preserved); identifier/relation (NFC, trim, otherwise exact); decimal (strict signed digits, optional valid comma grouping, decimal fraction, exact Decimal arithmetic; no float, no CER allowance); date (explicit year-month-day, valid calendar date, supported numeric separators or Korean notation). Units/currency/sign conventions need explicit schema facts, not inferred from normalization. No fuzzy equivalence, translation, unit conversion, general prose entailment, automatic synonyms, or unsupported format repairs. Meaning aliases are handled by the independently adjudicated identity catalog. If a format policy is unsuitable, explicitly revise and version the reference before evaluation. A mismatched value on a stable identity is wrong_value_or_binding; the calculator cannot establish whether OCR/value corruption or semantic attribution caused it.

## Score
Let E and O be unique logical fact inventories, T the number of IDs whose state and typed value match.
Content Fidelity: P=T/|O| (undefined if empty), R=T/|E|, F1=2T/(|E|+|O|). Wrong value counts one false positive and one false negative; missing and extra are both penalized. Empty expected inventory invalid.
Training Integrity: add annotation inventory A. T counts only facts simultaneously correct in E,O,A (and location/crop if box mode). P denominator |O union A|, R denominator |E|; F1=2T/(|E|+|O union A|). The union penalizes extra IDs in either inventory but does not double count the same ID. All expected facts, including blanks, are within annotation scope in v1. Choose a narrower frozen reference for tasks with explicitly smaller annotation scope. Do not use one output score across incompatible scopes.
Unknowns/incomplete inventory => score null; report confirmed_recall and observed_f1_diagnostic (not a precision bound), known failures and per_fact. consistency is fail if any confirmed error; unknown if otherwise partial; pass only if complete/no errors. A pass is conditional on supplied reads; validated=false and automatic_approval=false always.
Without annotations, training_integrity not_run and top score_scope=content_fidelity. With annotation, top score_scope=training_integrity. Compare same scopes. 

## Annotation input
Same semantic schema and input_id/document_id as Observed. complete and facts required. Use exact IDs and state/value. Explicit --annotation-mode value for KIE JSON (default); box for spatial annotation. In value mode, no location assertion is made. In box mode every readable annotation has page/bbox, page_count matches Observed; need independent reads of each actual annotated crop, supplied as box_reads with matching page/bbox and evidence. All correct requires semantic/value equality, same page, provisional observed/annotation IoU >=0.5 AND correct crop contents. Missing/unreadable required crop is unknown, not pass. IoU threshold is provisional, may be noisy; one rectangular location per fact only. Crop readers must not see expected or annotated value. Completeness determined by coverage of required crops. Crop equality cannot by itself prove correct semantic binding. No automatic training approval.

## Commands
Replace <skill-dir> with the directory containing SKILL.md. The reference and candidate JSON paths are relative to your working directory.
```bash
python <skill-dir>/scripts/semantic_calculator.py --expected expected.json --catalog-only --output catalog.json
python <skill-dir>/scripts/semantic_calculator.py --expected expected.json --observed observed.json --output m1.json
python <skill-dir>/scripts/semantic_calculator.py --expected expected.json --observed observed.json --annotation annotation.json --annotation-mode box --box-reads box_reads.json --output m1.json
 # Repository-root regression test (optional): python -m unittest discover -s tests -p test_m1_semantic.py -v
```
See [legacy reader prompt](legacy_reader_prompt.md). Existing schema.py/metrics7.py/score7.py untouched. New score5 integration and actual reader validity pending. 29 unit tests including CLI passed locally; no real-document/VLM validation claimed.
