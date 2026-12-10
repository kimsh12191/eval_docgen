# M2 check — confirm structural differences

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
Output ONLY one JSON object, no prose, no code fence, with one answer per statement id:
{"answers": {"q1": "true", "q2": "unknown"}}
