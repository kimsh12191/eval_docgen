# M2 check — confirm differences between the region crops

You are given pairs of region crops: for each region, first the SOURCE crop, then the GENERATED crop, in the order listed below. Look at the images only. Previous readings and scores are not given on purpose.

For each statement, answer:
- `true` if the images clearly show it,
- `false` if the images clearly contradict it,
- `unknown` if you cannot tell from the images.
Do not guess. A blurred or overlapping line is `unknown`.

## Images
- image 1: SOURCE region p2-R2
- image 2: GENERATED counterpart of p2-R2

## Statements
- q1: In region '미지급 상속예금 확인' (source image p2-R2), the single source cell the cell at row 2, column 6 is divided into 2 separate cells in the generated image: the cell at row 2, column 7; the cell at row 2, column 6.

## Output
Output ONLY one JSON object, no prose, no code fence, with one answer per statement id and, for each,
where in the crops you saw it (a few words):
{"answers": {"q1": {"answer": "true", "evidence": "row 2 of the generated crop has two cells"}, "q2": {"answer": "unknown", "evidence": "line blurred"}}}


## Images (open each with the Read tool)
- C:\Users\hanati\Desktop\김수현\개발\docgen_eval\html_docgen_eval\work\validation_v3\m2\P0022\crops\src\p2-R2.png
- C:\Users\hanati\Desktop\김수현\개발\docgen_eval\html_docgen_eval\work\validation_v3\m2\P0022\crops\gen\p2-R2.png

## Output
Write ONLY your final answer (the JSON object, no prose, no code fence) to this file with the Write tool:
C:\Users\hanati\Desktop\김수현\개발\docgen_eval\html_docgen_eval\work\validation_v3\m2\P0022\V_p2-R2_1\response.txt
