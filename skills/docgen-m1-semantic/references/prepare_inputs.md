# Prepare M1: staged observations, interpretations and alignment

External inputs are source images and generated HTML/assets, plus optional task instructions/real labels. All JSON files are internal artifacts created by the agent. This workflow does not add a Python VLM/API driver.

## Stage A — source observation
Use reader_prompt.md plus observation_format.md on all source pages. Save source_observation.json before HTML/candidate comparison. It contains literal labels, local blocks/entities/records, field locations and separately evidenced semantic interpretations. Preserve the original. For important source fields without resolved meaning/ownership, record partial preparation; do not silently exclude them.

Available FORM.md/fields.json can help later interpretation but are not visual truth. Record their provenance, discrepancies and any resulting loss of blind independence. Do not give them as an undisclosed answer key to an image reader.

## Stage B — HTML analysis and contract derivation
Apply html_analysis_prompt.md to the actual generated HTML and relevant assets/binding definitions. Save html_analysis.json with displayed context separate from code-declared keys. Analyze includes/macros/loops when accessible; unresolved dynamic values remain unresolved.

Apply alignment_prompt.md in source-contract mode to source_observation.json, task scope and HTML analysis. Save contract_derivation.json and contract.json. Required source roles survive missing HTML counterparts. HTML informs aliases and intended bindings, not source truth. Keep values/count/order/layout variable by default. Reuse the same source/task contract across candidates; version intentional task changes with reasons.

## Stage C — render and candidate observation
Render exact HTML/assets with available local/browser tools or reuse provenance-verified existing images. Save paths, page order, hashes and settings. Static analysis is not visibility evidence. Missing source/render tools or pages must be reported, not fabricated.

Use the SAME raw reader prompt on the candidate images in an independent context where supported. Do not give the source observations, contract/catalog, HTML, labels or scores to that read. Save candidate_observation.json before matching. If the agent already saw these inputs and a separate context is unavailable, record nonblind reading. Do not spawn agents without separate authorization.

## Stage D — alignment and calculator input
Now give the frozen source/candidate observations, contract and HTML analysis to alignment_prompt.md in comparison mode. Produce alignment.json with observation/evidence references, including missing/extra/ambiguous mappings. Then prepare observed.json and optional annotation.json following the mapping rules and spec.md. Do not modify raw observations to force a match.

Candidate-local record correspondence must be evidenced independently of tested values or desired scores. Unresolved correspondence makes completeness false. A role inferred from canonical field names alone is not evidence. When element and relation checks share evidence, report that rather than claiming independent confirmations.

Real labels are preferred. Explicit HTML field-value bindings can supply annotations with provenance html_declared; plain DOM text or copied image reads cannot. Preserve erroneous bindings and values. No usable labels => agreement not_run. Spatial checks additionally require blind actual-crop reads; DOM boxes are insufficient.

## Preparation report
Save preparation.json with:
- source/HTML/render paths and hashes, page coverage and renderer settings;
- raw observations, HTML analysis, contract/derivation and alignment artifact paths;
- scope decisions/exclusions, metadata use, unresolved source/candidate fields and relations;
- label provenance (training_labels/html_declared/none), reader context independence;
- status=ready/partial and reasons.

A material unresolved source scope, role distinction or adapter limitation prevents skill-level pass even if the normalized subset scores perfectly. Preserve all raw evidence and disclose unsupported relations. Never narrow scope or reassign owners just to increase a score.
