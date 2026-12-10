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
{{SRC_REGIONS}}

## Generated regions
{{GEN_REGIONS}}

## Output
Output ONLY one JSON object, no prose, no code fence:
{
  "pairs": [{"src": "R1", "gen": "R3", "evidence": "both hold the earner's name, resident number and address"}],
  "unmatched_src": ["R2"],
  "unmatched_gen": [],
  "ambiguous": [{"src": ["R4"], "gen": ["R5", "R6"], "reason": "two tables with the same role"}]
}
