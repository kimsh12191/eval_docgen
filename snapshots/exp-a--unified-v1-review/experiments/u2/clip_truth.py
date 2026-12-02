"""Ground truth for M3: which annotated values are geometrically clipped by an overflow:hidden ancestor (DOM)."""
import json, sys
from pathlib import Path
sys.path.insert(0, "experiments/u2/lib")
from chromium import run, MARKER
JS = """const node=document.createElement('script');node.type='application/json';node.id=%s;
const out=[...document.querySelectorAll('[data-field]')].map(e=>{const r=document.createRange();r.selectNodeContents(e);const t=r.getBoundingClientRect();
 let a=e.parentElement,clip=false;while(a&&a!==document.body){const cs=getComputedStyle(a);if(cs.overflow!=='visible'||cs.overflowX!=='visible'){const b=a.getBoundingClientRect();
 if(t.right>b.right+0.5||t.bottom>b.bottom+0.5||t.left<b.left-0.5){clip=true;break}}a=a.parentElement}
 return {id:e.getAttribute('data-field'),clipped:clip&&(e.innerText||'').trim().length>0}});
node.textContent=encodeURIComponent(JSON.stringify(out));document.body.append(node);""" % json.dumps(MARKER)
exe = Path("/opt/pw-browsers/chromium-1243/chrome-linux64/chrome"); res = {}
for f in ("pay", "ovs", "emp"):
    for v in ("I", "clip", "stress_I", "stress_clip"):
        r = run(exe, Path(f"experiments/u2/forms/{f}/{v}.html"), JS)
        seen = {}; ids = []
        for x in r:
            seen[x["id"]] = seen.get(x["id"], 0) + 1
            ids.append((x["id"] if seen[x["id"]] == 1 else f'{x["id"]}#{seen[x["id"]]}', x["clipped"]))
        res[f"{f}/{v}"] = sorted(i for i, c in ids if c)
        print(f, v, len(res[f"{f}/{v}"]), res[f"{f}/{v}"][:8])
json.dump(res, open("experiments/u2/clip_truth.json", "w"), indent=1)
