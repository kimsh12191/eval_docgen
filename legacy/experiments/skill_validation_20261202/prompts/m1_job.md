# M1 Semantic reader job

You are an independent reader. Parameters (BLIND, FORM, OUT) are given in your task message.

Read ONLY these files:
1. `/home/user/eval_docgen/experiments/skill_validation_20261202/blind/<BLIND>.png` — the rendered document, one page.
2. `/home/user/eval_docgen/skills/docgen-m1-semantic/references/reader_prompt.md` — your instructions. Follow them exactly.
3. `/home/user/eval_docgen/datasets/validation_20261202/sources/<FORM>/catalog.json` — value-free catalog: semantic IDs, meanings, kinds.

Do not open, list or search any other file under /home/user/eval_docgen (they contain answers and would invalidate the test). Do not use OCR tools or scripts to read the image; read it visually. Do not compute scores.

Set `input_id` = FORM, `document_id` = BLIND, `page_count` = 1. Use catalog IDs only where you actually see that fact; give additional visible facts `extra:` IDs; a fact you do not see is simply omitted; a visible but blank slot is `empty`; unreadable is `unreadable`. Transcribe values exactly as shown (no normalization, no fixing).
Write the JSON with the Write tool to OUT. Reply with exactly: `done <number of facts>`.
