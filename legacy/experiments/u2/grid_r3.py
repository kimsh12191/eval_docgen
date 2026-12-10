"""Round 3 exploration (not pre-registered): deterministic line grid Ĝ (v8 grid2d) on u2 renders, scaled to 1x.
    python experiments/u2/grid_r3.py   -> experiments/u2/results_r3_grid.json
"""
import json, sys, tempfile
from pathlib import Path
from PIL import Image
sys.path.insert(0, str(Path(__file__).parent / "lib"))
import grid2d, structure
structure.LINES = "v8"
B = Path(__file__).parent / "forms"
tmp = Path(tempfile.mkdtemp(prefix="u2grid-", dir=Path.cwd()))
def one(f, v):
    p = tmp / f"{f}_{v}.png"
    if not p.exists():
        im = Image.open(B / f"{f}/{v}_p1.png"); im.resize((im.width // 2, im.height // 2), Image.LANCZOS).save(p)
    return [str(p)]
res = {}
for f in ("pay", "ovs", "wth"):
    res[f] = {}
    for v in ("copy", "restyle", "lightlines", "format", "hide", "shiftscale", "split", "addcol", "reorder", "slotdrop"):
        if (B / f"{f}/{v}_p1.png").exists():
            res[f][v] = round(float(grid2d.score(one(f, "I"), one(f, v))[0]), 4)
    print(f, res[f])
json.dump(res, open(Path(__file__).parent / "results_r3_grid.json", "w"), indent=1)
for p in tmp.glob("*"): p.unlink()
tmp.rmdir()
