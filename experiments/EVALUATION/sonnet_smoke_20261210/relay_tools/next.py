"""List requests waiting for an answer and not yet dispatched; mark them dispatched. Usage: next.py OUT... """
import sys
from pathlib import Path
out = []
for root in sys.argv[1:]:
    for req in sorted(Path(root).rglob("request.md")):
        d = req.parent
        if not (d / "response.txt").exists() and not (d / ".dispatched").exists():
            (d / ".dispatched").touch()
            out.append(str(req.resolve()))
Path(sys.argv[0]).with_name("next_list.txt").write_text("\n".join(out), encoding="utf-8")
print(len(out))
