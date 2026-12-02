---
name: docgen-eval
description: Calculate six document-generation metrics from original page images, generated HTML and already-rendered generated page images. Use when GPT or Claude Code is asked to evaluate generated documents, compare templates, or reproduce the document evaluation benchmark. No browser required.
---

# Document generation evaluator

This skill is for an agent with image-reading, file and Python execution capabilities (GPT, Claude Code, or equivalent). The agent is the VLM Reader. Python is the only numerical scorer. Work from the repository root. Do not launch/install Chromium or execute generated HTML, scripts or CSS. Do not modify the metric code to obtain desired scores.

## 1. Required inputs and output

Collect original images, generated HTML, and its already-rendered images (all pages in order). For each generated document record source ID, generator, reader model/version, input ID, generation intent (reproduce / variation / expansion), and whether the HTML-image correspondence is verified. If only one candidate is supplied, still run the evaluation; peer diversity will be unavailable. If no stress renders are supplied, report baseline visual quality and leave template robustness unmeasured. Never manufacture missing inputs.

Use a new working directory (e.g. work/eval/<run-id>/). Preserve archived reports/ and experiments/. Do not send internal documents externally without authorization.

## 2. Read images and freeze reference

Read unified_eval/reader_prompt.md. Use actual image vision on original pages only; save source_draft.json in its exact schema. Verify field granularity, empty slots, repeated rows, logical cells/spans/header links, regions/reading order, and normalized page coordinates. Independently adjudicate and freeze reference.json once per source; do not recompute the denominator for each candidate. If uncertain, request verification or label the result provisional; do not pretend a draft is human gold. If generation intentionally changes values or expands rows/pages, prepare expected.json from trusted generation input and allowed template rules before candidate reading; never derive expected values from candidate output. Use expected.json as --reference for that instance.

Create a redacted identity catalog with:
    python unified_eval/run_eval.py catalog --reference work/reference.json --output work/catalog.json
Use the catalog for semantic IDs only. It must not contain expected values, source positions or expected ordering. Do not use values to match repeated occurrences.

## 3. Read candidate independently

Use reader_prompt.md and the redacted catalog on the already-rendered generated images, not HTML. Inspect each page with vision; save candidate.json. A missing field is not an empty field. Mark ambiguous IDs and unreadable values explicitly. If a candidate has extra fields/cells/regions, assign extra: IDs. Use the same granularity as the frozen reference. No numerical grade from the VLM. If actual images cannot be accessed, stop or report that image metrics cannot be measured.

Use unified_eval/visual_audit_prompt.md on the generated images independently and save visual_audit.json. Record observed clipping, overlap, page cutoff and glyph corruption; each failure must have page, bbox and evidence. Static HTML may help diagnose defects AFTER visual reading, but cannot prove what is visible. Never execute HTML. For peers, repeat these steps with each generated HTML and image set; compare only candidates with same trusted input ID.

If the agent cannot directly read images but has access to an authorized local vision-capable vLLM endpoint, use unified_eval/read.py for document reads; for visual audit use the agent or a local vision call with visual_audit_prompt.md and save JSON. Verify actual served checkpoint and image support first.

## 4. Calculate with Python

    python unified_eval/run_eval.py score \
      --source-images source_p1.png \
      --html generated.html --generated-images generated_p1.png \
      --reference work/reference.json --candidate-read work/candidate.json \
      --visual-audit work/visual_audit.json --source-id form01 \
      --input-id run001 --reader-id "<actual reader>" --intent reproduce \
      --outdir work/eval/run001

Add --peer-read peer.json --peer-input-id run001 for pairwise diversity. Peer JSON must come from an independent read of actual peer images. Run for each peer pair if needed. Add --stress-audit stress_audit.json for predeclared externally rendered stress conditions; format in unified_eval/stress_audit.example.json. No browser call is needed.

Six metrics (unified_eval/metrics.py):
1. Field preservation: confirmed required/source fields over fixed expected field universe; report missing/extra/unknown.
2. Field-value relation: correct relation over all expected fields, not only matched/legible ones; compare the expected instance, not original values if intentionally changed.
3. Render robustness: document-level pass rate of a fixed externally rendered stress suite. Report baseline raster audit separately; if only normal image exists, robustness is null/not_run (do not rename baseline quality as robustness).
4. Table detail: logical cell, position, span and header relation F1; report per-table and worst-table scores, missing/extra edges.
5. Layout diversity: hierarchical field, block and document distance between same-input valid peers. Without peers, null/no_peer; a source-candidate distance is not diversity.
6. Whole document structure: region preservation, directed adjacency, spatial relation, parent/continuation and type; report geometry separately.

All scores must be copied from Python output. Never average the six metrics. Unknown is not 0 or 1. Table/region fidelity is meaningful for reproduction; intentionally different layouts may be valid for variation. Gate selection on field/value correctness and visual evidence before using diversity.

## 5. Report and verify

Return one row per metric with score, denominator/coverage, status, concrete evidence and failure IDs. Distinguish calculator failure, reader uncertainty, generator defect and missing input. Include source/generated image pairs for important defects when available. Save reference/candidate reads, visual audit, scores.json, manifest.json and static HTML diagnostics. Reference any legacy case only after inspecting its actual images and record the new run separately. Run:
    python -m unittest discover -s unified_eval -p 'test_*.py'
For measurement validation, reuse reports/old/cases.json (28 cases), reports/old/structure-results.json, docs/current_metric_controls.md, docs/expA_v9_results.md, experiments/diverse_controls_report.md and prior variable-table controls. Test exact-copy, deletion, swapped values, clipping, split/merge, pure translation, block reorder, cropping and gap; distinguish oracle calculation and image-reader validity. Do not claim actual KIE utility until separately tested.

Read unified_eval/README.md for interpretation and limitations.
