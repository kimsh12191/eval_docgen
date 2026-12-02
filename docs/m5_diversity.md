> Historical M5 physical-only v1. For new M5 experiments use [semantic component v2](m5_component_diversity.md). This file is retained for reproducibility.

# Experimental M5 structural set diversity

M4/M6 remain unchanged. Compare independently mapped M4 grids and M6 layouts from candidates with the same frozen input. For each axis, distance = 1 - mean(two directed raw similarities). Direction averaging avoids directional GriTS tie effects; no metric axioms are claimed. Never invert effective M4 damage-penalty scores.

Input: JSON array of candidates with id, input_id, grid (M4 read), layout (M6 read), damage (audited object), audit: {fields, values, annotation, render, evidence}. Check states pass/fail/unknown. Explicit failure or confirmed damage rejects; missing audit remains unverified. Eligibility requires four passes, audited empty damage and evidence. The calculator does not authenticate audit or input ID; do not automatically populate passes from known defective U2 gates.

Only eligible candidates enter aggregate statistics. For each axis: mean pairwise distance, mean nearest-neighbor distance, fraction with exact-zero nearest distance (tolerance 1e-12). An incomplete matrix or fewer than two eligible candidates returns null; all-no-table local pairs are N/A. Exact-zero measures structural equivalence, not image equality. Report valid yield separately. No calibrated near-duplicate threshold or single scalar.

Run:
python skills/docgen-eval/scripts/m5_diversity.py --input candidates.json --output m5.json

The existing score7.py peer path remains legacy U2. New M5 is standalone and experimental. Same-kind equal-size section exchanges can change field placement while all three distances remain zero. The controlled tests use authored geometry, not independent VLM readings.
