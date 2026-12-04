# M3 v4 role-anchored global A/B — active research specification

Engine metric: M3_global_ab_v4_candidate. The calculator is the unchanged research engine, now bundled in scripts/m3_global_ab.cjs. Scope is single matched page/selected regions; no document aggregation. See [research README](../../../experiments/EVALUATION/m3_gpt_v4/README.md) for background, formulas, pilot and limits.

Input JSON:
```json
{"docs":{"ref":{"width":1000,"height":1400,"scope":"page1_business","complete_scope":true,"regions":[{"role":"applicant","bbox":[50,100,900,300],"evidence":"Applicant heading"}]},"cand":{"width":1000,"height":1400,"scope":"page1_business","complete_scope":true,"regions":[{"role":"applicant","bbox":[50,120,900,320],"evidence":"Applicant heading"}]}},"cases":[{"id":"page1","reference":"ref","candidate":"cand"}]}
```
Role IDs are frozen only after independent reads. Bboxes are original pixel xyxy, nondegenerate and within page. Use identical scope IDs only for mutually comparable page scopes; complete_scope means the declared scope was completely read, not necessarily whole document. Preserve unknown roles as null, separate evidence/provenance and complete inventory, not fabricated entries. The engine validates scope and bbox, rejects missing/extra/duplicate/unknown role or incomplete scope for main scores. Invalid input => error. See reader reference.

For matched role i, normalize bbox by W/H, A=mean(IoU_i), report worst and mean 4-edge absolute error. For each unordered matched role pair i,j, d=c_j-c_i; B=mean(1-min(1,L_inf(d_ref-d_cand))). Order diagnostic uses signs with +/- .02 normalized axis tie margin; report comparable count, reversals, margin transitions and edge alignment, worst score. Geometry-independent role match is mandatory. All-pair mean can dilute local order errors. B with one role N/A; empty complete scope N/A; incomplete scope main null, conditional matched scores separate. Untyped occupancy is diagnostic, not old typed occupancy score. No A/B averaging or thresholds.

Use Node 18+ scripts/m3_global_ab.cjs input.json output.json. Multi-page/reflow, automatic M1 role integration, independent reader repeatability, aggregation, margin calibration and downstream utility are pending. M4 candidate distance comparison is separate and unvalidated.
