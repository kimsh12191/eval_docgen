# Unified VLM evaluator v1 — experimental

Base: exp-a/six-metric-report @ de45cc605288e7fe9be0180987e0f4a02c484cda. Previous branches measurement-validity and metric-controls-v10 are retained in history; tree comparison found no unique files absent from this base. The connection-check branch is a test, not a source of metrics. No older code is overwritten. See ../reports/README.md (28 cases), ../reports/old/reproduce.md, ../docs/metrics_spec.md, ../docs/current_metric_controls.md, ../docs/expA_v9_results.md, ../docs/training_data_selection.md, and ../experiments/diverse_controls_report.md.

## Why change
- Fixed reference IDs and full denominators; unknown is not zero or automatic success. In earlier tests field deletion detected 24/47 eligible scans; relation swaps oracle 46/46, whole-page reader 0/46. Reader validity and calculator validity must be tested separately.
- Preserve older line-based G as a visual diagnostic; replace primary logical table comparison with cell identities, position/span/header edges (macro across tables and worst table). Historical split miss G=1.000 is a required regression.
- Retain translation invariance; add field per-block, region geometry and reading-order structure. Old real-generator peer comparisons 18/18 withheld. The new score also deliberately withholds unmatched semantics rather than pretending missing anchors are diversity.
- Replace all-pairs region accuracy with directed consecutive reading-order, parent, continuation, spatial and type relations. Region coverage and bbox delta separate; empty edge classes are N/A, not free true negatives. Historical swapped regions 58/60 and gap 60/60 remain regression inputs. A gap need not change logical structure.
- Document-level stress pass rate is a distinct quantity from field defect counts. Retain old renderer and variable-table rules (docs/metrics_spec.md §6, variable_metrics_v8.py). The bridge does not yet automate all stress inputs or prove final-image visibility.

## Default workflow: GPT / Claude Code, no Chromium

Read [SKILL.md](../skills/docgen-eval/SKILL.md). Required artifacts: original page images, generated HTML, already-rendered generated page images. GPT or Claude Code performs independent image reads using reader_prompt.md; Python calculates all metrics. Static HTML is never executed. Python 3.10+ standard library suffices for the new default path. Legacy render.py remains optional for external experiments, not used by the skill.

1. Read and freeze reference.json once; use a trusted expected instance for intentionally changed values or expanded rows.
2. Generate the redacted identity catalog:
   `python unified_eval/run_eval.py catalog --reference work/reference.json --output work/catalog.json`
3. Independently read candidate images with reader_prompt.md and catalog; save candidate.json. Use visual_audit_prompt.md to save visual_audit.json.
4. Run:

```sh
python -m unittest discover -s unified_eval -p 'test_*.py'
python unified_eval/run_eval.py score --source-images source_p1.png \
  --html generated.html --generated-images generated_p1.png \
  --reference work/reference.json --candidate-read work/candidate.json \
  --visual-audit work/visual_audit.json --source-id form01 --input-id run001 \
  --reader-id actual-model --intent reproduce --outdir work/eval/run001
```

Add --reference-status adjudicated only after independent verification; default is provisional. Add --provenance verified only when the HTML/image relationship is verified. All page images must be in page order. Output: scores.json, manifest.json, html_diagnostics.json. No browser is invoked. The manifest records input hashes but cannot prove the correspondence of HTML and generated images. The static parser does not evaluate CSS or semantic labels.

Optional: use existing read.py against an authorized vision-capable vLLM endpoint for document JSON (set actual served model ID, VLM_BASE_URL and VLM_MODEL, pass --images and --reference for candidate). Visual audit remains an independent image read with visual_audit_prompt.md. Never send internal data outside the authorized network.

Metric 3 requires externally rendered stress cases. Use --stress-audit with a fixed predefined suite, expected inputs, verified observations and evidence paths (stress_audit.example.json). Missing conditions remain unknown. The calculator trusts supplied audit states; it does not render or independently verify them. Baseline visual quality is reported separately; do not misrepresent it as robustness. Metric 5 requires --peer-read and --peer-input-id with the same trusted input. Peer reads, raster validity and provenance must be checked by the agent. Without peer/stress inputs, corresponding metrics remain null. The skill reports all six metric keys and explains unavailable measurements rather than inventing values.

## Interpretation and limitations

The canonical reference contains an expected occurrence list for ONE populated instance. For variations use the same field/value identity catalog; for dynamic tables derive expected row IDs, values and allowed spans/header relationships from trusted input. This v1 requires an explicitly prepared expected JSON for each instance: it does not generate those instances. Candidate IDs require evidence-based alignment; ambiguities are unknown. A VLM can hallucinate even when complete=true; independent adjudication is necessary. Duplicate IDs are invalid and require correction; extra occurrences should have distinct extra: IDs. The score is not a probability. Equal-weight subcomponents and geometry scales are provisional, not calibrated thresholds. Table position comparisons intentionally penalize reordering in reproduction mode; never use them to reject allowed layout variation. The region and table scorers require logical annotations, not DOM claims. Peer score requires matching input ID and complete correct field/value evidence; render eligibility must additionally be checked by caller. It is a pairwise metric, not a dataset coverage estimate. Collect multiple peer scores and report duplicates/coverage separately. Stress audit pass entries must be verified against rendered output, not asserted by the template.

## Validation plan and legacy cases to carry forward

Run oracle JSON controls first (unit tests in this folder). Repeat 28 cases from reports/old/cases.json: blank/deletion, TO/DATE OCR miss, value swap, self-overflow, gray rules and split, global shift, block exchange, region crop/gap. Use actual pixel images and independent readers. Track reader recall and false positives, unreadable/unknown rate, repeated read consistency, cell span/header accuracy and region alignment; do not pool incomparable denominators. Include invalid-but-diverse controls and valid layout variations. Add severity ladders at 0/10/30/50% and negative controls (value-only, color-only, translation). Freeze threshold and reader version before held-out evaluation. Once valid, compare generators and random vs quality-gated vs quality+diversity-selected KIE datasets per docs/training_data_selection.md.

Current implementation is an experimental reference path; full browser+VLM end-to-end and historical image regression results are not claimed. Unit test fixtures are synthetic. No internal service has been invoked.
