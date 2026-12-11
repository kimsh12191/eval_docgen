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
{"id":"R1","page":1,"kind":"table","role":"발급번호 및 신고인 사업자 정보","bbox":[94.0,86.0,894.0,560.0],"labels":["발급번호","처리기간","상호(법인명)","사업자등록번호","성명(대표자)","주민(법인)등록번호","업태","종목","사업장","사업연도","첨부서류","신고구분","신고일"],"structure":"10x5 grid"}
{"id":"R2","page":1,"kind":"table","role":"접수 처리 정보","bbox":[94.0,762.0,453.0,928.0],"labels":["접수번호","담당부서","담당자","연락처"],"structure":"4x2 grid"}

## Generated regions
{"id":"R1","page":1,"kind":"table","role":"발급번호 및 처리기간","bbox":[94.0,88.0,892.0,168.0],"labels":["발급번호","처리기간"],"structure":"2x3 grid"}
{"id":"R2","page":1,"kind":"table","role":"사업자 인적사항 및 신고 정보","bbox":[94.0,164.0,892.0,558.0],"labels":["상호(법인명)","사업자등록번호","성명(대표자)","주민(법인)등록번호","업태","종목","사업장","사업연도","첨부서류","신고구분","신고일"],"structure":"7x4 grid"}
{"id":"R3","page":1,"kind":"table","role":"접수 및 담당 정보","bbox":[94.0,764.0,452.0,926.0],"labels":["접수번호","담당부서","담당자","연락처"],"structure":"4x2 grid"}

## Output
Output ONLY one JSON object, no prose, no code fence:
{
  "pairs": [{"src": "R1", "gen": "R3", "evidence": "both hold the earner's name, resident number and address"}],
  "unmatched_src": ["R2"],
  "unmatched_gen": [],
  "ambiguous": [{"src": ["R4"], "gen": ["R5", "R6"], "reason": "two tables with the same role"}]
}


## Images (open each with the Read tool)
- C:\Users\hanati\Desktop\김수현\개발\docgen_eval\html_docgen_eval\datasets\m1_controlled_v41\src\P0166\p01.png
- C:\Users\hanati\Desktop\김수현\개발\docgen_eval\html_docgen_eval\datasets\m1_controlled_v41\gen\P0166\p01.png

## Output
Write ONLY your final answer (the JSON object, no prose, no code fence) to this file with the Write tool:
C:\Users\hanati\Desktop\김수현\개발\docgen_eval\html_docgen_eval\experiments\EVALUATION\sonnet_smoke_20261210\m2_local\P0166\P_pair\response.txt
