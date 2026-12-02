# M5 pair-level pilot — 2026-12-02

Source commit: 556ad2553c7fa24a351d2e82f5787ee7297daade. Exploratory diagnostic, not validated or integrated into score7.py.

## Method

Reuse existing manually read v9 grids, approximate visual axes and typed region reads. Compare 18 model outputs (6 source forms × 3 generators) in all 18 within-form pairs. Report 1-GriTS-Top, 1-normalized GriTS-Loc, 1-typed Layout IoU separately. For incomplete local inventory, keep official distance null and show observed-known-table mean as diagnostic only. Remittance supplemental observations from run_effective.py were not included in this pilot. Damage audit is independent, not inverted into diversity. Same-source is known; identical input values, M1/M2/M7 eligibility are not verified. Do not issue a selection score.

Execution environment could fetch repository text but not clone GitHub (DNS blocked). Calculator formulas were independently translated to JS and executed on fetched source data; direct Python execution not performed. M6 baseline reproduced all 18 original-to-generated scores with zero max absolute error; self-distance of every defined component was zero for 18 self-pairs; 7 complete local pair distances and all 18 global distances were symmetric to displayed precision. Python reproduction script imports current calculators directly but is not yet executed: `python experiments/m5_pair_v9/run_review.py`.

## Observed results

* = incomplete local scope (not official score). O/S/H = Opus/Sonnet/Haiku. Damage = at least one documented damaged candidate.

| form | pair | topology | geometry | global | damage |
|---|---|---:|---:|---:|---|
| gov_tax_cert | O-S | 0 | .081571 | .070600 | no |
| gov_tax_cert | O-H | 0 | .027952 | .065833 | no |
| gov_tax_cert | S-H | 0 | .090950 | .083340 | no |
| gov_building | O-S | 0 | .072125 | .074583 | no |
| gov_building | O-H | 0 | .072589 | .053244 | no |
| gov_building | S-H | 0 | .041672 | .058598 | no |
| gov_withholding | O-S | .191667* | .531996* | .149953 | no |
| gov_withholding | O-H | 0* | .397352* | .307437 | yes |
| gov_withholding | S-H | .166667* | .428846* | .299086 | yes |
| hana_pension | O-S | .007619 | .252519 | .218515 | yes |
| hana_pension | O-H | .263580* | .388516* | .480718 | yes |
| hana_pension | S-H | .273104* | .485899* | .476263 | yes |
| hana_safebox | O-S | 0* | .287029* | .273352 | yes |
| hana_safebox | O-H | 0* | .252787* | .215034 | yes |
| hana_safebox | S-H | .058239* | .277762* | .155358 | yes |
| hana_remittance | O-S | .135281* | .160206* | .196685 | yes |
| hana_remittance | O-H | .221907* | .384699* | .179262 | yes |
| hana_remittance | S-H | .178819* | .368999* | .148092 | no |

7/18 local pairs have complete scores; 11/18 partial. 10/18 pairs include a documented damaged output. Absence of documented damage is not a strict pass.

## Visual check

Directly inspected archived x1 images for building O/H and pension O/H. Building grids nearly identical, minor row heights/heading changes, consistent with topology 0 and global .053. Pension O has barcode obscuring bottom table; H has right-side basic information clipped, large row expansion and lower-page loss. Global .481 is real structural difference, but not useful variation. Existing audit confirms damage.

## Old M5 comparison limitation

V9 has generator-specific manifest IDs, not the shared U2 catalog and verified M7 reads. An ungated diagnostic using normalized manifest centers, exact ID intersection, ID prefix as region proxy, and old max(local, block, Kendall order) formula was computed for 11/18 pairs; 7 had <3 common IDs. This is NOT the official old M5. Building O/H shares 9/131 union IDs, proxy .288786 despite similar layout; pension O/S shares 23/38, proxy .015622 despite global .218515. Exact paired old-vs-new comparison is not supported by existing compatible inputs. Do not use these proxy values to rank methods.

## Decision

Retain three separate structural distances as candidates, not a weighted scalar. M4 geometry includes topology differences; M6 ignores semantic identity and responds to page translation/scale. Need valid controlled variants (same input, independent semantic evidence), field swap with unchanged grids, page/scale invariance and gradual geometry/structure changes. Add quality eligibility before diversity-based selection; do not use the damaged effective M4 score as distance. Calibrate duplicate/noise thresholds only after repeated reads and human pair ordering. Set-level diversity and KIE training effect remain untested. No changes to production metrics or archived data.
