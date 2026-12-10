# M2 within-region correspondence — labels and grid boundaries

You are given two crops of the same region: image 1 is the SOURCE region, image 2 is the GENERATED region. Role: {{ROLE}}. Each was read independently; the readings are below (coordinates are 0–1000 within each crop).

## Source reading
{{SRC_READ}}

## Generated reading
{{GEN_READ}}

## 1. Labels
Pair source labels with generated labels that are the **same field** (same meaning, usually the same or equivalent text). Use the label text and what the field is for, not its position. Each label is used at most once. Leave a label out if it has no counterpart.

## 2. Grid boundaries
Pair the vertical boundaries (`x_edges`, numbered from 0 at the left) of the source with those of the generated region that are **the same separator** in the form — the line that separates the same columns/fields on both sides. Do the same for horizontal boundaries (`y_edges`, numbered from 0 at the top).
- The outer boundaries always pair: first with first, last with last.
- Pairs must keep order: if source edge i pairs with generated edge j, a later source edge can only pair with a later generated edge.
- Leave an edge unpaired if that separator does not exist on the other side (for example a column was merged away or a new split was added).
- Justify with visible evidence: which columns/rows the separator divides, header texts on each side. Equal numbers of edges are NOT evidence by themselves. Never choose pairs to make the two grids look more similar.
- If either side is not a grid, or you cannot establish the correspondence with evidence, output `"axes": null` and explain in `axes_unresolved`.

## Output
Output ONLY one JSON object, no prose, no code fence:
{
  "labels": [["l1", "l2"], ["l2", "l5"]],
  "axes": {
    "x": [[0, 0], [1, 1], [3, 2]],
    "y": [[0, 0], [2, 1]],
    "evidence": "column '성명' boundary and the right border correspond; source vertical edge 2 has no counterpart"
  },
  "axes_unresolved": ""
}
Each pair is [source index or id, generated index or id].
