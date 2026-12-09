"""List undispatched pending work. Marks: <call_dir>/.dispatched, <ws>/.dispatched (S).
   python pending.py [--mark]   (--mark touches .dispatched on everything printed)"""
import json, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
runs = json.loads((HERE.parent / "runs/manifest.json").read_text())["runs"]
mark = "--mark" in sys.argv
limit = int(next((a.split("=")[1] for a in sys.argv if a.startswith("--limit=")), 999))
n = 0
for r in runs:
    ws = Path(r["workspace"])
    if r["method"] == "S":
        if not (ws / "out/m1.json").exists() and not (ws / ".dispatched").exists() and n < limit:
            print("S", ws.name); n += 1
            if mark: (ws / ".dispatched").touch()
    else:
        out = subprocess.run([sys.executable, str(HERE.parents[3] / "pipelines" / "m1_semantic" / "driver.py"), str(ws)],
                             capture_output=True, text=True)
        o = out.stdout.strip()
        if o.startswith("PENDING"):
            req = Path(o.split()[1])
            if not (req.parent / ".dispatched").exists() and n < limit:
                print("P", f"{ws.name}/{req.parent.name}"); n += 1
                if mark: (req.parent / ".dispatched").touch()
        elif not o.startswith("DONE"):
            print("ERR", ws.name, o, out.stderr[-300:])
