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
{"id":"R1","page":1,"kind":"kv","role":"발급번호 및 발급일자","bbox":[95.0,126.0,895.0,166.0],"labels":["발급번호","발급일자"],"structure":"1x4 grid"}
{"id":"R2","page":1,"kind":"table","role":"말소·거주불명 등록자 표시 여부","bbox":[95.0,160.0,895.0,226.0],"labels":["주민등록표상 말소된 사람의 성명과 전입일자 표시 여부","거주불명 등록된 사람의 성명과 전입일자 표시 여부"],"structure":"2x2 grid"}
{"id":"R3","page":1,"kind":"table","role":"열람 대상 건물 또는 시설 소재지","bbox":[95.0,222.0,895.0,288.0],"labels":["열람 또는 교부 대상 건물 또는 시설 소재지","도로명 주소","지번 주소"],"structure":"2x3 grid"}
{"id":"R4","page":1,"kind":"table","role":"전입세대 및 동거인 내역","bbox":[95.0,292.0,895.0,580.0],"labels":["세대순번","세대주/최초 전입자","성명","전입일자","등록구분","최초 전입자의 전입일자","동거인 정보","순번","성명","전입일자","등록구분","세대주","최초 전입자"],"structure":"10x10 grid"}
{"id":"R5","page":1,"kind":"kv","role":"담당자 의견","bbox":[95.0,738.0,895.0,790.0],"labels":["담당자 의견"],"structure":"1x1 grid"}

## Generated regions
{"id":"R1","page":1,"kind":"kv","role":"발급 번호 및 일자","bbox":[98.0,128.0,902.0,166.0],"labels":["발급번호","발급일자"],"structure":"1x4 grid"}
{"id":"R2","page":1,"kind":"table","role":"표시 여부 확인","bbox":[98.0,160.0,902.0,226.0],"labels":["주민등록표상 말소된 사람의 성명과 전입일자 표시 여부","거주불명 등록된 사람의 성명과 전입일자 표시 여부"],"structure":"2x2 grid"}
{"id":"R3","page":1,"kind":"table","role":"열람 또는 교부 대상 건물 소재지","bbox":[98.0,222.0,902.0,288.0],"labels":["열람 또는 교부 대상 건물 또는 시설 소재지","도로명 주소","지번 주소"],"structure":"2x3 grid"}
{"id":"R4","page":1,"kind":"table","role":"세대 및 동거인 내역","bbox":[98.0,292.0,902.0,580.0],"labels":["세대순번","세대주/최초 전입자","성명","전입일자","등록구분","최초 전입자의 전입일자","동거인 정보","순번","성명","전입일자","등록구분"],"structure":"10x10 grid"}

## Output
Output ONLY one JSON object, no prose, no code fence:
{
  "pairs": [{"src": "R1", "gen": "R3", "evidence": "both hold the earner's name, resident number and address"}],
  "unmatched_src": ["R2"],
  "unmatched_gen": [],
  "ambiguous": [{"src": ["R4"], "gen": ["R5", "R6"], "reason": "two tables with the same role"}]
}


## Images (open each with the Read tool)
- C:\Users\hanati\Desktop\김수현\개발\docgen_eval\html_docgen_eval\datasets\m1_controlled_v41\src\P0003\p01.png
- C:\Users\hanati\Desktop\김수현\개발\docgen_eval\html_docgen_eval\datasets\m1_controlled_v41\gen\P0003\p01.png

## Output
Write ONLY your final answer (the JSON object, no prose, no code fence) to this file with the Write tool:
C:\Users\hanati\Desktop\김수현\개발\docgen_eval\html_docgen_eval\experiments\EVALUATION\sonnet_smoke_20261210\m2_local\P0003\P_pair\response.txt
