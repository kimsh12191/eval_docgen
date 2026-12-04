# Small semantic defects, score resolution and measurement noise (2026-12-04)

## Problem
A high preservation F1 does not guarantee semantic validity. Small true effects can be smaller than the variability of independent VLM observation/equivalence decisions. This is distinct from graph-order sensitivity: the 420 order tests held observations fixed and cannot estimate visual reader noise.

## Analytic sensitivity (not independent VLM experiment)
For N reference field slots, k missing and no extra, A=2(N-k)/(2N-k). For E reference edges, k edge substitutions with equal edge count, B_schema=1-k/E (assuming the affected edges are distinct and the rest preserved). B-instance with k invalid checks among E complete checks has the same linear form. This assumes exact confirmed counts. Missing fields and induced edge errors may overlap; do not add A and B defect counts into a unique count without deduplication.

| Reference units | A, 1 omission | A, 2 omissions | B-schema, 1 substituted edge | B-schema, 2 substituted edges |
|---:|---:|---:|---:|---:|
| 20 | 0.974359 | 0.947368 | 0.950000 | 0.900000 |
| 41 | 0.987654 | 0.975000 | 0.975610 | 0.951220 |
| 50 | 0.989899 | 0.979592 | 0.980000 | 0.960000 |
| 100 | 0.994975 | 0.989899 | 0.990000 | 0.980000 |
| 200 | 0.997494 | 0.994975 | 0.995000 | 0.990000 |

Existing actual field-deletion ladder (general building register, 41 scoped fields) gave 1/0.987654/0.975/0.948718 for 0/1/2/4 omitted fields. These were post-hoc paired direct reads, not independent repeats. The payroll ladder had 10 scoped checks and B_instance 1/0.8/0.6/0.4 for 0/2/4/6 known errors. They establish formula sensitivity conditional on detection, not a measured noise floor.

## Adopt now
Keep F1 and component denominators, confirmed defect lists, and existing pass/fail/unknown status. High F1 cannot cancel a confirmed defect. Reinspect all suspected discrepancies with visual evidence, search full images for moved/synonymous missing items, and check duplicate mapping/roles; verify matched samples even on near-perfect results. Prefer independent blind reads; if unavailable disclose targeted paired reread. Material disagreements unresolved after verification => unknown/null, not a pass or a guessed penalty. No weighting, nonlinear score transform, fixed score threshold or automatic rejection gate added. Pass/fail is evidence-backed evaluation status, not production approval.

## Next experiment: isolate measurement noise
Use real form families, including dense tables and repeated identical fields. For each source create normal variants (value/layout/repeated records), one and two controlled missing fields, and one and two distinct role/edge substitutions; match graph size and defect location. Hold out entire form families; balance defect types and difficulty. Keep mutation manifest hidden from reader and aligner. Independent fresh reads with fixed model/version/prompt/decoding settings and randomized candidate IDs/order; begin with 5 repetitions per pair, increase based on precision. Repeated reads are nested within document, not independent document samples. Gold field/edge lists and defect labels require separate adjudication. Test both independent VLM reads and the new targeted review protocol, measure costs.

Report per size stratum: distribution of normal score losses, within-pair repeat SD and quantiles, paired normal-minus-defect score differences with document-cluster bootstrap CIs, exact defect detection precision/recall, false alarms on normal variants, unknown rate, false-pass rate and coverage. Estimate a noise floor from normal repeats/normal variants and detection probability for one/two defects rather than assuming 1–2% noise. Rank differences that are not resolved by uncertainty should be treated as indistinguishable. Compare F1 with evidence-backed defect presence/count; optionally assess per-critical-field or per-role reporting if business criticality is defined in advance, not arbitrary weighting. Do not change official scalar based only on analytic sensitivity. More repeats cannot fix systematic reader hallucination; independent adjudication remains necessary.

## Status
Analytic calculation and existing ladder review completed. Independent repeatability experiment NOT executed: no independent VLM inference endpoint available in this session. Official alignment/verification protocol updated; no change to formulas or metric ID. GitHub source updated only; installed copies need refresh separately.

## Related work checked after small-defect question
- Opitz & Frank, [Better Smatch = Better Parser?](https://aclanthology.org/2022.eval4nlp-1.4/), Eval4NLP 2022: human evaluation finds structurally small yet meaning-distorting errors despite high Smatch. Direct motivation for separating overlap from acceptability, not a calibrated document noise estimate.
- Groschwitz et al., [GrAPES](https://aclanthology.org/2023.emnlp-main.662/), EMNLP 2023, §4.2: category-specific checks, relevant subgraphs, exact match/edge recall, prerequisites and sanity controls rather than solely global Smatch. Reuse document-specific error slices (missing field, role attachment, qualifier, repeated records) and report conditional relation detection given endpoint detection separately from end-to-end detection.
- Opitz et al., [BAMBOO](https://aclanthology.org/2021.tacl-1.85/), TACL 2021: meaning-preserving versus meaning-changing graph stress tests. Reuse paired controls and small mutations at multiple graph sizes; benchmark discrimination, not just average F1.
- Opitz, [SMATCH++](https://aclanthology.org/2023.findings-eacl.118/), EACL Findings 2023: standardized alignment and fine-grained semantic aspects.
- Cho et al., [DSG](https://arxiv.org/html/2310.18235), ICLR 2024, §3: atomic unique questions and dependency DAG to avoid inconsistent VQA answers. Candidate experiment: after frozen independent reads, verify specific disputed semantic propositions against actual image evidence, including positive and negative questions plus matched controls. Source-derived questions can cause confirmation bias; compare blinded and targeted versions. Missing endpoint makes a dependent relation unavailable for isolated diagnostic, but does not erase its end-to-end error. Do not use original field value as expected answer.
- [REMATCH/RARE](https://aclanthology.org/2024.findings-naacl.64/), NAACL Findings 2024: randomized graph edge rewiring benchmark; reuse controlled relation mutations.

Recommended dataset-level complementary statistic: strict semantic preservation rate = proportion of fully adjudicated pairs with no confirmed material semantic defect, with unknown coverage reported separately (all-pair lower/upper bounds when unresolved). Not a new M1 scalar; existing per-document pass/fail/unknown already supports it. For near-perfect normal/defect pairs, report pairwise ranking accuracy (ties separately), one-/two-defect recall, normal false-positive rate, and uncertainty stratified by graph size. A monotone rescaling of F1 cannot fix overlap in noisy rankings. No empirical results for these new checks yet; the cited works do not establish M1's VLM noise floor. 

## Follow-up 2026-12-05 KST
[Atomic pilot](../atomic_verification/TECHNICAL_REPORT.md): 12 actual images inspected, 10 candidates, 72 targeted propositions. Matches prior scoped v4 decisions, no incremental performance established. Adopted question/dependency/evidence logging for targeted review, not another score. Independent VLM noise experiment remains not run.
