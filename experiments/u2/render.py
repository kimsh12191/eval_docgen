"""Render a control HTML to page PNG(s) + render manifest (data-field id, text, page, bbox normalized to page).
The manifest is what a generator pipeline would emit with its KIE annotation; the evaluator never executes HTML.
    python experiments/u2/render.py --chromium <exe> a.html b.html ...   (writes <stem>_p1.png, <stem>.manifest.json next to html)
"""
import argparse, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "expA" / "tools"))
from render_audit_v5 import run, MARKER

JS = """
const node=document.createElement('script');node.type='application/json';node.id=%s;
try{
 const pages=[...document.querySelectorAll('.page')];const roots=pages.length?pages:[document.body];
 const pb=roots.map(p=>{const r=p.getBoundingClientRect();return [r.left+scrollX,r.top+scrollY,r.right+scrollX,r.bottom+scrollY]});
 const fields=[...document.querySelectorAll('[data-field]')].map(e=>{
   const r=e.getBoundingClientRect();const i=Math.max(0,roots.findIndex(p=>p.contains(e)));const b=pb[i];
   const W=b[2]-b[0],H=b[3]-b[1];const cs=getComputedStyle(e);
   return {id:e.getAttribute('data-field'),value:(e.innerText||e.textContent||'').trim(),page:i+1,
     bbox:[(r.left+scrollX-b[0])/W,(r.top+scrollY-b[1])/H,(r.right+scrollX-b[0])/W,(r.bottom+scrollY-b[1])/H],
     declared_hidden:cs.visibility==='hidden'||cs.display==='none'||cs.opacity==='0'}});
 node.textContent=encodeURIComponent(JSON.stringify({pages:pb,fields}));
}catch(e){node.textContent=encodeURIComponent(JSON.stringify({error:e.stack}))}
document.body.append(node);
""" % json.dumps(MARKER)

def render(exe, html):
    res = run(exe, html, JS)
    if "error" in res: raise RuntimeError(res["error"])
    h = max(b[3] for b in res["pages"])
    im = run(exe, html, "", screenshot=True, screen=(1200, int(max(1300, h + 40))))
    pngs = []
    for i, b in enumerate(res["pages"], 1):
        p = html.with_name(f"{html.stem}_p{i}.png"); im.crop(tuple(round(x) for x in b)).save(p); pngs.append(p.name)
    man = {"html": html.name, "pages": pngs, "page_px": [[round(b[2]-b[0]), round(b[3]-b[1])] for b in res["pages"]],
           "fields": [f | {"bbox": [round(min(1, max(0, v)), 5) for v in f["bbox"]]} for f in res["fields"]]}
    html.with_suffix(".manifest.json").write_text(json.dumps(man, ensure_ascii=False, indent=1), encoding="utf-8")
    return man

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--chromium", required=True, type=Path); ap.add_argument("html", nargs="+", type=Path)
    a = ap.parse_args()
    for h in a.html:
        m = render(a.chromium, h); print(h, len(m["pages"]), "pages", len(m["fields"]), "fields")
