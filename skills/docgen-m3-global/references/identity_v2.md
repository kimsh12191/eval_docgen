# M3 role-anchored layout v2 — experimental revision, 2026-12-04

Use `scripts/m3_identity.py`; the legacy occupancy engine remains `m6_layout.py`. Independently inventory rendered blocks with the usual type/bbox, plus `identity` and literal visible `evidence`. Distinct explicitly captioned sections in one contiguous form are separate blocks. Do not double count the section caption inside its block. Read all pages in order. Identity uses fixed captions, section titles or fixed field names; exclude values, positions, ordering and grid shape. Ambiguous/unreadable roles => identity null. Preserve raw reads.

Normalize literal identity by Unicode NFKC, casefold and removing non-alphanumeric characters. Correspondence is exact type+normalized identity within a page. Do not use position, best IoU or expected edit to align roles. Different independent wording is a known reader/alignment failure; do not rewrite raw identities after seeing scores.

Matched role score = bbox intersection/union. Missing/extra role = 0. Equal mean over role union on each page, then equal page mean. Also return worst page and original occupancy on the same region inventory. Unknown/duplicate identity or incomplete inventory => main score null with known-identity diagnostic only. Missing/extra pages => 0. Both wholly blank => not_applicable. An unanchored logo can make strict whole-document score partial; this is an explicit current coverage limitation, not a reason to omit it. A table-only exploratory scope must be labeled and never substituted silently for whole-document quality.

Values and internal cell topology are outside scope. Content-only exchanges within the same fixed role may be invariant. Role relocation is detected even when same-type occupied union is unchanged. Cross-page role relocation counts missing+extra; page alignment is not implemented. Block granularity/identity stability require additional calibration and fresh repeated reads before operational use. This changes the legacy scope from occupancy-only to identifiable structural-block placement.

CLI: `python skills/docgen-m3-global/scripts/m3_identity.py --reference reference_blocks.json --candidate candidate_blocks.json --output global_v2.json`.

Reader protocol used in development: `experiments/EVALUATION/m2_3_validation_v2/real_html_v3/metric_revision_v4/READER.md`. Existing occupancy-only reads are insufficient for identity comparison; add actual independent image evidence rather than source-derived labels.
