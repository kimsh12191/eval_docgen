# GPT follow-up on U2 (2026-12-02)

Reviewed exp-a/unified-v1-review at 1817a690b9c6b4c03de32373c4a39045a490c03a. No production formula change. These are static code counterexamples, not new VLM experimental results. Local clone failed because DNS is unavailable; run the invariant probes in Claude Code/internal network.

## Summary
U2 advances preregistration, held-out confirmation, full/box reads, M7 and honest M4 failure. Changed cases 30/39, unchanged 172/178, four source forms; aggregate 202/217 is not sensitivity. M3 separately detects 13/13 eligible clipped slots. Keep M7, fixed reference, external-render/no-browser workflow and archive history.

## P0: false-pass risks

| ID | Code | Counterexample/current behavior | Required invariant |
|---|---|---|---|
| G1 | fkey / classify_value / box_class | 12.34 vs 1234, -100 vs 100 become equivalent. 10000 vs 10001 is near and counted correct in M2. | Type-aware normalization; preserve sign, decimal, significant zeros, units. CER diagnostic only. |
| G2 | relation | Missing/unreadable fields excluded; 1 correct of 2 expected can score 1.0. Unexpected value in empty reference slot ignored. | Fixed expected denominator, explicit unknown bounds, empty states checked; conditional score diagnostic only. |
| G3 | reconcile | Value-based row alignment can hide value swaps; composite splitting inserts missing fields using expected values and can set complete=true. | Align on independent row keys or labels, never scored values. Preserve raw reads; unresolved merges unknown. |
| G4 | annotation | Unread boxes excluded; 1 of 2 read correctly can score 1.0. ok_unverified counted good; value mismatch with overlapping bbox passes via OR. | Visibility, semantic identity, coverage separately. Require both visibility and verified semantics for approval. |
| G5 | robustness | Missing stress ID excluded from intersection; unread box not in failed set. A disappeared field may yield survival 1.0. | Fixed expected stress universe; missing=fail, unread=unknown. Distinguish baseline quality and conditional survival. |
| G6 | diversity / score7 | Missing M7 bypasses gate; no manifests still emit score; M2 checks binding only, so altered values pass. | Missing manifests or strict M2/M7 evidence means no selection score. Diagnostic distance may be separate. |
| G7 | document_structure / layout_distance | Missing regions can leave M6 at 1.0 on remaining regions; page_moves omitted from main M5. | Explicit region coverage for reproduction; page/column structure distinct from geometry. |

Run `python experiments/gpt_u2_followup/probes.py` from repo root. These desired-invariant probes are expected to fail on current U2; they are not part of the historical passing suite. Fix G1–G6 before automatic selection and G7 before structural ranking.

## M4: redefine
Separate semantic table validity (header path, independent row key, value binding) and physical topology fidelity (optional for reproduction). Do not force a VLM to transcribe all blank cells. Semantic score requires independently read populated cells and trusted expected relations. Physical geometry may use deterministic lines/DOM diagnostics, validated on ruled and borderless tables. Keep M4 unvalidated until held-out results.

## M5: set-level coverage
Keep pair distance components as diagnostics; do not optimize an arbitrary maximum. After strict eligibility, calibrate layout representation, cluster coverage, duplicate rate and nearest neighbor distance against real layout strata. Freeze thresholds on development forms; use independent held-out human pair comparisons including moderate differences. Retain the KIE A/C/B experiment.

## Next sequence
1. Execute invariant probes; fix G1–G6; preserve raw and reconciled outputs.
2. Baseline skill contract remains original image, generated HTML and generated image. Trusted render manifest is additional input for M7/manifest-coordinate M5; stress renders for M3. No Chromium; static HTML cannot recover trustworthy geometry.
3. Semantic M4 pilot and repeated reads per reader family; held-out natural outputs with independent human error annotations.
4. Compare generators and evaluate KIE benefit through equal-size A/C/B.

No changes to archived U2 results. The calculator is not yet safe as an automatic approval gate.
