# M2 region correspondence — which source region is which generated region

You are given the page images of a SOURCE document (first 1 image(s)) and a GENERATED document (the remaining 2 image(s)), and the regions independently found in each, with their roles and label texts.

## Task
Pair each source region with the generated region that serves **the same purpose** (same role and same kind of content). Decide by meaning: the role, the labels it contains, its place in the document's logical order, captions and headings.
- Do NOT pair regions merely because they are at a similar position or have a similar size. A region that moved to another place is still the same region.
- One source region pairs with at most one generated region and vice versa.
- If a source region has no counterpart, list it in `unmatched_src`; a generated region with no counterpart goes in `unmatched_gen`.
- If you cannot decide between candidates, put the case in `ambiguous` instead of guessing; those regions are left out of every list above.
- Every region id appears exactly once across `pairs`, `unmatched_*` and `ambiguous`.

## Source regions
{"id":"R1","page":1,"kind":"table","role":"증명서 발급 및 사업자 신고 정보","bbox":[95.0,89.0,905.0,568.0],"labels":["발급번호","처리기간","상호(법인명)","사업자등록번호","성명(대표자)","주민(법인)등록번호","업태","종목","사업장","사업연도","첨부서류","신고구분","신고일"],"structure":"10x5 grid"}
{"id":"R2","page":1,"kind":"table","role":"접수 처리 확인란","bbox":[95.0,774.0,460.0,939.0],"labels":["접수번호","담당부서","담당자","연락처"],"structure":"4x2 grid"}

## Generated regions
{"id":"R1","page":1,"kind":"table","role":"표준재무제표증명 발급 및 사업자 정보","bbox":[95.0,165.0,900.0,845.0],"labels":["발급번호","처리기간","상 호(법인명)","사업자등록번호","성 명(대표자)","주민(법인)등록번호","사 업 장"],"structure":"7x5 grid"}
{"id":"R2","page":2,"kind":"table","role":"사업연도 및 신고 구분 정보","bbox":[95.0,138.0,900.0,320.0],"labels":["사업연도","첨부서류","신고구분","신 고 일"],"structure":"2x4 grid"}
{"id":"R3","page":2,"kind":"table","role":"접수 처리 정보","bbox":[95.0,650.0,458.0,905.0],"labels":["접수번호","담당부서","담당자","연락처"],"structure":"4x2 grid"}

## Output
Output ONLY one JSON object, no prose, no code fence:
{
  "pairs": [{"src": "R1", "gen": "R3", "evidence": "both hold the earner's name, resident number and address"}],
  "unmatched_src": ["R2"],
  "unmatched_gen": [],
  "ambiguous": [{"src": ["R4"], "gen": ["R5", "R6"], "reason": "two tables with the same role"}]
}


## Images (open each with the Read tool)
- C:\Users\hanati\Desktop\김수현\개발\docgen_eval\html_docgen_eval\datasets\m1_controlled_v41\src\P0001\p01.png
- C:\Users\hanati\Desktop\김수현\개발\docgen_eval\html_docgen_eval\datasets\m1_controlled_v41\gen\P0001\p01.png
- C:\Users\hanati\Desktop\김수현\개발\docgen_eval\html_docgen_eval\datasets\m1_controlled_v41\gen\P0001\p02.png

## Output
Write ONLY your final answer (the JSON object, no prose, no code fence) to this file with the Write tool:
C:\Users\hanati\Desktop\김수현\개발\docgen_eval\html_docgen_eval\experiments\EVALUATION\sonnet_smoke_20261210\m2_local\P0001\P_pair\response.txt
