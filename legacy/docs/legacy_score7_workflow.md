---
name: docgen-eval
description: Score generated document templates from rendered page images with field preservation, field-value relation, render robustness, M4 local Topology/Geometry, layout diversity, M6 global typed Layout IoU and annotation-render agreement. Use when GPT or Claude Code is asked to evaluate generated documents or KIE training-data generators. The agent reads images; Python computes every number.
---

# Document generation evaluator

Repository layout: this SKILL.md owns `scripts/` (current calculators/readers) and `references/` (reader prompts and license). Run commands from the repository root. Tests live in `tests/`; obsolete unified-v1 and U2 structure calculators live in `history/legacy_unified_eval/` and `history/legacy_u2/`. Do not use the removed root `unified_eval/` path.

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

## 3b. Read structure independently (M4 / M6)

For M4, read `docs/m4_grid.md`, `docs/m4_geometry.md` and `skills/docgen-eval/references/m4_reader_prompt.md`. Read original and candidate images independently into anonymous rectangular grids. Add `x_edges`/`y_edges` only when visible. Preserve raw reads and map table IDs using separate evidence. Save `work/original_grid.json` / `work/generated_grid.json`.

Keep actual structural damage separate from reader uncertainty. If a visual audit has been performed, save table ID → observed structural damage reason in `work/damage.json`; `{}` means audited with no confirmed damage. Without an audit, omit that input. Never invent missing axes, grids or damage evidence.

For M6, read `docs/m6_layout.md` and `skills/docgen-eval/references/m6_reader_prompt.md`. Independently read typed heading/table/text/graphic regions for every page, bbox in [0,100]. Save `work/original_layout.json` / `work/generated_layout.json`. This is separate from the field reader's [0,1] coordinates.

Without M4 or M6 reads, leave that metric unmeasured. The integrated command never substitutes legacy structure scores. Use the same source/candidate document pair for all reads.

## 4. Score

    python skills/docgen-eval/scripts/score7.py --reference work/reference.json --candidate work/candidate.json \
      [--m4-reference work/original_grid.json --m4-candidate work/generated_grid.json] \
      [--damage-evidence work/damage.json] \
      [--m6-reference work/original_layout.json --m6-candidate work/generated_layout.json] \
      --manifest gen.manifest.json --boxes work/boxes.json \
      [--stress long base.manifest.json base_boxes.json long.manifest.json long_boxes.json] \
      [--peer work/peer.json --peer-manifest peer.manifest.json --peer-boxes peer_boxes.json --input-id R --peer-input-id R] \
      --output work/scores.json

Copy every number from `scores.json`. Report M4 topology/geometry separately; top-level M4 score is null by design. If present, report effective lower/upper bounds, coverage and scope. Never average the seven metrics. The independent M4 and M6 CLIs remain available and use the same calculators as score7.py.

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

## Historical reproduction

Use `history/legacy_u2/score7.py` only to reproduce pre-integration U2 results. The current evaluator does not import the archived implementation. Follow `docs/metrics.md` for current input and output contracts.

## Experimental M5 v2 (semantic component diversity; latest design)

Read `docs/m5_component_diversity.md` and `references/m5_component_reader_prompt.md` under this skill (full repo path `skills/docgen-eval/references/m5_component_reader_prompt.md`). Freeze the trusted component schema and instance contracts, then independently read each candidate's semantic label/value slots and component bbox. Use separately audited fields, values, annotation and render evidence; do not mark passes from known-defective U2 gates. Use `python skills/docgen-eval/scripts/m5_component_diversity.py --input candidates.json --output m5.json`. Report inventory/local_pattern/placement/relation separately, valid yield and set coverage. Incomplete reads are unverified; confirmed defects are rejected. `fixed_input` is standard; `family_count` is a separate authorized count-variation experiment. The old manifest-only M5 and score7 --peer are legacy, not v2. No single score or automatic training approval. Reproduction: `experiments/m5_component_20261202/README.md`.
