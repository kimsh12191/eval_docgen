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
{"id":"R1","page":1,"kind":"table","role":"발급번호 및 처리기간","bbox":[92.0,88.0,898.0,166.0],"labels":["발급번호","처리기간","성명(대표자)","주민(법인)등록번호"],"structure":"3x5 grid"}
{"id":"R2","page":1,"kind":"table","role":"사업자 인적사항","bbox":[92.0,160.0,898.0,332.0],"labels":["성명(대표자)","주민(법인)등록번호","상호(법인명)","사업자등록번호","업태","종목","사업장"],"structure":"4x4 grid"}
{"id":"R3","page":1,"kind":"table","role":"과세기간별 매출과세표준 및 납부세액","bbox":[92.0,356.0,898.0,724.0],"labels":["과세기간","매출과세표준","납부할 세액(환급받을 세액)","부터","까지","계","과세분","면세분"],"structure":"10x6 grid"}
{"id":"R4","page":1,"kind":"table","role":"접수 및 담당 정보","bbox":[92.0,806.0,364.0,943.0],"labels":["접수번호","담당부서","담당자","연락처"],"structure":"4x2 grid"}

## Generated regions
{"id":"R1","page":1,"kind":"table","role":"발급번호 및 처리기간","bbox":[94.0,90.0,896.0,166.0],"labels":["발급번호","처리기간"],"structure":"2x3 grid"}
{"id":"R2","page":1,"kind":"table","role":"사업자 인적사항","bbox":[94.0,160.0,896.0,331.0],"labels":["성명(대표자)","주민(법인)등록번호","상호(법인명)","사업자등록번호","업태","종목","사업장"],"structure":"4x4 grid"}
{"id":"R3","page":1,"kind":"table","role":"과세기간별 매출과세표준 및 납부세액","bbox":[94.0,330.0,896.0,722.0],"labels":["과세기간","매출과세표준","납부할 세액(환급받을 세액)","부터","까지","계","과세분","면세분"],"structure":"10x6 grid"}
{"id":"R4","page":1,"kind":"table","role":"접수 및 담당 정보","bbox":[94.0,809.0,363.0,942.0],"labels":["접수번호","담당부서","담당자","연락처"],"structure":"4x2 grid"}

## Output
Output ONLY one JSON object, no prose, no code fence:
{
  "pairs": [{"src": "R1", "gen": "R3", "evidence": "both hold the earner's name, resident number and address"}],
  "unmatched_src": ["R2"],
  "unmatched_gen": [],
  "ambiguous": [{"src": ["R4"], "gen": ["R5", "R6"], "reason": "two tables with the same role"}]
}


## Images (open each with the Read tool)
- C:\Users\hanati\Desktop\김수현\개발\docgen_eval\html_docgen_eval\datasets\m1_controlled_v41\src\P0025\p01.png
- C:\Users\hanati\Desktop\김수현\개발\docgen_eval\html_docgen_eval\datasets\m1_controlled_v41\gen\P0025\p01.png

## Output
Write ONLY your final answer (the JSON object, no prose, no code fence) to this file with the Write tool:
C:\Users\hanati\Desktop\김수현\개발\docgen_eval\html_docgen_eval\experiments\EVALUATION\sonnet_smoke_20261210\m2_local\P0025\P_pair\response.txt
