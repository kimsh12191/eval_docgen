# M2 within-region correspondence — labels and grid lines

You are given two crops of the same region: image 1 is the SOURCE region, image 2 is the GENERATED region. Role: 미지급 상속예금 확인. Each was read independently. For each side below: its labels, its vertical lines (`x_edges`) and horizontal lines (`y_edges`) as index@position (0–1000 within its crop), the labels found in each column and row between those lines, and its merged cells.

## Source reading
labels: l1 "상품명", l2 "계좌번호", l3 "예금잔액", l4 "미지급사유주1)", l5 "상속인 확인"
vertical lines (x_edges): 0@36, 1@81, 2@231, 3@444, 4@598, 5@742, 6@959
  col 0 (lines 0-1): -
  col 1 (lines 1-2): 상품명
  col 2 (lines 2-3): 계좌번호
  col 3 (lines 3-4): 예금잔액
  col 4 (lines 4-5): 미지급사유주1)
  col 5 (lines 5-6): 상속인 확인
horizontal lines (y_edges): 0@130, 1@237, 2@358, 3@479, 4@600, 5@721, 6@842
  row 0 (lines 0-1): 상품명 / 계좌번호 / 예금잔액 / 미지급사유주1) / 상속인 확인
  row 1 (lines 1-2): -
  row 2 (lines 2-3): -
  row 3 (lines 3-4): -
  row 4 (lines 4-5): -
  row 5 (lines 5-6): -
merged cells [first_row, first_col, last_row, last_col]: none

## Generated reading
labels: l1 "상품명", l2 "계좌번호", l3 "예금잔액", l4 "미지급사유주1)", l5 "상속인 확인"
vertical lines (x_edges): 0@36, 1@82, 2@231, 3@444, 4@597, 5@741, 6@864, 7@957
  col 0 (lines 0-1): -
  col 1 (lines 1-2): 상품명
  col 2 (lines 2-3): 계좌번호
  col 3 (lines 3-4): 예금잔액
  col 4 (lines 4-5): 미지급사유주1)
  col 5 (lines 5-6): 상속인 확인
  col 6 (lines 6-7): -
horizontal lines (y_edges): 0@135, 1@241, 2@363, 3@485, 4@607, 5@730, 6@852
  row 0 (lines 0-1): 상품명 / 계좌번호 / 예금잔액 / 미지급사유주1) / 상속인 확인
  row 1 (lines 1-2): -
  row 2 (lines 2-3): -
  row 3 (lines 3-4): -
  row 4 (lines 4-5): -
  row 5 (lines 5-6): -
merged cells [first_row, first_col, last_row, last_col]: [[0,5,0,6],[2,5,2,6],[3,5,3,6],[4,5,4,6],[5,5,5,6]]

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
- C:\Users\hanati\Desktop\김수현\개발\docgen_eval\html_docgen_eval\work\validation_v2\m2\P0022\crops\src\p2-R2.png
- C:\Users\hanati\Desktop\김수현\개발\docgen_eval\html_docgen_eval\work\validation_v2\m2\P0022\crops\gen\p2-R2.png

## Output
Write ONLY your final answer (the JSON object, no prose, no code fence) to this file with the Write tool:
C:\Users\hanati\Desktop\김수현\개발\docgen_eval\html_docgen_eval\work\validation_v2\m2\P0022\A_p2-R2__p2-R2\response.txt
