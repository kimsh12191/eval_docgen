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
{"id":"p1-R1","page":1,"kind":"table","role":"결재 확인란","bbox":[655.0,5.0,932.0,76.0],"labels":["인감 또는 본인 확인","담당","책임자","부점장"],"structure":"2x4 grid"}
{"id":"p1-R2","page":1,"kind":"table","role":"피상속인 및 지급구분","bbox":[71.0,306.0,932.0,365.0],"labels":["예금주","생년월일","사망일자","지급구분"],"structure":"2x6 grid"}
{"id":"p1-R3","page":1,"kind":"table","role":"상속재산 내역","bbox":[71.0,398.0,932.0,568.0],"labels":["명의변경","상품명","계좌번호","금액","명의변경","상품명","계좌번호","금액"],"structure":"6x8 grid"}
{"id":"p2-R1","page":2,"kind":"table","role":"공동상속인 위임 내역","bbox":[71.0,208.0,932.0,459.0],"labels":["구분","위임 여부","성명","생년월일","연락처"],"structure":"7x6 grid"}
{"id":"p2-R2","page":2,"kind":"table","role":"미지급 상속예금 확인","bbox":[71.0,554.0,932.0,718.0],"labels":["상품명","계좌번호","예금잔액","미지급사유주1)","상속인 확인"],"structure":"6x6 grid"}
{"id":"p2-R3","page":2,"kind":"table","role":"미지급 확인 직원 서명","bbox":[71.0,765.0,932.0,809.0],"labels":["미지급 확인 (직원 작성용)","확인 담당자","확인 책임자"],"structure":"1x5 grid"}

## Generated regions
{"id":"p1-R1","page":1,"kind":"table","role":"결재 확인란","bbox":[654.0,5.0,934.0,76.0],"labels":["인감 또는 본인 확인","담당","책임자","부점장"],"structure":"2x4 grid"}
{"id":"p1-R2","page":1,"kind":"table","role":"피상속인 인적사항 및 지급구분","bbox":[70.0,305.0,934.0,364.0],"labels":["예금주","생년월일","사망일자","지급구분"],"structure":"2x6 grid"}
{"id":"p1-R3","page":1,"kind":"table","role":"상속재산 내역","bbox":[70.0,397.0,934.0,567.0],"labels":["명의 변경","상품명","계좌번호","금액","명의 변경","상품명","계좌번호","금액"],"structure":"6x8 grid"}
{"id":"p2-R1","page":2,"kind":"table","role":"공동상속인 위임 및 서명","bbox":[70.0,207.0,934.0,459.0],"labels":["구분","위임 여부","성명","생년월일","연락처"],"structure":"7x6 grid"}
{"id":"p2-R2","page":2,"kind":"table","role":"미지급 상속예금 확인","bbox":[70.0,553.0,934.0,717.0],"labels":["상품명","계좌번호","예금잔액","미지급사유주1)","상속인 확인"],"structure":"6x6 grid"}
{"id":"p2-R3","page":2,"kind":"table","role":"직원 확인란","bbox":[70.0,763.0,934.0,807.0],"labels":["미지급 확인 (직원 작성용)","확인 책임자","확인 담당자"],"structure":"1x5 grid"}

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
C:\Users\hanati\Desktop\김수현\개발\docgen_eval\html_docgen_eval\work\validation_v2\m2\P0015\P_pair\response.txt
