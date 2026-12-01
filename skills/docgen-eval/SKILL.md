---
name: docgen-eval
description: Evaluate document-generation templates using six deterministic metrics from independently read page images. Use for ChatGPT/Claude manual vision or internal vLLM.
---

# Document generation evaluation

Read unified_eval/README.md and unified_eval/reader_prompt.md. Run from repository root. Preserve reports/ and previous experiments; do not overwrite archived results.

1. Record source ID, prompt/intention (reproduction, variation, expansion), input ID, generator/reader versions and page image hashes. Freeze the reference once: read source images with reader_prompt.md; independently review IDs, repeated rows, fields, tables, region hierarchy. Human-adjudicate before calling it ground truth. For expansion/change of values, create an expected instance from trusted input and allowed template rules, not from generated output.
2. Render generated HTML with unified_eval/render.py inside an isolated container. Inspect all page images; the old DOM audit is diagnostic only. Independently read candidate images using the same prompt and a redacted identity catalog. Never copy expected values or reference coordinates into candidate readings. In ChatGPT/Claude, use actual image vision, save JSON, and run the same Python calculator. If images are inaccessible, stop rather than fabricate readings. For vLLM use read.py with local endpoint/model name.
3. Validate JSON and score via metrics.py. Report unknowns and coverage, not just conditional scores. No average of six axes. Compare peers only for same trusted input; do not select by diversity before checking fidelity and rendering. Reproduction uses table/region fidelity; variation may intentionally lower them; expansion uses the expected expanded instance and rules.
4. Stress test real data ranges, empty fields, long values, multiple simultaneous fields, repeating rows/columns and multi-page pagination. Save each rendered image, expected manifest and defects. Mark each case pass/fail/unknown. No invented pass. Legacy renderer alone cannot prove pixel correctness.
5. First run deterministic controls; then reproduce historical failures in reports/cases.json and experiments/; then run blind reader validation against human gold (not same model's self-judgment). Test monotonicity, invariance, cross-metric effects, uncertainty and reader repeatability. After calibration compare generators and KIE training utility. Save scores, failures, version and commands.
