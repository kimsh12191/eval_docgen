> Current skill: M3 Global. The M4/M6 identifiers in this engine specification are legacy engine IDs, not current metric numbers. Commands are repository-root relative. For standalone use, follow the command in the skill SKILL.md.

# Experimental M6 — Global Structure Fidelity
Purpose: compare coarse physical layout of rendered documents, not local grid details (M4), field/values, render legibility, or semantic region order. Four kinds: heading, table, text, graphic. Independent VLM reader produces normalized page-relative rectangles. For each page and kind take unions of rectangles; score = sum intersection areas / sum union areas. This is area-weighted, not equal-kind averaging. Exact rectangular union, no raster resolution parameter. Average across max page count; absent or additional pages count zero. Both fully blank documents N/A; incomplete reads produce null main score and a diagnostic observed-scope score. Actual visible clipping or region deletion is scored from visible area, not withheld. Coordinates normalized independently by axis, so aspect ratio not scored. No page alignment or semantic block matching. A same-kind exchange with identical occupancy is invisible by design. Small logos and minor gaps have low weight; major tables dominate. M6 is not a gate for training utility. M4 unchanged; M5 may reuse symmetric 1-M6 after validity gates and complete inventories. No thresholds or automatic approval.

Run from repo root:
```bash
PYTHONPATH=legacy/code/docgen_eval_scripts python -m unittest discover -s legacy/tests/unit -p 'test_m6_layout.py' -v
python skills/docgen-m3-global/scripts/m6_layout.py --reference reference_layout.json --candidate candidate_layout.json --output m6.json
python experiments/m6_layout_v9/run_review.py
python experiments/m6_layout_v9/build_report.py
```
Reader: [prompt](reader_prompt.md). score7.py now uses this calculator with --m6-reference/--m6-candidate. Missing reads remain not_run; no legacy fallback. 13 local calculator tests passed; image review is nonblind single GPT visual reading, approximate coordinates, not independent reader validation. Source commit b5d6314da5629cc3541b989d7cb1b24a2e965a28. No fresh generation or rendering. See [report](../experiments/m6_layout_v9/index.html).
