---
name: docgen-m3-global
description: Measure M3 Global layout reproduction using independently observed typed page regions and Layout IoU. Use for global document structure evaluation or when docgen-eval or docgen-m4-diversity delegates Global comparison.
---

# M3 Global

2026-12-04 revision: for identifiable block placement use [role-anchored v2](references/identity_v2.md) and `scripts/m3_identity.py`. New independent block reads need literal identity/evidence and separate captioned sections. Unknown/duplicate identity withholds the main score. Report coverage and occupancy diagnostic; keep v1 below for explicit occupancy-only comparison. Never invent identities from HTML or expected edits.

Read references/spec.md and references/reader_prompt.md. Old M6 IDs in engine output/spec are legacy engine version identifiers, not current metric numbering.

## Inputs and read
Reference and candidate actual rendered pages in order, or their independently observed, provenance-linked region JSON. Read separately; heading/table/text/graphic bounding boxes in page-relative [0,100], xyxy. Preserve region inventory and complete flag for all pages. No inference from HTML, other document or expected position. Do not turn unknown inventory into blank pages. Save both reads.

## Calculate
Replace <skill-dir> with this skill's actual directory. Python 3.10+ stdlib.

    python <skill-dir>/scripts/m6_layout.py --reference reference_layout.json --candidate candidate_layout.json --output global.json

## Return
Return global.json, status, score, page count and per-page/type diagnostics. Label it M3 Global in new reports (metric_schema_version docgen-5-v1, M3_global), preserving raw engine ID. Same-type area union is invariant to splitting equivalent occupied area. Missing/extra page contributes zero, incomplete reads yield null, both wholly blank => not_applicable. Physical layout only, not field binding or internal cell structure. Do not claim KIE utility or automatic approval.
For M4 Diversity use raw pair comparisons, not damage scores. No set aggregation here. Standalone bundle; host discovery optional. No HTML execution.
