"""H-S2 조작본: 표 서식에서 서로 다른 행의 이웃 칸 두 개를 k 번 합친다 (값은 남김).

    python merge_cells.py expA/data/<form>      -> syn_merge1.html, syn_merge3.html, syn_merge6.html, merge.json
"""
import json, random, sys
from pathlib import Path
from bs4 import BeautifulSoup

d = Path(sys.argv[1])
html = (d / "I.html").read_text(encoding="utf-8")
cand = []
probe = BeautifulSoup(html, "html.parser")
for ri, tr in enumerate(probe.find_all("tr")):
    cells = tr.find_all(["td", "th"], recursive=False)
    if len(cells) >= 3:
        cand.append(ri)
rng = random.Random(d.name)
order = rng.sample(cand, min(6, len(cand)))
log = {}
for k in (1, 3, 6):
    soup = BeautifulSoup(html, "html.parser")
    trs = soup.find_all("tr")
    done = []
    for ri in order[:k]:
        cells = trs[ri].find_all(["td", "th"], recursive=False)
        i = rng.Random(f"{d.name}:{ri}").randrange(len(cells) - 1) if False else (len(cells) - 1) // 2
        a, b = cells[i], cells[i + 1]
        a["colspan"] = str(int(a.get("colspan", 1)) + int(b.get("colspan", 1)))
        for ch in list(b.contents):
            a.append(ch)
        b.decompose()
        done.append(ri)
    (d / f"syn_merge{k}.html").write_text(str(soup), encoding="utf-8")
    log[f"merge{k}"] = done
(d / "merge.json").write_text(json.dumps({"rows": log, "candidates": len(cand)}), encoding="utf-8")
print(d.name, "후보 행", len(cand), log)
