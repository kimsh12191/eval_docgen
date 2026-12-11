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
{"id":"R1","page":1,"kind":"table","role":"가입자 인적사항","bbox":[68.0,175.0,878.0,302.0],"labels":["발급번호","발급일자","성명","주민등록번호","최초 자격 취득일"],"structure":"3x4 grid"}
{"id":"R2","page":1,"kind":"table","role":"가입자 종류 및 자격 취득일","bbox":[68.0,390.0,878.0,482.0],"labels":["가입자 종류","가입자 자격 취득일"],"structure":"2x2 grid"}

## Generated regions
{"id":"R1","page":1,"kind":"table","role":"가입자 인적사항","bbox":[68.0,298.0,882.0,520.0],"labels":["발급번호","발급일자","성명","주민등록번호","최초 자격 취득일"],"structure":"3x4 grid"}
{"id":"R2","page":1,"kind":"table","role":"가입자 종류 및 자격 취득일","bbox":[68.0,666.0,882.0,830.0],"labels":["가입자 종류","가입자 자격 취득일"],"structure":"2x2 grid"}

## Output
Output ONLY one JSON object, no prose, no code fence:
{
  "pairs": [{"src": "R1", "gen": "R3", "evidence": "both hold the earner's name, resident number and address"}],
  "unmatched_src": ["R2"],
  "unmatched_gen": [],
  "ambiguous": [{"src": ["R4"], "gen": ["R5", "R6"], "reason": "two tables with the same role"}]
}


## Images (open each with the Read tool)
- C:\Users\hanati\Desktop\김수현\개발\docgen_eval\html_docgen_eval\datasets\m1_controlled_v41\src\P0035\p01.png
- C:\Users\hanati\Desktop\김수현\개발\docgen_eval\html_docgen_eval\datasets\m1_controlled_v41\gen\P0035\p01.png

## Output
Write ONLY your final answer (the JSON object, no prose, no code fence) to this file with the Write tool:
C:\Users\hanati\Desktop\김수현\개발\docgen_eval\html_docgen_eval\experiments\EVALUATION\sonnet_smoke_20261210\m2_local\P0035\P_pair\response.txt
