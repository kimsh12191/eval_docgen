# M2 check — confirm differences between the region crops

You are given pairs of region crops: for each region, first the SOURCE crop, then the GENERATED crop, in the order listed below. Look at the images only. Previous readings and scores are not given on purpose.

For each statement, answer:
- `true` if the images clearly show it,
- `false` if the images clearly contradict it,
- `unknown` if you cannot tell from the images.
Do not guess. A blurred or overlapping line is `unknown`.

## Images
- image 1: SOURCE region p1-R1
- image 2: GENERATED counterpart of p1-R1

## Statements
- q1: In region '증명서 발급 및 사업자 인적사항' (source image p1-R1), the generated image shows the label text '부가가치세과세표준증명 (과·면세겸영사업자 포함)', and the source image does not show this text anywhere inside the region. Text of a neighbouring block cut off at the image edge does not count; differences in spacing or punctuation alone do not make it a different text.

## Output
Output ONLY one JSON object, no prose, no code fence, with one answer per statement id and, for each,
where in the crops you saw it (a few words):
{"answers": {"q1": {"answer": "true", "evidence": "row 2 of the generated crop has two cells"}, "q2": {"answer": "unknown", "evidence": "line blurred"}}}


## Images (open each with the Read tool)
- C:\Users\hanati\Desktop\김수현\개발\docgen_eval\html_docgen_eval\work\validation_v3\m2\P0034\crops\src\p1-R1.png
- C:\Users\hanati\Desktop\김수현\개발\docgen_eval\html_docgen_eval\work\validation_v3\m2\P0034\crops\gen\p1-R1.png

## Output
Write ONLY your final answer (the JSON object, no prose, no code fence) to this file with the Write tool:
C:\Users\hanati\Desktop\김수현\개발\docgen_eval\html_docgen_eval\work\validation_v3\m2\P0034\V_p1-R1_1\response.txt
