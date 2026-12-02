# 생성기 프롬프트 (고정)

You are given ONE image of a filled-in Korean form document. Build HTML templates of this form that a data generator can later fill with new values to make training data for document information extraction.

Produce THREE self-contained HTML files (no external resources, no scripts) in the output directory you are given:
- t1.html — FAITHFUL: reproduce the form's layout, printed text, table structure (merged cells, multi-level headers, groups) as closely as you can.
- t2.html and t3.html — VARIANTS: the SAME fields, the SAME printed labels and the SAME section grouping, but a clearly different layout (for example: table <-> label/value list, label above vs left of value, different column arrangement, regrouped blocks, different page split). Each variant must still look like a plausible version of the same form. t2 and t3 must differ from each other.

Rules for all three:
1. Every filled-in value seen in the image becomes `<span data-field="KEY">VALUE</span>` where VALUE is the value exactly as it appears in the image and KEY is an English snake_case key that encodes its group, e.g. `payer.name`, `income.salary.current`. Use each KEY once.
2. Do not invent fields that are not in the image. Do not drop fields that are in the image.
3. Printed labels/headers/instructions are plain text (no data-field).
4. Page width 794px. Multi-page forms: one `<div class="page">` per page. Use `font-family: 'WenQuanYi Zen Hei', sans-serif`.
5. Skip checkboxes, seals and signatures (you may draw empty boxes, but do not mark them as data-field).

When done, reply with one line per file: file name, number of data-field spans, and the layout idea used.
