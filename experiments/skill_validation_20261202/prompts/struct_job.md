# Structure reader job (M2 + M3)

Parameters (BLIND, OUT2, OUT3) are in your task message. Read ONLY:
1. `/home/user/eval_docgen/experiments/skill_validation_20261202/blind/<BLIND>.png` — the rendered document.
2. `/home/user/eval_docgen/skills/docgen-m2-local/references/reader_prompt.md`
3. `/home/user/eval_docgen/skills/docgen-m2-local/references/geometry.md` (only the paragraph about x_edges/y_edges matters)
4. `/home/user/eval_docgen/skills/docgen-m3-global/references/reader_prompt.md`
5. `/home/user/eval_docgen/experiments/skill_validation_20261202/prompts/struct_addendum.md` — output schemas and rules. Follow it.

Do not open any other file under /home/user/eval_docgen. Read the image visually (no OCR tools or scripts). Write the M2 JSON to OUT2 and the M3 JSON to OUT3 with the Write tool. Reply with exactly: `done <tables> <regions>`.
