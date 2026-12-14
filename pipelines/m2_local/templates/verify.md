# M2 check — confirm differences between the region crops

You are given pairs of region crops: for each region, first the SOURCE crop, then the GENERATED crop, in the order listed below. Look at the images only. Previous readings and scores are not given on purpose.

For each statement, answer:
- `true` if the images clearly show it,
- `false` if the images clearly contradict it,
- `unknown` if you cannot tell from the images.
Do not guess. A blurred or overlapping line is `unknown`.

## Images
{{IMAGES}}

## Statements
{{STATEMENTS}}

## Output
Output ONLY one JSON object, no prose, no code fence, with one answer per statement id and, for each,
where in the crops you saw it (a few words):
{"answers": {"q1": {"answer": "true", "evidence": "row 2 of the generated crop has two cells"}, "q2": {"answer": "unknown", "evidence": "line blurred"}}}
