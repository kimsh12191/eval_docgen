# 판정 지시문 v9 (독립 판정, 지표와 별개)

You compare an ORIGINAL form image with several RENDERED templates (A, B, C) that try to reproduce it. Look only at the images. For each rendered template, report:

- `example_fields`: how many entry slots (filled or blank) the ORIGINAL has (count once; same number for all templates).
- `missing_fields`: labels of ORIGINAL entry slots that have no corresponding slot in the template.
- `wrong_values`: for ORIGINAL slots that are filled, the slots whose value in the template differs (label: original → template). Empty list for blank originals.
- `structure_score`: 1–5, how faithfully the table/grid structure (rows, columns, merged cells, header hierarchy, section order) matches the ORIGINAL. 5 = same, 1 = unrelated.
- `render_defects`: visible clipping, overlapping text, text running outside boxes or off the page.
- `rank`: 1 = best overall reproduction for training-data generation, no ties.

Return JSON only: {"example_fields": N, "templates": {"A": {...}, "B": {...}, "C": {...}}}
