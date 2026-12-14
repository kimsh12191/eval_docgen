# M2 within-region correspondence — labels and grid lines

You are given two crops of the same region: image 1 is the SOURCE region, image 2 is the GENERATED region. Role: 피상속인 및 지급구분. Each was read independently. For each side below: its labels, its vertical lines (`x_edges`) and horizontal lines (`y_edges`) as index@position (0–1000 within its crop), the labels found in each column and row between those lines, and its merged cells.

## Source reading
labels: l1 "예금주", l2 "생년월일", l3 "사망일자", l4 "지급구분"
vertical lines (x_edges): 0@34, 1@155, 2@325, 3@451, 4@633, 5@764, 6@960
  col 0 (lines 0-1): 예금주 / 지급구분
  col 1 (lines 1-2): -
  col 2 (lines 2-3): 생년월일
  col 3 (lines 3-4): -
  col 4 (lines 4-5): 사망일자
  col 5 (lines 5-6): -
horizontal lines (y_edges): 0@250, 1@470, 2@693
  row 0 (lines 0-1): 예금주 / 생년월일 / 사망일자
  row 1 (lines 1-2): 지급구분
merged cells [first_row, first_col, last_row, last_col]: [[1,1,1,5]]

## Generated reading
labels: l1 "예금주", l2 "생년월일", l3 "사망일자", l4 "지급구분"
vertical lines (x_edges): 0@36, 1@156, 2@325, 3@451, 4@631, 5@763, 6@958
  col 0 (lines 0-1): 예금주 / 지급구분
  col 1 (lines 1-2): -
  col 2 (lines 2-3): 생년월일
  col 3 (lines 3-4): -
  col 4 (lines 4-5): 사망일자
  col 5 (lines 5-6): -
horizontal lines (y_edges): 0@257, 1@477, 2@697
  row 0 (lines 0-1): 예금주 / 생년월일 / 사망일자
  row 1 (lines 1-2): 지급구분
merged cells [first_row, first_col, last_row, last_col]: [[1,1,1,5]]

## 1. Labels
Pair source labels with generated labels that are the **same field** (same meaning, usually the same or equivalent text). Use the label text and what the field is for, not its position. Each label is used at most once. Leave a label out if it has no counterpart.

## 2. Grid lines
For each source vertical line, decide which generated vertical line is **the same separator** in the form: the line that separates the same columns or fields on both sides. Do the same for horizontal lines.
- The outer lines always pair: first with first, last with last.
- Pairs keep order: if source line i pairs with generated line j, a later source line can only pair with a later generated line.
- Pair two lines only when the images show they separate the same content (use the labels listed for the columns and rows on each side). A line whose separated content differs, or that does not exist on the other side (a column merged away, a new split), stays unpaired. Equal numbers of lines are not evidence by themselves.
- If either side is not a grid, or you cannot establish the correspondence from the images, output `"axes": null` and explain in `axes_unresolved`.

## Output
Output ONLY one JSON object, no prose, no code fence:
{
  "labels": [["l1", "l2"], ["l2", "l5"]],
  "axes": {
    "x": [[0, 0], [1, 1], [3, 2]],
    "y": [[0, 0], [2, 1]],
    "evidence": "line 1 separates 성명 from 주소 on both sides; source vertical line 2 has no counterpart"
  },
  "axes_unresolved": ""
}
Each pair is [source index or id, generated index or id].


## Images (open each with the Read tool)
- C:\Users\hanati\Desktop\김수현\개발\docgen_eval\html_docgen_eval\work\validation_v2\m2\P0015\crops\src\p1-R2.png
- C:\Users\hanati\Desktop\김수현\개발\docgen_eval\html_docgen_eval\work\validation_v2\m2\P0015\crops\gen\p1-R2.png

## Output
Write ONLY your final answer (the JSON object, no prose, no code fence) to this file with the Write tool:
C:\Users\hanati\Desktop\김수현\개발\docgen_eval\html_docgen_eval\work\validation_v2\m2\P0015\A_p1-R2__p1-R2\response.txt
