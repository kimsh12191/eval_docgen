# Unified VLM evaluator v1 — experimental

Base: exp-a/six-metric-report @ de45cc605288e7fe9be0180987e0f4a02c484cda. Previous branches measurement-validity and metric-controls-v10 are retained in history; tree comparison found no unique files absent from this base. The connection-check branch is a test, not a source of metrics. No older code is overwritten. See ../reports/README.md (28 cases), ../reports/reproduce.md, ../docs/metrics_spec.md, ../docs/current_metric_controls.md, ../docs/expA_v9_results.md, ../docs/training_data_selection.md, and ../experiments/diverse_controls_report.md.

## Why change
- Fixed reference IDs and full denominators; unknown is not zero or automatic success. In earlier tests field deletion detected 24/47 eligible scans; relation swaps oracle 46/46, whole-page reader 0/46. Reader validity and calculator validity must be tested separately.
- Preserve older line-based G as a visual diagnostic; replace primary logical table comparison with cell identities, position/span/header edges (macro across tables and worst table). Historical split miss G=1.000 is a required regression.
- Retain translation invariance; add field per-block, region geometry and reading-order structure. Old real-generator peer comparisons 18/18 withheld. The new score also deliberately withholds unmatched semantics rather than pretending missing anchors are diversity.
- Replace all-pairs region accuracy with directed consecutive reading-order, parent, continuation, spatial and type relations. Region coverage and bbox delta separate; empty edge classes are N/A, not free true negatives. Historical swapped regions 58/60 and gap 60/60 remain regression inputs. A gap need not change logical structure.
- Document-level stress pass rate is a distinct quantity from field defect counts. Retain old renderer and variable-table rules (docs/metrics_spec.md §6, variable_metrics_v8.py). The bridge does not yet automate all stress inputs or prove final-image visibility.

## Run

Python 3.10+; metrics/read use stdlib. Rendering uses existing dependencies (Pillow, numpy, opencv, beautifulsoup4, apted, Chromium). Untrusted HTML must be run in a disposable container without network or sensitive mounts; legacy Chromium uses --no-sandbox.

```sh
python -m unittest discover -s unified_eval -p 'test_*.py'
# VLM_MODEL must be the served ID from /v1/models, not assumed from product name.
export VLM_BASE_URL=http://127.0.0.1:8000/v1
export VLM_MODEL=your-served-model-id
python unified_eval/read.py --images source_p1.png --output work/source_draft.json
# Independently adjudicate draft to work/reference.json (required complete, no unreadable).
python unified_eval/render.py --template generated.html --chromium /usr/bin/chromium --outdir work/render
python unified_eval/read.py --images work/render/page_p1.png --reference work/reference.json --output work/candidate.json
# Supply all pages in correct order for multipage documents.
python unified_eval/metrics.py --reference work/reference.json --candidate work/candidate.json --audit work/render/audit.json --output work/scores.json
# For a peer add --peer work/peer.json --input-id run001 --peer-input-id run001
```

Manual ChatGPT/Claude: use reader_prompt.md on each document's actual images. Produce the same JSON; use identity catalog without expected values (read.py --reference ... --images dummy --catalog-only --output catalog.json; dummy is unused). No VLM score is permitted. For a local vLLM endpoint, read.py sends OpenAI-compatible base64 image_url content. No external service by default. Verify the actual deployed checkpoint and image request before batch processing. Official references: https://docs.vllm.ai/en/latest/features/multimodal_inputs/ and https://deepseek.com/en/news/deepseek-v4-1-flash/. Do not send internal documents to external models without authorization. Raw replies may contain sensitive data; keep them local.

## Interpretation and limitations

The canonical reference contains an expected occurrence list for ONE populated instance. For variations use the same field/value identity catalog; for dynamic tables derive expected row IDs, values and allowed spans/header relationships from trusted input. This v1 requires an explicitly prepared expected JSON for each instance: it does not generate those instances. Candidate IDs require evidence-based alignment; ambiguities are unknown. A VLM can hallucinate even when complete=true; independent adjudication is necessary. Duplicate IDs are invalid and require correction; extra occurrences should have distinct extra: IDs. The score is not a probability. Equal-weight subcomponents and geometry scales are provisional, not calibrated thresholds. Table position comparisons intentionally penalize reordering in reproduction mode; never use them to reject allowed layout variation. The region and table scorers require logical annotations, not DOM claims. Peer score requires matching input ID and complete correct field/value evidence; render eligibility must additionally be checked by caller. It is a pairwise metric, not a dataset coverage estimate. Collect multiple peer scores and report duplicates/coverage separately. Stress audit pass entries must be verified against rendered output, not asserted by the template.

## Validation plan and legacy cases to carry forward

Run oracle JSON controls first (unit tests in this folder). Repeat 28 cases from reports/cases.json: blank/deletion, TO/DATE OCR miss, value swap, self-overflow, gray rules and split, global shift, block exchange, region crop/gap. Use actual pixel images and independent readers. Track reader recall and false positives, unreadable/unknown rate, repeated read consistency, cell span/header accuracy and region alignment; do not pool incomparable denominators. Include invalid-but-diverse controls and valid layout variations. Add severity ladders at 0/10/30/50% and negative controls (value-only, color-only, translation). Freeze threshold and reader version before held-out evaluation. Once valid, compare generators and random vs quality-gated vs quality+diversity-selected KIE datasets per docs/training_data_selection.md.

Current implementation is an experimental reference path; full browser+VLM end-to-end and historical image regression results are not claimed. Unit test fixtures are synthetic. No internal service has been invoked.
