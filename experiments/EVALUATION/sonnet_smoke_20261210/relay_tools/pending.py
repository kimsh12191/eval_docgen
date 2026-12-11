import sys
from pathlib import Path
for root in sys.argv[1:]:
    for req in sorted(Path(root).rglob("request.md")):
        if not (req.parent / "response.txt").exists():
            print(req.resolve())
