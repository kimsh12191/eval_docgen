# M2 within-region correspondence — labels and grid lines

You are given two crops of the same region: image 1 is the SOURCE region, image 2 is the GENERATED region. Role: 증명서 발급 및 사업자 인적사항. Each was read independently. For each side below: its labels, its vertical lines (`x_edges`) and horizontal lines (`y_edges`) as index@position (0–1000 within its crop), the labels found in each column and row between those lines, and its merged cells.

## Source reading
labels: l1 "발급번호", l2 "처리기간", l3 "성명(대표자)", l4 "주민(법인)등록번호", l5 "상호(법인명)", l6 "사업자등록번호", l7 "업태", l8 "종목", l9 "사업장"
vertical lines (x_edges): 0@38, 1@236, 2@489, 3@726, 4@764, 5@956
  col 0 (lines 0-1): 발급번호 / 성명(대표자) / 상호(법인명) / 업태 / 사업장
  col 1 (lines 1-2): -
  col 2 (lines 2-3): 주민(법인)등록번호 / 사업자등록번호 / 종목
  col 3 (lines 3-4): -
  col 4 (lines 4-5): 처리기간
horizontal lines (y_edges): 0@100, 1@220, 2@339, 3@479, 4@619, 5@759, 6@887
  row 0 (lines 0-1): 발급번호 / 처리기간
  row 1 (lines 1-2): -
  row 2 (lines 2-3): 성명(대표자) / 주민(법인)등록번호
  row 3 (lines 3-4): 상호(법인명) / 사업자등록번호
  row 4 (lines 4-5): 업태 / 종목
  row 5 (lines 5-6): 사업장
merged cells [first_row, first_col, last_row, last_col]: [[0,1,1,3],[2,3,2,4],[3,3,3,4],[4,3,4,4],[5,1,5,4]]

## Generated reading
labels: l1 "발급번호", l2 "부가가치세과세표준증명 (과·면세겸영사업자 포함)", l3 "처리기간", l4 "성명(대표자)", l5 "주민(법인)등록번호", l6 "상호(법인명)", l7 "사업자등록번호", l8 "업태", l9 "종목", l10 "사업장"
vertical lines (x_edges): 0@39, 1@236, 2@488, 3@724, 4@763, 5@954
  col 0 (lines 0-1): 발급번호 / 성명(대표자) / 상호(법인명) / 업태 / 사업장
  col 1 (lines 1-2): -
  col 2 (lines 2-3): 부가가치세과세표준증명 (과·면세겸영사업자 포함) / 주민(법인)등록번호 / 사업자등록번호 / 종목
  col 3 (lines 3-4): -
  col 4 (lines 4-5): 처리기간
horizontal lines (y_edges): 0@104, 1@224, 2@343, 3@482, 4@622, 5@760, 6@889
  row 0 (lines 0-1): 발급번호 / 부가가치세과세표준증명 (과·면세겸영사업자 포함) / 처리기간
  row 1 (lines 1-2): -
  row 2 (lines 2-3): 성명(대표자) / 주민(법인)등록번호
  row 3 (lines 3-4): 상호(법인명) / 사업자등록번호
  row 4 (lines 4-5): 업태 / 종목
  row 5 (lines 5-6): 사업장
merged cells [first_row, first_col, last_row, last_col]: [[0,1,1,3],[2,3,2,4],[3,3,3,4],[4,3,4,4],[5,1,5,4]]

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
- C:\Users\hanati\Desktop\김수현\개발\docgen_eval\html_docgen_eval\work\validation_v2\m2\P0034\crops\src\p1-R1.png
- C:\Users\hanati\Desktop\김수현\개발\docgen_eval\html_docgen_eval\work\validation_v2\m2\P0034\crops\gen\p1-R1.png

## Output
Write ONLY your final answer (the JSON object, no prose, no code fence) to this file with the Write tool:
C:\Users\hanati\Desktop\김수현\개발\docgen_eval\html_docgen_eval\work\validation_v2\m2\P0034\A_p1-R1__p1-R1\response.txt
