# M2 within-region correspondence — labels and grid lines

You are given two crops of the same region: image 1 is the SOURCE region, image 2 is the GENERATED region. Role: 급여 지급 및 공제 내역. Each was read independently. For each side below: its labels, its vertical lines (`x_edges`) and horizontal lines (`y_edges`) as index@position (0–1000 within its crop), the labels found in each column and row between those lines, and its merged cells.

## Source reading
labels: l1 "지급", l2 "공제", l3 "임금 항목", l4 "지급 금액(원)", l5 "공제 항목", l6 "공제 금액(원)", l7 "매월 지급", l8 "격월 또는 부정기 지급", l9 "지급액 계", l10 "공제액 계", l11 "실수령액(원)"
vertical lines (x_edges): 0@36, 1@124, 2@309, 3@486, 4@689, 5@964
  col 0 (lines 0-1): 매월 지급 / 격월 또는 부정기 지급
  col 1 (lines 1-2): 지급 / 임금 항목 / 지급액 계
  col 2 (lines 2-3): 지급 금액(원)
  col 3 (lines 3-4): 공제 항목 / 공제액 계 / 실수령액(원)
  col 4 (lines 4-5): 공제 / 공제 금액(원)
horizontal lines (y_edges): 0@86, 1@157, 2@218, 3@279, 4@340, 5@401, 6@462, 7@524, 8@585, 9@645, 10@709, 11@773, 12@834, 13@895
  row 0 (lines 0-1): -
  row 1 (lines 1-2): 지급 / 공제
  row 2 (lines 2-3): 임금 항목 / 지급 금액(원) / 공제 항목 / 공제 금액(원)
  row 3 (lines 3-4): -
  row 4 (lines 4-5): -
  row 5 (lines 5-6): -
  row 6 (lines 6-7): 매월 지급
  row 7 (lines 7-8): -
  row 8 (lines 8-9): -
  row 9 (lines 9-10): 격월 또는 부정기 지급
  row 10 (lines 10-11): -
  row 11 (lines 11-12): 지급액 계 / 공제액 계
  row 12 (lines 12-13): 실수령액(원)
merged cells [first_row, first_col, last_row, last_col]: [[0,0,0,4],[1,0,1,2],[1,3,1,4],[2,0,2,1],[3,0,8,0],[9,0,10,0],[11,0,11,1]]

## Generated reading
labels: l1 "급여 세부 내역", l2 "지급", l3 "공제", l4 "임금 항목", l5 "지급 금액(원)", l6 "공제 항목", l7 "공제 금액(원)", l8 "매월 지급", l9 "격월 또는 부정기 지급", l10 "지급액 계", l11 "공제액 계", l12 "실수령액(원)"
vertical lines (x_edges): 0@36, 1@124, 2@309, 3@486, 4@689, 5@964
  col 0 (lines 0-1): 급여 세부 내역 / 매월 지급 / 격월 또는 부정기 지급
  col 1 (lines 1-2): 지급 / 임금 항목 / 지급액 계
  col 2 (lines 2-3): 지급 금액(원)
  col 3 (lines 3-4): 공제 항목 / 공제액 계 / 실수령액(원)
  col 4 (lines 4-5): 공제 / 공제 금액(원)
horizontal lines (y_edges): 0@85, 1@156, 2@218, 3@279, 4@340, 5@401, 6@460, 7@521, 8@582, 9@643, 10@707, 11@770, 12@831, 13@892
  row 0 (lines 0-1): 급여 세부 내역
  row 1 (lines 1-2): 지급 / 공제
  row 2 (lines 2-3): 임금 항목 / 지급 금액(원) / 공제 항목 / 공제 금액(원)
  row 3 (lines 3-4): -
  row 4 (lines 4-5): -
  row 5 (lines 5-6): -
  row 6 (lines 6-7): 매월 지급
  row 7 (lines 7-8): -
  row 8 (lines 8-9): -
  row 9 (lines 9-10): 격월 또는 부정기 지급
  row 10 (lines 10-11): -
  row 11 (lines 11-12): 지급액 계 / 공제액 계
  row 12 (lines 12-13): 실수령액(원)
merged cells [first_row, first_col, last_row, last_col]: [[0,0,0,4],[1,0,1,2],[1,3,1,4],[2,0,2,1],[3,0,8,0],[9,0,10,0],[11,0,11,1]]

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
- C:\Users\hanati\Desktop\김수현\개발\docgen_eval\html_docgen_eval\work\validation_v2\m2\P0014\crops\src\p1-R2.png
- C:\Users\hanati\Desktop\김수현\개발\docgen_eval\html_docgen_eval\work\validation_v2\m2\P0014\crops\gen\p1-R1.png

## Output
Write ONLY your final answer (the JSON object, no prose, no code fence) to this file with the Write tool:
C:\Users\hanati\Desktop\김수현\개발\docgen_eval\html_docgen_eval\work\validation_v2\m2\P0014\A_p1-R2__p1-R1\response.txt
