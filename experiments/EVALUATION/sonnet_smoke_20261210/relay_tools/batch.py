"""Group request paths into batch files. M2 region reads: one batch per (pair, side); everything else: one per request."""
import sys, re
from pathlib import Path
from collections import OrderedDict
paths = []
for f in sys.argv[2:]:
    p = Path(f)
    if p.exists():
        paths += [l for l in p.read_text(encoding="utf-8").split("\n") if l.strip()]
paths = list(OrderedDict.fromkeys(paths))
groups = OrderedDict()
for l in paths:
    parts = l.replace(chr(92), "/").split("/")
    metric, pair, stage = parts[-4], parts[-3], parts[-2]
    m = re.match(r"R_(src|gen)_", stage)
    key = (metric, pair, m.group(1)) if metric == "m2_local" and m else ((metric, pair, "A") if metric == "m2_local" and stage.startswith("A_") else (metric, pair, stage))
    groups.setdefault(key, []).append(l)
outdir = Path(sys.argv[1]); outdir.mkdir(parents=True, exist_ok=True)
for old in outdir.glob("*.txt"): old.unlink()
for i, (key, ls) in enumerate(groups.items(), 1):
    (outdir / f"b{i:03d}_{'_'.join(key)}.txt").write_text("\n".join(ls), encoding="utf-8")
print(len(paths), "requests in", len(groups), "batches")
