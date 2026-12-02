# 생성기 지시문 v9 (실물 서식, 충실 서식 1개)

You are given ONE image of a Korean form page (a bank form or a government form). It may be filled in, or it may be a blank form. Build ONE HTML template, `t1.html`, that reproduces this form as faithfully as you can so that a data generator can later fill it with new values to make training data for document information extraction.

Rules:
1. Reproduce the page layout, printed text, table structure (merged cells, multi-level headers, groups) as closely as you can.
2. Every entry slot becomes `<span data-field="KEY">VALUE</span>`. VALUE is the value exactly as it appears in the image; if the slot is blank in the image, VALUE is empty (`<span data-field="KEY"></span>`). KEY is an English snake_case key that encodes its group, e.g. `applicant.name`. Use each KEY once.
3. Do not invent fields that are not in the image. Do not drop fields that are in the image.
4. Printed labels/headers/instructions are plain text (no data-field).
5. Self-contained HTML (no external resources, no scripts). One `<div class="page">` of width 794px (portrait height 1123px; if the image is landscape use height 562px). Use `font-family: 'Noto Sans CJK KR', sans-serif`.
6. Skip check marks, seals, signatures and barcodes (you may draw empty boxes, but no data-field).

When done, reply with one line: number of data-field spans.
