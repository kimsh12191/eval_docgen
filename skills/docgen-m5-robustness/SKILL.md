---
name: docgen-m5-robustness
description: Assess preservation of semantic information and visible rendering under controlled value, row or page expansion of the same template. Experimental workflow only; official M5 calculator pending.
---

# M5 Robustness

Read references/spec.md. Current M5 is robustness, not historical M5 diversity. Dependency: docgen-m1-semantic. Load its sibling SKILL.md or use host discovery. This skill does not duplicate its reader or calculator.

## Inputs
One template ID, baseline and predeclared stress conditions, independently trusted expected semantic input for each condition, all rendered pages and genuine annotation if in scope. Keep source/template/render IDs, stress policy and evidence. The evaluator never executes candidate HTML; actual stress renders must be produced by the generation pipeline. Missing renders are not success.

## Workflow
Use M1 v4 on baseline and each stress condition for semantic structure. Independently verify each condition's frozen expected values/counts, including added records; M1 v4 deliberately ignores value/count equality and cannot replace that check. Preserve scope and stable identity for common facts; check added required rows/fields, not merely survivors. Use the same annotation scope for comparisons. Separately audit actual images for clipping, overlap, illegibility, overflow and missing pages. Record evidence and unknowns. Never infer visibility from DOM or the manifest. Baseline failure => baseline_failed, unknown baseline => partial. Stress failure and unknown are different. Missing stress read never disappears from denominator.
Retain baseline M1 and per-condition M1 outputs and render audit. Intended metrics: baseline-correct required facts that survive, full stress expected information preservation, per-condition rendering failure and coverage. Denominator and aggregation policy remain to be implemented and validated.

## Current execution status
Official M5 calculator is design_pending. Return status design_pending, score null for an official request, and report any missing inputs. Actual M1 evidence and render audit may be returned separately. Do not present old M3 robustness from metrics7.py as a new score; it has known omission/annotation gate defects. Do not claim automatic approval or KIE training benefit.
