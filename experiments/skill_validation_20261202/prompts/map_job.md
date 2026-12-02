# M2 table-ID mapping job (separate step, after both independent reads exist)

Parameters (REF, CAND, REF_READ, CAND_READ, OUT) are in your task message. Read ONLY:
1. `/home/user/eval_docgen/experiments/skill_validation_20261202/blind/<REF>.png` and `.../<CAND>.png` — the two rendered documents.
2. REF_READ and CAND_READ — the two independent M2 table reads (grids, region_hint, edges) of those images.
3. `/home/user/eval_docgen/skills/docgen-m2-local/references/reader_prompt.md` — read its last paragraph ("After both independent reads are saved ...") and follow it exactly.

Task: decide which candidate tables genuinely correspond to which reference tables, using the section identity/caption, the visible content and role seen in BOTH images. Rules from the skill: never choose a mapping that maximizes similarity of the grids; never edit or reinterpret either grid; if the correspondence is ambiguous withhold it (list under "ambiguous"); candidate tables with no counterpart stay unmatched ("extra"); reference tables with no counterpart are "missing". A reference table that was split into several candidate tables, or several merged into one, is NOT a one-to-one correspondence: record it under "ambiguous" with a note.
Do not open any other file under /home/user/eval_docgen. Do not compute scores.

Write JSON to OUT with the Write tool:
{"pairs":[{"ref":"local_1","cand":"local_2","evidence":"both are the key-value block under the title"}],"ambiguous":[{"ref":["local_3"],"cand":["local_4","local_5"],"note":"..."}],"missing_in_candidate":["local_6"],"extra_in_candidate":["local_7"]}
Reply exactly: `done <pairs>`.
