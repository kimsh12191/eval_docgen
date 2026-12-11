# M2 region correspondence — which source region is which generated region

You are given the page images of a SOURCE document (first 2 image(s)) and a GENERATED document (the remaining 3 image(s)), and the regions independently found in each, with their roles and label texts.

## Task
Pair each source region with the generated region that serves **the same purpose** (same role and same kind of content). Decide by meaning: the role, the labels it contains, its place in the document's logical order, captions and headings.
- Do NOT pair regions merely because they are at a similar position or have a similar size. A region that moved to another place is still the same region.
- One source region pairs with at most one generated region and vice versa.
- If a source region has no counterpart, list it in `unmatched_src`; a generated region with no counterpart goes in `unmatched_gen`.
- If you cannot decide between candidates, put the case in `ambiguous` instead of guessing; those regions are left out of every list above.
- Every region id appears exactly once across `pairs`, `unmatched_*` and `ambiguous`.

## Source regions
{"id":"R1","page":1,"kind":"table","role":"결재란","bbox":[645.0,3.0,925.0,78.0],"labels":["인감 또는 본인 확인","담당","책임자","부점장"],"structure":"2x4 grid"}
{"id":"R2","page":1,"kind":"table","role":"피상속인 정보 및 지급구분","bbox":[70.0,300.0,925.0,362.0],"labels":["예금주","생년월일","사망일자","지급구분"],"structure":"2x6 grid"}
{"id":"R3","page":1,"kind":"table","role":"상속재산 상품 내역","bbox":[70.0,392.0,925.0,562.0],"labels":["명의변경","상품명","계좌번호","금액","명의변경","상품명","계좌번호","금액"],"structure":"6x8 grid"}
{"id":"R4","page":2,"kind":"table","role":"상속인 전원 표시 및 위임 여부","bbox":[70.0,204.0,925.0,453.0],"labels":["-","구분","위임 여부","성명","생년월일","연락처"],"structure":"7x6 grid"}
{"id":"R5","page":2,"kind":"table","role":"미지급 상속예금 내역","bbox":[70.0,546.0,925.0,708.0],"labels":["-","상품명","계좌번호","예금잔액","미지급사유주1)","상속인 확인"],"structure":"6x6 grid"}
{"id":"R6","page":2,"kind":"table","role":"미지급 확인 직원 서명","bbox":[70.0,755.0,925.0,800.0],"labels":["미지급 확인 (직원 작성용)","확인 담당자","확인 책임자"],"structure":"1x5 grid"}

## Generated regions
{"id":"R1","page":1,"kind":"table","role":"결재란","bbox":[650.0,10.0,930.0,167.0],"labels":["인감 또는 본인 확인","담당","책임자","부점장"],"structure":"2x4 grid"}
{"id":"R2","page":1,"kind":"table","role":"피상속인 인적사항 및 지급구분","bbox":[70.0,668.0,930.0,797.0],"labels":["예금주","생년월일","사망일자","지급구분"],"structure":"2x6 grid"}
{"id":"R3","page":2,"kind":"table","role":"상속재산 내역","bbox":[70.0,157.0,930.0,392.0],"labels":["명의 변경","상품명","계좌번호","금액","명의 변경","상품명","계좌번호","금액"],"structure":"6x8 grid"}
{"id":"R4","page":3,"kind":"table","role":"공동상속인 위임 및 서명","bbox":[70.0,205.0,930.0,456.0],"labels":["구분","위임 여부","성명","생년월일","연락처"],"structure":"7x6 grid"}
{"id":"R5","page":3,"kind":"table","role":"미지급 상속예금 확인 내역","bbox":[70.0,548.0,930.0,712.0],"labels":["상품명","계좌번호","예금잔액","미지급사유주1)","상속인 확인"],"structure":"6x6 grid"}
{"id":"R6","page":3,"kind":"table","role":"미지급 확인 담당자 및 책임자","bbox":[70.0,756.0,930.0,802.0],"labels":["미지급 확인 (직원 작성용)","확인 담당자","확인 책임자"],"structure":"1x5 grid"}

## Output
Output ONLY one JSON object, no prose, no code fence:
{
  "pairs": [{"src": "R1", "gen": "R3", "evidence": "both hold the earner's name, resident number and address"}],
  "unmatched_src": ["R2"],
  "unmatched_gen": [],
  "ambiguous": [{"src": ["R4"], "gen": ["R5", "R6"], "reason": "two tables with the same role"}]
}


## Images (open each with the Read tool)
- C:\Users\hanati\Desktop\김수현\개발\docgen_eval\html_docgen_eval\datasets\m1_controlled_v41\src\P0004\p01.png
- C:\Users\hanati\Desktop\김수현\개발\docgen_eval\html_docgen_eval\datasets\m1_controlled_v41\src\P0004\p02.png
- C:\Users\hanati\Desktop\김수현\개발\docgen_eval\html_docgen_eval\datasets\m1_controlled_v41\gen\P0004\p01.png
- C:\Users\hanati\Desktop\김수현\개발\docgen_eval\html_docgen_eval\datasets\m1_controlled_v41\gen\P0004\p02.png
- C:\Users\hanati\Desktop\김수현\개발\docgen_eval\html_docgen_eval\datasets\m1_controlled_v41\gen\P0004\p03.png

## Output
Write ONLY your final answer (the JSON object, no prose, no code fence) to this file with the Write tool:
C:\Users\hanati\Desktop\김수현\개발\docgen_eval\html_docgen_eval\experiments\EVALUATION\sonnet_smoke_20261210\m2_local\P0004\P_pair\response.txt
