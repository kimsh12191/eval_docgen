"""List undispatched pending work. Marks: <call_dir>/.dispatched, <ws>/.dispatched (S).
   python pending.py [--mark]   (--mark touches .dispatched on everything printed)"""
import json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3]))
from pipelines.m1_semantic.adapter import PendingCall  # noqa: E402
from pipelines.m1_semantic.driver import run  # noqa: E402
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
        try:
            run(ws, "subagent_relay")
        except PendingCall as p:
            req = Path(p.request_path)
            if not (req.parent / ".dispatched").exists() and n < limit:
                print("P", f"{ws.name}/{req.parent.name}"); n += 1
                if mark: (req.parent / ".dispatched").touch()
        except Exception as e:  # noqa: BLE001
            print("ERR", ws.name, repr(e)[:300])
