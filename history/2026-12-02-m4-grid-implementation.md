# 2026-12-02 — M4 simple grid / GriTS-Top implementation

- Model: GPT.
- Base: exp-a/u2-gpt-followup @ 17978d1b9ef364b1cff50d4a86e8b9a3028e6e31.
- Status: calculator implemented, 14 synthetic tests executed locally (all pass); Reader and real-image validation not run.

## Observation / hypothesis
Per [agreed architecture](2026-12-02-structure-metrics-decision.md), M4 is local physical structure fidelity. U2 cell semantics and coordinate transcription were noisy. Ask VLM only for an anonymous rectangular cell-label grid; compute GriTS-Top deterministically. Cell labels need not match; each merged cell is a repeated rectangular label. Table correspondence is separate and must be supported by independent evidence.

## Experiment and result
Implemented [calculator](../skills/docgen-eval/scripts/m4_grid.py), [prompt](../skills/docgen-eval/references/m4_reader_prompt.md), [tests](../skills/docgen-eval/scripts/test_m4_grid.py) and [protocol](../docs/m4_grid.md). Port follows Microsoft MIT upstream blob c9d48280e8d19c422ca3f04f77e3b2dc2d7d6bf9. No Chromium/dependencies. Local command python -m unittest -v test_m4_grid in isolated directory; Ran 14 tests in 0.002s, OK. Local file git hashes match committed calculator bdbcd10fb44f753ff3a3b55ff45b45c644a0980a and tests 9a6a1cd4ea295c5eaac831bd602839c320341df5. Examples: rename 1; row deletion 0.8571; column deletion 0.8; horizontal merge split 0.7778; vertical split 0.75; unknown aggregate null. No image-read result claimed. No arbitrary upstream parity tests yet. score7 integration commit a65e0fb38dd9e4c545b81986684319dcac23e7ce; CLI integration and full U2 suite not executed.

## Decision / next
Use standalone M4 or paired --m4-reference/--m4-candidate options in score7.py; keep U2 output as legacy_m4_diagnostic when opted in. New M4 validated=false; macro table aggregation provisional; only topology, not physical width/height. Do not gate selection or wire to M5 until Reader repeatability, real changes vs noise, upstream parity, correspondence and symmetry validated. G1–G7 remain open. Next compare VLM simple grid rereads (5 per image) on archived and held-out tables, with copy/style/weak lines/merge/split/row-column changes. Preserve raw reads and preregister thresholds.
