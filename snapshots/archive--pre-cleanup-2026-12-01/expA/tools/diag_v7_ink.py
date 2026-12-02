"""Post-hoc diagnostic (not a verdict): table structure with a lighter ink threshold."""
import json, sys
import structure
from evaluate_v7 import table_part
from known_groups_v7 import ROOT
structure.LINES = "v7"
res = {}
for ink in (160, 215):
    structure.INK = ink
    res[ink] = table_part()
for f in res[160]:
    for n in res[160][f]:
        a, b = res[160][f][n]["G"], res[215][f][n]["G"]
        print(f"{f[:14]:14s} {n:11s} G@160 {a if a is None else round(a,3)}  G@215 {b if b is None else round(b,3)}")
json.dump(res, open(ROOT / "results_v7_ink_diag.json", "w"), indent=1, default=str)
