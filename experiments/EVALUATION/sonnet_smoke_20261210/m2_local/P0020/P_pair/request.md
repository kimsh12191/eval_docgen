# M2 region correspondence — which source region is which generated region

You are given the page images of a SOURCE document (first 1 image(s)) and a GENERATED document (the remaining 1 image(s)), and the regions independently found in each, with their roles and label texts.

## Task
Pair each source region with the generated region that serves **the same purpose** (same role and same kind of content). Decide by meaning: the role, the labels it contains, its place in the document's logical order, captions and headings.
- Do NOT pair regions merely because they are at a similar position or have a similar size. A region that moved to another place is still the same region.
- One source region pairs with at most one generated region and vice versa.
- If a source region has no counterpart, list it in `unmatched_src`; a generated region with no counterpart goes in `unmatched_gen`.
- If you cannot decide between candidates, put the case in `ambiguous` instead of guessing; those regions are left out of every list above.
- Every region id appears exactly once across `pairs`, `unmatched_*` and `ambiguous`.

## Source regions
{"id":"R1","page":1,"kind":"table","role":"등기번호 및 등록번호","bbox":[68.0,128.0,366.0,196.0],"labels":["등기번호","등록번호"],"structure":"2x2 grid"}
{"id":"R2","page":1,"kind":"table","role":"법인 등기사항 내역","bbox":[68.0,198.0,932.0,885.0],"labels":["상호","본점","공고방법","1주의 금액","발행할 주식의 총수","발행주식의 총수와 그 종류 및 각각의 수","자본금의 액","변경연월일 등기연월일","목적","임원에 관한 사항","회사성립연월일","등기기록의 개설 사유 및 연월일"],"structure":"13x5 grid"}

## Generated regions
{"id":"R1","page":1,"kind":"table","role":"등기번호 및 등록번호","bbox":[70.0,133.0,366.0,198.0],"labels":["등기번호","등록번호"],"structure":"2x2 grid"}
{"id":"R2","page":1,"kind":"table","role":"상호·본점·주식·목적·임원 등 등기사항","bbox":[70.0,203.0,932.0,877.0],"labels":["상호","본점","공고방법","1주의 금액","발행할 주식의 총수","발행주식의 총수와 그 종류 및 각각의 수","자본금의 액","변경연월일 등기연월일","목적","임원에 관한 사항","회사성립연월일","등기기록의 개설 사유 및 연월일"],"structure":"17x5 grid"}

## Output
Output ONLY one JSON object, no prose, no code fence:
{
  "pairs": [{"src": "R1", "gen": "R3", "evidence": "both hold the earner's name, resident number and address"}],
  "unmatched_src": ["R2"],
  "unmatched_gen": [],
  "ambiguous": [{"src": ["R4"], "gen": ["R5", "R6"], "reason": "two tables with the same role"}]
}


## Images (open each with the Read tool)
- C:\Users\hanati\Desktop\김수현\개발\docgen_eval\html_docgen_eval\datasets\m1_controlled_v41\src\P0020\p01.png
- C:\Users\hanati\Desktop\김수현\개발\docgen_eval\html_docgen_eval\datasets\m1_controlled_v41\gen\P0020\p01.png

## Output
Write ONLY your final answer (the JSON object, no prose, no code fence) to this file with the Write tool:
C:\Users\hanati\Desktop\김수현\개발\docgen_eval\html_docgen_eval\experiments\EVALUATION\sonnet_smoke_20261210\m2_local\P0020\P_pair\response.txt
