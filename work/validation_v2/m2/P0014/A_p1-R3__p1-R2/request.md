# M2 within-region correspondence — labels and grid lines

You are given two crops of the same region: image 1 is the SOURCE region, image 2 is the GENERATED region. Role: 근태 내역. Each was read independently. For each side below: its labels, its vertical lines (`x_edges`) and horizontal lines (`y_edges`) as index@position (0–1000 within its crop), the labels found in each column and row between those lines, and its merged cells.

## Source reading
labels: l1 "근로일수", l2 "총 근로시간수", l3 "연장근로시간수", l4 "야간근로시간수", l5 "휴일근로시간수", l6 "통상시급(원)", l7 "가족수"
vertical lines (x_edges): 0@36, 1@169, 2@301, 3@433, 4@566, 5@699, 6@831, 7@964
  col 0 (lines 0-1): 근로일수
  col 1 (lines 1-2): 총 근로시간수
  col 2 (lines 2-3): 연장근로시간수
  col 3 (lines 3-4): 야간근로시간수
  col 4 (lines 4-5): 휴일근로시간수
  col 5 (lines 5-6): 통상시급(원)
  col 6 (lines 6-7): 가족수
horizontal lines (y_edges): 0@211, 1@403, 2@566, 3@729
  row 0 (lines 0-1): -
  row 1 (lines 1-2): 근로일수 / 총 근로시간수 / 연장근로시간수 / 야간근로시간수 / 휴일근로시간수 / 통상시급(원) / 가족수
  row 2 (lines 2-3): -
merged cells [first_row, first_col, last_row, last_col]: [[0,0,0,6]]

## Generated reading
labels: l1 "근태 내역", l2 "근로일수", l3 "총 근로시간수", l4 "연장근로시간수", l5 "야간근로시간수", l6 "휴일근로시간수", l7 "통상시급(원)", l8 "가족수"
vertical lines (x_edges): 0@36, 1@169, 2@301, 3@434, 4@566, 5@699, 6@831, 7@964
  col 0 (lines 0-1): 근태 내역 / 근로일수
  col 1 (lines 1-2): 총 근로시간수
  col 2 (lines 2-3): 연장근로시간수
  col 3 (lines 3-4): 야간근로시간수
  col 4 (lines 4-5): 휴일근로시간수
  col 5 (lines 5-6): 통상시급(원)
  col 6 (lines 6-7): 가족수
horizontal lines (y_edges): 0@211, 1@403, 2@566, 3@729
  row 0 (lines 0-1): 근태 내역
  row 1 (lines 1-2): 근로일수 / 총 근로시간수 / 연장근로시간수 / 야간근로시간수 / 휴일근로시간수 / 통상시급(원) / 가족수
  row 2 (lines 2-3): -
merged cells [first_row, first_col, last_row, last_col]: [[0,0,0,6]]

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
- C:\Users\hanati\Desktop\김수현\개발\docgen_eval\html_docgen_eval\work\validation_v2\m2\P0014\crops\src\p1-R3.png
- C:\Users\hanati\Desktop\김수현\개발\docgen_eval\html_docgen_eval\work\validation_v2\m2\P0014\crops\gen\p1-R2.png

## Output
Write ONLY your final answer (the JSON object, no prose, no code fence) to this file with the Write tool:
C:\Users\hanati\Desktop\김수현\개발\docgen_eval\html_docgen_eval\work\validation_v2\m2\P0014\A_p1-R3__p1-R2\response.txt
