# M2 region correspondence — which source region is which generated region

You are given, as text only, the regions independently found in a SOURCE document and in a GENERATED document: for each region its page, kind, role, position on the page (bbox, page-normalized 0–1000), the label texts read inside it and its grid shape. No images are given.

## Task
Pair each source region with the generated region that serves **the same purpose** (same role and same kind of content). Decide by meaning: the role, the labels it contains and its place in the document's logical order (page and reading order).
- Do NOT pair regions merely because they are at a similar position or have a similar size. A region that moved to another place is still the same region.
- One source region pairs with at most one generated region and vice versa.
- If a source region has no counterpart, list it in `unmatched_src`; a generated region with no counterpart goes in `unmatched_gen`.
- If you cannot decide between candidates, put the case in `ambiguous` instead of guessing; those regions are left out of every list above.
- Every region id appears exactly once across `pairs`, `unmatched_*` and `ambiguous`.

## Source regions
{"id":"p1-R1","page":1,"kind":"table","role":"근로자 인적사항","bbox":[52.0,68.0,948.0,140.0],"labels":["성명","생년월일","사번","부서","직급"],"structure":"3x6 grid"}
{"id":"p1-R2","page":1,"kind":"table","role":"급여 지급 및 공제 내역","bbox":[52.0,441.0,948.0,731.0],"labels":["지급","공제","임금 항목","지급 금액(원)","공제 항목","공제 금액(원)","매월 지급","격월 또는 부정기 지급","지급액 계","공제액 계","실수령액(원)"],"structure":"13x5 grid"}
{"id":"p1-R3","page":1,"kind":"table","role":"근태 내역","bbox":[52.0,745.0,948.0,817.0],"labels":["근로일수","총 근로시간수","연장근로시간수","야간근로시간수","휴일근로시간수","통상시급(원)","가족수"],"structure":"3x7 grid"}

## Generated regions
{"id":"p1-R1","page":1,"kind":"table","role":"급여 세부 내역(지급 및 공제)","bbox":[52.0,441.0,948.0,732.0],"labels":["급여 세부 내역","지급","공제","임금 항목","지급 금액(원)","공제 항목","공제 금액(원)","매월 지급","격월 또는 부정기 지급","지급액 계","공제액 계","실수령액(원)"],"structure":"13x5 grid"}
{"id":"p1-R2","page":1,"kind":"table","role":"근태 내역","bbox":[52.0,745.0,948.0,818.0],"labels":["근태 내역","근로일수","총 근로시간수","연장근로시간수","야간근로시간수","휴일근로시간수","통상시급(원)","가족수"],"structure":"3x7 grid"}

## Output
Output ONLY one JSON object, no prose, no code fence:
{
  "pairs": [{"src": "p1-R1", "gen": "p1-R3", "evidence": "both hold the earner's name, resident number and address"}],
  "unmatched_src": ["p1-R2"],
  "unmatched_gen": [],
  "ambiguous": [{"src": ["p2-R1"], "gen": ["p2-R1", "p2-R2"], "reason": "two tables with the same role"}]
Use the region ids exactly as listed above.
}


## Images (open each with the Read tool)


## Output
Write ONLY your final answer (the JSON object, no prose, no code fence) to this file with the Write tool:
C:\Users\hanati\Desktop\김수현\개발\docgen_eval\html_docgen_eval\work\validation_v2\m2\P0014\P_pair\response.txt
