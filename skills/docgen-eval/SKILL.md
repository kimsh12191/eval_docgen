---
name: docgen-eval
description: Score generated document templates (HTML rendered to page images) with the seven u2 metrics - field preservation, field-value relation, render robustness, table structure (flagged unvalidated), layout diversity, document structure and annotation-render agreement. Use when GPT or Claude Code is asked to evaluate generated documents or KIE training-data generators. The agent reads images; Python computes every number.
---

# Document generation evaluator (u2)

Repository layout: this SKILL.md owns `scripts/` (current calculators/readers) and `references/` (reader prompts and license). Run commands from the repository root. Tests live in `tests/`; the obsolete unified-v1 calculator lives only in `history/legacy_unified_eval/`. Do not use the removed root `unified_eval/` path.

Before work, read `history/HANDOFF.md` when present. It records newer validation findings and open issues. Current U2 scores are not safe for automatic approval (see `docs/u2_gpt_followup.md`). After any evaluator modification or experiment, append a session record under `history/` and update the handoff. Do not modify the archived results.

The agent is the image reader. Python (`skills/docgen-eval/scripts/score7.py`) is the only scorer. Work from the repository root. Never execute generated HTML, scripts or CSS. Never edit metric code to get a desired score. Metric definitions, status and limits are in `docs/metrics.md`; read it first.

## 1. Inputs

Per source document:
- original page images
- the frozen reference read (made once, step 2)

Per generated document, produced by the generator pipeline, not by you:
- rendered page images in page order
- the **render manifest** `{"fields":[{"id","value","page","bbox"}]}` that carries its KIE annotation
- optionally, a second render with long values (stress) and its manifest, for M3
- optionally, peers rendered from the **same input values**, with their manifests, for M5

Record the source ID, generator, input ID, reader model and intent (reproduce / variation). Missing inputs leave a metric as `not_run` or `no_peer`. Never invent them. Use a new working directory such as `work/<run-id>/`. Do not send internal documents outside the authorized network.

## 2. Freeze the reference (once per source)

1. Read the original images with `skills/docgen-eval/references/reader_prompt.md`.
2. Have the values adjudicated (a person, or the generator's own trusted input) and save `reference.json` with complete=true.
3. Make the catalog. It holds IDs and labels only, with no values:

    python skills/docgen-eval/scripts/read.py --catalog-only --reference work/reference.json --images x --output work/catalog.json

## 3. Read each generated document

1. **Full read.** Read the rendered images with `reader_prompt.md` and the catalog. Save `candidate.json`. Rules:
   - Use a catalog ID only for what you see.
   - A missing field is not an empty field.
   - Give new things `extra:` IDs.
   - Mark unknowns.
   - Coordinates are not trusted. M5 uses manifest coordinates.
2. **Box read** (M7, and M3 when a stress render exists):

    python skills/docgen-eval/scripts/boxes.py make --manifest gen.manifest.json --pages gen_p1.png --outdir work/boxes

   Read every `work/boxes/sheet_*.png` with `skills/docgen-eval/references/box_reader_prompt.md` and save `work/box_read.json`. Then map the box numbers back to field IDs:

    python skills/docgen-eval/scripts/boxes.py collect --key work/boxes/key.json --read work/box_read.json --output work/boxes.json

   Repeat for the normal and the stress render of each template you test for M3.
3. **Blind reading.** Read each image independently. Do not read one generated document while knowing another's result.

## 3b. Experimental M4 topology-only read (optional)

For M4, read `docs/m4_grid.md` and `skills/docgen-eval/references/m4_reader_prompt.md`. Independently read original and generated page images into anonymous rectangular cell-label grids, without expected grid or HTML. Preserve raw JSON; map only table IDs using independent evidence. Save mapped JSON as `work/original_grid.json` and `work/generated_grid.json`. Run:

    python skills/docgen-eval/scripts/m4_grid.py --reference work/original_grid.json --candidate work/generated_grid.json --output work/m4.json

Or supply `--m4-reference work/original_grid.json --m4-candidate work/generated_grid.json` together to score7.py. The result replaces the displayed M4 only on opt-in; legacy M4 remains a diagnostic. Both are unvalidated, not approval gates. Missing inputs remain unmeasured. No browser.

For the newer experimental M4 geometry and visible-damage evaluation, read `docs/m4_geometry.md`. Add `x_edges`/`y_edges` when visually supported and a separate audited damage evidence JSON; use `skills/docgen-eval/scripts/m4_geometry.py --reference ... --candidate ... --damage-evidence ... --output ...`. Confirmed structural damage or missing table gets zero; reader uncertainty is reported separately and contributes no credit to the conservative score. Do not confuse the conservative lower bound with measured fidelity. This standalone experimental path is not an automatic approval gate.

## 4. Score

    python skills/docgen-eval/scripts/score7.py --reference work/reference.json --candidate work/candidate.json \
      --manifest gen.manifest.json --boxes work/boxes.json \
      [--stress long base.manifest.json base_boxes.json long.manifest.json long_boxes.json] \
      [--peer work/peer.json --peer-manifest peer.manifest.json --peer-boxes peer_boxes.json --input-id R --peer-input-id R] \
      --output work/scores.json

Copy every number from `scores.json`. Never average the seven metrics.

## 5. Report

Give one row per metric: score, status, denominator, failure IDs and failure categories. For M2 the categories are binding / format / near / altered / missing. For M7 they are hidden / partial / mismatch / semantic.

Separate four kinds of problem:
- generator defect
- reader uncertainty
- calculator limit
- missing input

Apply the status in `docs/metrics.md`:
- **M4** is reported but `validated: false`. Do not gate on it.
- **M5** is valid only with manifest coordinates and after the M1, M2 and M7 gates pass.
- **M3** needs pixel reading. DOM text alone cannot show clipping.

Selection rules for training data are in `docs/training_data_selection.md`. Do not claim KIE training benefit; that experiment has not been run.

Check the calculator before use:

    python -m unittest discover -s tests -p 'test_*.py'

## Experimental M6 (global layout)
Read `docs/m6_layout.md` and `skills/docgen-eval/references/m6_reader_prompt.md`. Read actual original/generated page images independently into normalized typed region JSON. Run `python skills/docgen-eval/scripts/m6_layout.py --reference original_layout.json --candidate generated_layout.json --output m6.json`. Preserve raw reads; do not infer unseen regions. Do not use M6 as automatic approval. M4 remains frozen. The existing score7 M6 is legacy until integration is tested.
