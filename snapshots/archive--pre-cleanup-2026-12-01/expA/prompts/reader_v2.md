# 판독기 프롬프트 v2 (2차, 고정)

You are reading a filled-in Korean form document image. Each image is independent: do not reuse anything you saw in another image.

Task: list EVERY piece of text that could be a filled-in value of the form: names, numbers, dates, codes, amounts, addresses, etc. Also include text written INSIDE stamps/seals when it is a name or value (but not the fixed word 인/印/(인)). Do NOT list checkboxes or signatures, and do NOT list titles, labels, column headers or instructions.

For each value output an object:
- "value": the value exactly as written (you may drop surrounding spaces)
- "row_header": for a table cell, the printed row header(s) of its row, joined with " > " if multi-level; "" otherwise
- "col_header": for a table cell, the printed column header(s) of its column, joined with " > " if multi-level; "" otherwise
- "label": for a label/value pair (not a table cell), the printed label of this value; "" for table cells
- "section": the printed section/group title(s) enclosing it, outermost first, joined with " > " ("" if none)
- "kind": "kv", "table" or "other"
- "printed": true if this text looks PRE-PRINTED on the blank form (it would appear identically on every copy, e.g. a fixed code or a fixed 0 in the template); false if it looks filled in for this particular document

Use only header/label text that is actually printed on the form; do not invent descriptions like "row 2".
Read the whole image top to bottom, all pages. Be exhaustive. If a value is unreadable, skip it.

Write ONLY a JSON array of these objects to the output file path you are given (UTF-8). No prose in the file.
