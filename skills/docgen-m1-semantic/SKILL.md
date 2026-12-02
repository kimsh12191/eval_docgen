---
name: docgen-m1-semantic
description: Evaluate M1 Semantic for document generation and KIE training data. Compare frozen expected facts with independent rendered-image facts and optional training annotations. Use for semantic/content fidelity, field-value binding, annotation integrity, or when docgen-eval delegates M1. Do not use for Local, Global, Diversity or Robustness.
---

# M1 Semantic evaluation

This skill is independently usable. The parent docgen-eval skill may delegate M1 here. This is a workflow, not an LLM-as-judge score: an image-capable agent reads evidence, and the bundled Python calculator computes every number. No external API or HTML execution. Python 3.10+ standard library.

## 1. Prepare inputs
- Original page images or an adjudicated trusted expected logical input, with a frozen input_id.
- All rendered candidate page images, in order, with a unique document_id.
- Optional genuine training labels/manifest; if spatial labels are evaluated, actual crops of annotated regions.
- Record evaluation scope, model/reader version, source ID, candidate ID, input ID and evidence provenance. Do not substitute HTML or a generator manifest for image evidence.
- If a required input is absent, report missing input/partial/not_run. Never invent values, annotations, or a complete read.

Read [semantic specification](references/spec.md) and [reader prompt](references/reader_prompt.md) before reading images or invoking the calculator. Paths in those files are relative to this skill, unless explicitly marked repository-root.

## 2. Freeze the reference
If a verified expected.json already exists for this exact input/scope, reuse it. Otherwise read original images or trusted input, define semantic fact IDs/meanings/types and transcribe the expected values. Obtain adjudication before calling it frozen. Preserve repeated entities and logical relationships. No ID based on position or target value; unresolved record identity is not a pass. Save expected.json. Generate the value-free catalog:

    python <skill-dir>/scripts/semantic_calculator.py --expected expected.json --catalog-only --output catalog.json

Do not send expected values, candidate HTML, annotations, another candidate's read or scores to the candidate reader. Use a separate reader invocation/context if supported. If the same agent already saw expected values, disclose nonblind reading and do not claim independent validation.

## 3. Read the rendered candidate
Use references/reader_prompt.md and catalog.json. Read the actual rendered pages. Save observed.json with exact visible transcription, semantic IDs, page/bbox/evidence, complete and explicit unreadable states. Extra facts receive unique IDs; missing facts are not invented. Ambiguous mapping or incomplete coverage must remain unknown. A table or block layout change is not itself a semantic error.
 
For optional annotation evaluation, convert the genuine target KIE labels into annotation.json using the same IDs and schema, not by copying observed or expected values. Use value mode for semantic JSON labels. For bbox annotations use box mode and separate blind image-crop reads in box_reads.json. Crop reads must match the exact annotated page/bbox. If no annotation is supplied, report content fidelity only, training integrity not_run. Do not silently fall back from box to value mode if crop evidence is missing.

## 4. Calculate
Replace <skill-dir> with the actual directory containing this SKILL.md. Paths to inputs/outputs may be absolute; do not depend on the repository working directory.

    python <skill-dir>/scripts/semantic_calculator.py --expected expected.json --observed observed.json --output m1.json

With labels:
 
    python <skill-dir>/scripts/semantic_calculator.py --expected expected.json --observed observed.json --annotation annotation.json --annotation-mode value --output m1.json

With spatial labels:

    python <skill-dir>/scripts/semantic_calculator.py --expected expected.json --observed observed.json --annotation annotation.json --annotation-mode box --box-reads box_reads.json --output m1.json

If required evidence is missing, use the calculator's partial/not_run status or report the blocker. Do not edit the calculator to make a desired score. On schema errors fix only evidence-backed input errors, retaining original reads.

## 5. Return
Return the path to m1.json and report actual JSON fields: metric/schema version, input_id/document_id, scope, content_fidelity, training_integrity, status, precision/recall/F1, counts, failure IDs and unknowns. Do not average the two scores. Explain whether annotation is evaluated and whether reader independence was possible. A partial score is null, not zero or pass. A consistency pass means supplied facts agree; it is not automatic training approval. The calculator has 29 prior unit/CLI tests; real-image reader validity, anonymous record alignment, complex prose and spatial threshold are not validated.

For repeated candidates reuse the same frozen expected/catalog per input. For stress cases use independent trusted expected input for that condition. Do not reuse a reference from a different input. Other metrics may consume m1.json, but must not equate a numeric score alone with eligibility. Do not implement M4/M5 here.

## Bundle
- scripts/semantic_calculator.py — canonical Python implementation
- references/spec.md — detailed input/output contract and formulas
- references/reader_prompt.md — independent image/crop reader instructions

The bundled files are sufficient for M1 scoring given the image reads. Skill discovery/invocation depends on the host agent; when no explicit skill loader is available, read this SKILL.md and follow it directly.
