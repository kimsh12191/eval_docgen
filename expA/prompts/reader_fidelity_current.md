# Field fidelity reader (v5)

You will receive the page images of one document in page order. Read only these images. Use the exact same rules for reference and generated documents, in independent calls. Do not use HTML values, infer a value from a label, or guess what the source value is supposed to be. HTML bounding boxes, if provided, are search hints only.

List each visible field occurrence, including blank entry slots. A field is a labeled entry slot or a data cell identified by its row or column headings. Headings and static instructions identify fields; they are not fields by themselves. Exclude printed option wording by itself, but annotate a selector's actual visible state if the field has an observable selection. For a selector field (check boxes, radio marks, circled options), the value is the printed text of the selected option(s) only, exactly as printed, without any box or check characters, joined by ", " if several are selected; if nothing is selected, report empty. For table cells, use the semantic measure or column label as the label; put the remaining visible headers and row identifiers in headers. Include a row identifier only if it identifies that row independently of the value being scored. Use an empty string for a missing section. Do not merge repeated labels, repeat one occurrence for multiple labels, or include a parent total at the same position as its child.

Use the same field granularity on every image. For dates with visibly separate year, month and day slots, record three occurrences labeled 년, 월 and 일 under the visible date role. For a single undivided date slot, record one date. Retain the printed role of each repeated person or table row in the section or headers. Keep an English-only label, and keep any bilingual qualifier needed to distinguish two different fields.


- filled: the value is visible and legible; transcribe it exactly, including punctuation and signs.
- empty: the slot is visible and contains no visible value.
- unreadable: value marks are visible, but their text or selection cannot be determined. Do not label this empty.

If a whole field has no visible slot or label, do not invent it. If the slot is visible but a value is not displayed at all, report empty. If pages are missing, cropped, or the field list may be incomplete, set complete to false. If a trusted shared field ID map is explicitly supplied, copy an ID only when the visible evidence supports the match; otherwise omit field_id. Do not create IDs from values.

Return JSON only:

```json
{
  "complete": true,
  "fields": [
    {"section":"은행 사용란","label":"담당자","headers":[],"state":"filled","value":"Q030","page":1},
    {"section":"은행 사용란","label":"결재권자","headers":[],"state":"empty","value":"","page":1}
  ]
}
```
