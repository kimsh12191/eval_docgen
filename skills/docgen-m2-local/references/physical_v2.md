# M2 physical-cell v2 — experimental revision, 2026-12-04

Use `scripts/m2_physical.py` with the same independently read mapped grid JSON and axes as v1. No shared cell labels or source HTML inference. This is a new definition, not a corrected implementation of GriTS. Historical v1 remains reproducible.

Each physical cell is counted once, regardless of how many global atomic slots it spans. If the anonymous combinatorial partitions are identical, match by row/column span. Otherwise normalize the table axes independently and form a bipartite graph: connect cells when intersection / min(cell areas) >= 0.5. Classify connected components 1:1 preserved, N:1 merge, 1:N split, N:M repartition, isolated cells missing/extra. Exact-threshold cases withhold the score as ambiguous. This threshold is uncalibrated and correspondence can be confounded by large internal shifts when topology also differs. This is not a general graph-edit distance or semantic cell alignment.

`structure_score = 2 * preserved_1to1_cells / (reference_cells + candidate_cells)`. Always show event groups, merge/split units, affected cell counts and fractions alongside the scalar. Splitting one cell into five is one split group and four split units; do not confuse these with generator operations. Repartition events do not have an invented exact edit count. Small errors in large tables can still leave a high aggregate score; no automatic cutoff.

Geometry is conditional: for preserved 1:1 cells compute the mean of four absolute edge displacements in normalized table coordinates, then average over cells. `geometry_score = 1 - mean_edge_displacement`. Show displacement, worst cell, matched count and coverage. Structurally changed cells are excluded, not given perfect geometry. No matches => geometry null. The v1 IoU and v2 displacement scores have different scales and cannot be compared as if interchangeable. They are never averaged with structure.

Closed no tables => not_applicable. Missing/extra table => structure 0, conditional geometry null. Unknown topology, missing axes or incomplete inventory withhold aggregate scores. Confirmed damage adjustment is not implemented in v2 and must not be silently inherited from v1.

CLI: `python skills/docgen-m2-local/scripts/m2_physical.py --reference reference_grid.json --candidate candidate_grid.json --output local_v2.json`.

Development experiment: `experiments/EVALUATION/m2_3_validation_v2/real_html_v3/metric_revision_v4/`. The 25 conditions used to motivate the design are development data, not held-out proof. M4 Diversity must explicitly choose an engine and revalidate before using v2 distances.
