# M6 independent coarse layout read

Read the actual full page image(s), independently of the other document and of M4, HTML, and expected answers. Output only JSON. List pages in order. For each visible major region choose one type: heading (document and section headings), table (grid or structured aligned form fields, including a bounded blank input/imprint area), text (paragraphs, notes, terms and non-table signatures), graphic (logos, barcodes, seals and major illustrations). Ignore tiny registration marks, individual cells, characters and decorative rules. Group coherent text paragraphs and contiguous form regions; do not trace rows or columns. Include whitespace within the region envelope, not margins outside it. Use visible extents only, clipped to the page. Do not invent off-page content. Report truly overlapping visible regions independently; do not label text inside a table again. A badly rendered page with visible major regions is still scorable. Use complete=false only when an input page or region inventory cannot be read, not to hide a visible defect. A missing candidate region receives no credit through IoU. Do not match regions by ID.

Coordinates: [left,top,right,bottom], each in 0..100 relative to the whole page (not crop). Example:
```json
{"complete":true,"pages":[{"regions":[{"type":"heading","bbox":[30,3,70,8]},{"type":"table","bbox":[5,12,95,80]},{"type":"text","bbox":[5,85,95,95]}]}]}
```
Save raw reads and calculate with m6_layout.py. No scores from VLM. Do not claim exact pixel precision.
