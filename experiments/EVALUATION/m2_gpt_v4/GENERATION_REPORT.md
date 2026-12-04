# M2 v4 — generated-image catalog extension (2026-12-05 KST)

## Scope and provenance
All 24 previously catalogued model-generated page-1 candidates across 9 form families, 9 reference PNGs (33 unique images), were directly viewed in the same conversation. One comparable named region per form, reused for all model variants. These are development cases and regions were selected for feasibility, not preregistered random samples or full-page inventories. Rounded visual coordinates and anonymous physical grids are manually interpreted, not pixel-measured or independent blind VLM output. Existing M2 comparator executed on those inputs. No privileged HTML/DOM used. Full semantic M1 correspondence and edge export not integrated; selected label matches are manual. Image hashes, all anchor/grid inputs, per-node/pair and cell mapping outputs in generation_batch_01–03.json. No private field values transcribed. Region scores cannot rank entire generated documents or model families.

## Results
| Form/model | Scope | M2-A | M2-B topology | Conditional geometry | Observation |
|---|---|---:|---:|---:|---|
| gov_building/gen_opus | land_building_band | 0.981 | 1.000 | 0.994 | same irregular row partitions |
| gov_building/gen_haiku | land_building_band | 0.996 | 1.000 | 0.996 | same partitions, slight geometry |
| gov_building/gen_sonnet | land_building_band | 0.997 | 1.000 | 0.997 | same partitions |
| gov_withholding/gen_opus | payer_income_identity | 0.922 | 1.000 | 0.957 | payer row subgroup split differs; lower footer cropping outside scope |
| gov_withholding/gen_haiku | payer_income_identity | 0.955 | — | — | upper-right table overlaps this region: B unknown, A only readable selected labels |
| gov_withholding/gen_sonnet | payer_income_identity | 0.976 | 0.625 | 0.987 | taxpayer status row has fewer visible subcells |
| hana_remittance/gen_opus | applicant | 0.964 | 1.000 | 0.989 | account label shifted, grid same |
| hana_remittance/gen_haiku | applicant | 0.916 | 0.600 | 0.963 | English/Korean label columns separated, account label moves |
| hana_remittance/gen_sonnet | applicant | 0.969 | 0.737 | 0.982 | phone slot separately divided in address row; label placement changed |
| hana_pension/gen_opus | continuous_instruction | 0.998 | 1.000 | 1.000 | same row spans and columns |
| hana_pension/gen_haiku | continuous_instruction | 0.964 | 1.000 | 0.981 | main table intact despite basic-information overflow and lower section truncation |
| hana_pension/gen_sonnet | continuous_instruction | 0.945 | 0.095 | 0.988 | personal checkbox row split from left rowspan; ratio column enlarged |
| gov_tax_cert/gen_opus | deferment_table | 0.997 | 1.000 | 0.999 | same 5-row rowspan table |
| gov_tax_cert/gen_haiku | deferment_table | 0.991 | 1.000 | 0.999 | same partition despite page footer truncation |
| gov_tax_cert/gen_sonnet | deferment_table | 0.992 | 1.000 | 0.997 | same partition, style differences |
| hana_safebox/gen_opus | first_agent | 0.921 | 1.000 | 0.974 | left card visible, right-side page clipping outside scope |
| hana_safebox/gen_haiku | first_agent | 0.974 | 1.000 | 0.989 | same partition; top information overlap elsewhere |
| hana_safebox/gen_sonnet | first_agent | 0.935 | 1.000 | 0.969 | same partitions, tall birth row and address note overlap; labels remain distinguishable |
| emp/gen_opus | certificate_subject | 0.984 | — | — | borderless KV preserved; no physical-cell score |
| emp/gen_sonnet | certificate_subject | 0.898 | — | — | labels stay left but value column noticeably shifts right; label-only A does not measure it |
| ovs/gen_opus | beneficiary_bank | 0.879 | 1.000 | 0.963 | grid identical but bank-code and intermediary fields move horizontally |
| ovs/gen_sonnet | beneficiary_bank | 0.943 | 1.000 | 0.964 | same grid; long account label wraps, changes row height and anchor |
| pay/gen_opus | payment_deduction_main | 0.998 | 1.000 | 0.999 | row/colspan preserved, small geometry |
| pay/gen_sonnet | payment_deduction_main | 0.975 | 1.000 | 0.984 | same physical partitions; left/right group width changed |

A 24/24 scoped results; B 21/24 numeric (17 perfect, 4 non-perfect), 2 N/A non-grid employment regions, 1 unknown overlapping withholding region. A range 0.879–0.998. This distribution is not a population performance estimate. No average quality score or overall ranking.

## Validity and discriminant cases
- Payroll Opus: A .998, B 1, geometry .999; detailed earnings/deductions header, rowspan and subtotal partitions reproduced. General building/tax deferment tables also preserve irregular partitions or rowspan. High scores are visually consistent in those scopes.
- Overseas remittance Opus beneficiary bank: A .879 despite B=1; bank code/intermediary label column moves left by about 0.21 of region width, while row/column partitions are unchanged. This is the intended independent A axis.
- Remittance Haiku applicant: A .916, B .600; English/Korean label subcells added, different boundary layout. Sonnet B .737: separate telephone slot in address row. Dashed visible name subdivisions are counted as partitions here, not validated as universal rule. These are genuine visible structural differences but overlap matching may exaggerate severity.
- Withholding Haiku payer block B unknown due to overlap; A selected readable labels only. Withholding Sonnet B .625: payer status row has fewer subcells, but different atomic axis counts leave correspondence sensitive. Withholding Opus B=1: visible partition pattern in recorded payer grid is equivalent, relative sizes differ. The batch note about split differs is imprecise; geometry differences, not a confirmed extra split.
- Pension Haiku continuous instruction B=1 despite basic-info overflow and bottom consumer section truncation. This is not a false positive for the selected region, but demonstrates why full document reporting requires complete region inventory/coverage and cannot use just one table to judge whole page.

## Critical failure: topology contaminated by geometry
Pension Sonnet continuous instruction: same visually identified 14 rows and 3 columns, but product and ratio widths change substantially; left personal-contribution rowspan is split once at the checkbox row. Existing normalized physical overlap matcher reports 11 groups, B .095238. When the axes are explicitly matched in ordinal space, exact observed partition comparison reports one split, cell F1 .947368, adjacency F1 and B .838095. Recomputed conditional geometry in original coordinates is .967062. This is a post-hoc diagnostic, not calibrated ground truth. Equal lattice dimensions alone are NOT evidence of matching rows/columns; ordinal comparison must require explicit axis correspondence independent of score, otherwise it can hide boundary insertions/reorders. Preserve original raw results; do not pick the higher score by default. Proposed next B revision separates topological correspondence from physical geometry. Flag overlap-induced false merge/repartition for review; unresolved score remains provisional. No new default.

## M2-A label-only limitations
Employment certificate Sonnet: label positions A .898, no grid B. Value column moves right about 109 px / 1096 px frame. Separate label/value text-start spatial probe (three typed label→value relations) yields A .895 and edge score .901; Opus edge score 1. The relation term measures relative gap and captures value relocation independent of glyph length; this is a manually grounded local relation, not full M1 semantic graph edge. Text-start anchors are a proposed alternative; do not mix with label-center runs. Need slot/frame convention, optional box geometry, actual M1 relation mapping and complete region coverage. Results and coordinates in generation_failure_diagnostics.json.

## Decision
The A/B split remains supported by the observed discriminant examples. B's overlap matching is not robust when topology and geometry both change. Keep experimental opt-in path; flag this specific failure and require explicit correspondence review. Do not silently promote to default or M4 distance. Next: implement and test evidence-anchored ordinal correspondence for matched axes, plus partial grid refinement/row alignment for different lattices; compare independent image reads and earlier 25 controls without tuning to the sole pension example. A needs complete label/value grounding and true M1 edge IDs. Entire 24 candidate catalog reviewed, but whole-document score, independent repeatability and final metric validity remain incomplete.
