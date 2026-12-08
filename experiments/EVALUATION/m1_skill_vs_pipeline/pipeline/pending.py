"""List pending work: P runs advance through driver; S runs lack out/m1.json."""
import json, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
runs = json.loads((HERE.parent / "runs/manifest.json").read_text())["runs"]
rep = int(sys.argv[1]) if len(sys.argv) > 1 else None
for r in runs:
    if rep and r["rep"] != rep:
        continue
    ws = Path(r["workspace"])
    if r["method"] == "S":
        if not (ws / "out/m1.json").exists():
            print("S", ws)
    else:
        out = subprocess.run([sys.executable, str(HERE / "driver.py"), str(ws)],
                             capture_output=True, text=True).stdout.strip()
        if out.startswith("PENDING"):
            print("P", out.split()[1])
        elif not out.startswith("DONE"):
            print("ERR", ws, out)
