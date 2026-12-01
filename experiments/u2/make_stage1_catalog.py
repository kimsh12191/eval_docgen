"""Field catalogs for the stage-1 reference reads: IDs from the I manifest, labels from sources/<form>/truth.json."""
import json, shutil
from pathlib import Path
B = Path(__file__).parent
EXTRA = {"remittance.purpose": "송금사유", "remittance.charge": "수수료부담", "remittance.method": "송금방법"}
for s in ("pay", "ovs", "emp", "wth"):
    t = json.load(open(B / f"sources/{s}/truth.json"))["keys"]
    m = json.load(open(B / f"forms/{s}/I.manifest.json"))
    lab = lambda i: (t.get(i.split("#")[0], {}).get("label") or EXTRA.get(i.split("#")[0]) or i) + (" (두 번째 표기)" if "#" in i else "")
    cat = {"fields": [{"id": x["id"], "label": lab(x["id"])} for x in m["fields"]]}
    (B / f"reads/stage1/catalog_fields_{s}.json").write_text(json.dumps(cat, ensure_ascii=False, indent=1))
    shutil.copy(B / f"forms/{s}/I_p1.png", B / f"blind/ref_{s}.png")
