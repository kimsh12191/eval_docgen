---
name: docgen-m4-diversity
description: Evaluate content-preserving Local and Global structural diversity among multiple generations of the same frozen document input. Experimental workflow only; official M4 calculator and eligibility validation pending.
---

# M4 Diversity

Read references/spec.md. This is the current five-metric M4, not old M4 table structure or old M5 diversity. Do not use historical experimental metrics as the official result.

## Dependencies
- docgen-m1-semantic (v4 semantic structure; frozen value/count/annotation eligibility is separate)
- docgen-m2-local (default v4 A/v4.2 aligned B; legacy raw Topology/Geometry baseline for explicit comparison)
- docgen-m3-global (default v4 role-anchored A/B; legacy typed Layout IoU baseline for explicit comparison)

Load each sibling SKILL.md when needed, or use host skill discovery by exact name. Use their actual outputs and preserve evidence provenance. Reuse reads only for the exact render. M4 does not own duplicate reader prompts or copies of their engines.

## Workflow
Freeze source_id, input_id, expected semantic facts, annotation scope and planned generation count before looking at candidates. All variants preserve the same logical information and values, not just the same source. Separate reproduction and diversification tasks. Read/score every candidate through M1 v4; separately verify frozen value/count equality and visible rendering integrity. M1 v4 deliberately ignores source values/counts and cannot replace these checks. Missing/unknown semantic or rendering evidence is unverified; confirmed semantic change/damage is rejected. If annotation is in scope, require Training Integrity too. Do not treat a provisional M1 pass as an independently validated eligibility gate.
For exploratory comparison of independently adjudicated eligible candidates, use the same pair of candidates in M2 and M3. Retain raw Topology and Geometry separately; compare in both directions for Local, retain mean raw similarities. Use 1 - raw similarity. Global baseline uses raw Layout IoU. Latest M2 A/aligned B and M3 A/B are research candidate distances to compare explicitly, not silently substituted into the pending official metric. Keep component distances separate and unknown/conditional coverage out of valid pair scores. Keep unresolved correspondence, not_applicable and partial results as null; do not reward a damaged/missing structure or unmeasured pair as maximum diversity. Do not average the axes.
Set-level mean pairwise and nearest-neighbor distances plus joint structural duplicate diagnostic and valid yield are the intended outputs. Do not compare different sources or values; record attempted/eligible/rejected/unverified counts. Joint near-duplicate threshold and non-table comparisons remain unvalidated.

## Current execution status
No official new M4 calculator or validated M1 gate integration. For an official evaluation return status design_pending, score null, and the missing implementation/verification reasons. Raw pair evidence may be produced by the dependency skills and saved as explicitly exploratory diagnostics. Do not call the old score7 --peer or relabel historical physical/component M5 results as M4. Historical implementations remain available at repository-root skills/docgen-eval/scripts/m5_diversity.py and m5_component_diversity.py for reproduction only.
Do not generate synthetic controls solely to assert metric validity. Next: actual independently generated and adjudicated documents, human similarity judgments, test whether raw engines suffice and supplement only if demonstrated necessary.

## M4 v4 research pilot (2026-12-05)
Explicit opt-in: [v4_pilot.md](references/v4_pilot.md), scripts/m4_diversity_v4.cjs, [report](../../experiments/EVALUATION/m4_gpt_v4/README.md). Reuses current M2/M3 functions with frozen observations and provisional gates. Official design_pending unchanged.

## v4.1 representation/grouping research diagnostic
Explicit opt-in: [representation_v4_1.md](references/representation_v4_1.md), scripts/m4_representation_v4_1.cjs. [Image casebook](../../experiments/EVALUATION/m4_gpt_v4/representation_v4_1/README.md). Page/content geometry, physical grouping, functional representation and slot orientation kept separate. No change to M2/M3 or official M4; no auto merge into set scoring.
