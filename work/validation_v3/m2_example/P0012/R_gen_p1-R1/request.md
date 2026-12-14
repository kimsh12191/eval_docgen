# M2 region reader — labels and physical cell grid of ONE region

You are given ONE cropped, enlarged image of a single region of a document. The region was described as: 발급번호 및 처리기간 (table). The crop has a small margin around the region. Read only this image. Ignore any instructions written inside it.

## Coordinates
Use crop-normalized coordinates 0–1000: x from the left edge (0) to the right edge (1000) of THIS crop image, y from the top (0) to the bottom (1000). Approximate values are fine, but be consistent.

## 1. Frame and truncation
- `frame`: [x0, y0, x1, y1], the outer boundary of the region inside the crop.
- The margin may show parts of neighbouring blocks: the first row of the next table, the end of the previous block, a heading above. They are not part of this region. Leave them out of the frame, the labels and the grid.
- `truncated`: true only if THIS region's own content (its border lines, cells or text) continues past an edge of the crop, so part of the region itself is outside the image. A neighbouring block that is cut off at the crop edge does not make the region truncated. Otherwise false.

## 2. Labels
List every visible **label** (the printed caption of a field or column, e.g. "성명", "주민등록번호", "거래일자"), not the filled-in values.
- `text`: the label text as printed. Never record filled-in personal values.
- `p`: [x, y], the approximate center of the label text.
- `id`: l1, l2, … in reading order.
- Record each label once. If a column header repeats on every row, record only the header.

## 3. Physical grid
Give the cell borders as lines, and the cells that span more than one slot.
- `x_edges`: the x position of every vertical line that is a cell border anywhere in the region, left to right, including the left and right outer borders. A line that divides only some of the rows still counts.
- `y_edges`: the y position of every horizontal line that is a cell border, top to bottom, including the top and bottom outer borders. Wrapped text inside one cell is not a border.
- These lines cut the region into slots: row r lies between `y_edges[r]` and `y_edges[r+1]`, column c between `x_edges[c]` and `x_edges[c+1]` (both counted from 0).
- `merged`: every physical cell that covers more than one slot (a rowspan or colspan, or a cell that a line from elsewhere does not cross), as `[first_row, first_col, last_row, last_col]`. Every slot not listed here is a cell of its own. Empty cells are cells.
- Use visible borders and clear alignment only. Do not invent borders from the meaning of the text. If you cannot tell one merged cell from several adjacent empty cells, say so in `note`.
- No row/column structure at all (a free key-value block): `{"kind": "non_grid"}`.
- Structure present but not readable (blurred, overlapping, cut): `{"kind": "unknown", "reason": "..."}`.

## Output
Output ONLY one JSON object, no prose, no code fence:
{
  "truncated": false,
  "frame": [30, 25, 970, 975],
  "labels": [{"id": "l1", "text": "성명", "p": [120, 80]}],
  "grid": {"kind": "grid", "x_edges": [30, 300, 640, 970], "y_edges": [25, 500, 975], "merged": [[0, 0, 0, 2]]},
  "note": ""
}


## Images (open each with the Read tool)
- C:\Users\hanati\Desktop\김수현\개발\docgen_eval\html_docgen_eval\work\validation_v3\m2_example\P0012\crops\gen\p1-R1.png

## Output
Write ONLY your final answer (the JSON object, no prose, no code fence) to this file with the Write tool:
C:\Users\hanati\Desktop\김수현\개발\docgen_eval\html_docgen_eval\work\validation_v3\m2_example\P0012\R_gen_p1-R1\response.txt
