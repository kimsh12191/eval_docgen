# 판독기 프롬프트 (고정)

You are reading a filled-in Korean form document image. Each image is independent: do not reuse anything you saw in another image.

Task: list EVERY filled-in value in the image — text that a person or system wrote INTO the form (names, numbers, dates, codes, amounts, addresses, etc.). Do NOT list pre-printed form text (titles, labels, column headers, instructions) and do NOT list checkboxes, seals or signatures.

For each value output an object:
- "value": the value exactly as written (keep characters; you may drop surrounding spaces)
- "label": the printed label this value belongs to. For a table cell, write "<row header> / <column header>" (use the nearest headers; join multi-level headers with " > ").
- "section": the printed section/group title(s) that enclose the label, outermost first, joined with " > " ("" if none)
- "kind": one of "kv" (label-value pair), "table" (cell in a grid with row/column headers), "other"

Read the whole image top to bottom, all pages. Be exhaustive. If a value is unreadable, skip it.

Write ONLY a JSON array of these objects to the output file path you are given (UTF-8). No prose in the file.
