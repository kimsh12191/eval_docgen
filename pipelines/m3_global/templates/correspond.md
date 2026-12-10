# M3 correspondence — the same region in two documents

The pages of a SOURCE document and of a GENERATED document were read independently. For every region you get its id (page-qualified, e.g. p2.r3), page, role, the literal evidence read in it and its parent. Positions and images are not given, on purpose.

## Task
Decide which source region and which generated region are the same functional region.
- Decide only from the literal evidence, the functional meaning and the parent context. Never from position, proximity, order on the page or size; a region that moved, even to another page, is still the same region.
- Repeated headings (two blocks both captioned "합계") need parent context. If the parent does not settle it, put them in `ambiguous`.
- Matches are one-to-one. If one source region was split into several generated regions, or several were merged into one, do not pick one of them: put all of them in `ambiguous` with the reason ("split", "merge").
- A source region with no counterpart goes in `unmatched_src`; a generated region with no counterpart in `unmatched_gen`.
- Every region id appears exactly once across `matches`, `unmatched_src`, `unmatched_gen` and `ambiguous`.

## Source regions
{{SRC_REGIONS}}

## Generated regions
{{GEN_REGIONS}}

## Output
Output ONLY one JSON object, no prose, no code fence:
{
  "matches": [{"src": "p1.r1", "gen": "p1.r2", "evidence": "same caption 소득자 인적사항"}],
  "unmatched_src": [],
  "unmatched_gen": [],
  "ambiguous": [{"src": ["p1.r4"], "gen": ["p1.r5", "p1.r6"], "reason": "split"}]
}
