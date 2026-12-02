"""Render a control HTML to page PNG(s) + render manifest (data-field id, text, page, bbox normalized to page).
The manifest is what a generator pipeline would emit with its KIE annotation; the evaluator never executes HTML.
    python experiments/u2/render.py --chromium <exe> a.html b.html ...   (writes <stem>_p1.png, <stem>.manifest.json next to html)
"""
import argparse, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "expA" / "tools"))
from render_audit_v5 import run, MARKER, instrument
import subprocess, tempfile
from PIL import Image
SCALE = 2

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
 const blocks=[];roots.forEach((p,i)=>{let kids=[...p.children];
   while(kids.length===1&&kids[0].tagName==='DIV'&&!kids[0].querySelector('h1')===false&&kids[0].style.transform)kids=[...kids[0].children];
   const b=pb[i],W=b[2]-b[0],H=b[3]-b[1];
   kids.forEach(e=>{const r=e.getBoundingClientRect();if(r.width<2||r.height<2)return;
     const h=e.matches('h1,h2,h3,.bf-sec,.sec')?e:e.querySelector('h1,h2,h3,.bf-sec,.sec');
     blocks.push({page:i+1,tag:e.tagName.toLowerCase(),cls:e.className||'',text:(e.innerText||'').trim().slice(0,40),
       heading:e.matches('h1,h2,h3,.bf-sec,.sec')?(e.innerText||'').trim():null,
       has_table:!!e.querySelector('table')||e.tagName==='TABLE',has_h1:e.tagName==='H1'||!!e.querySelector('h1'),
       fields:[...e.querySelectorAll('[data-field]')].map(x=>x.getAttribute('data-field')),
       bbox:[(r.left+scrollX-b[0])/W,(r.top+scrollY-b[1])/H,(r.right+scrollX-b[0])/W,(r.bottom+scrollY-b[1])/H]})})});
 node.textContent=encodeURIComponent(JSON.stringify({pages:pb,fields,blocks}));
}catch(e){node.textContent=encodeURIComponent(JSON.stringify({error:e.stack}))}
document.body.append(node);
""" % json.dumps(MARKER)

def render(exe, html):
    res = run(exe, html, JS)
    if "error" in res: raise RuntimeError(res["error"])
    h = max(b[3] for b in res["pages"])
    with tempfile.TemporaryDirectory(prefix="u2-", dir=Path.cwd()) as d:
        w = Path(d); f = w / "x.html"; png = w / "x.png"
        f.write_text(instrument(html.read_text(encoding="utf-8"), ""), encoding="utf-8")
        subprocess.run([str(exe), "--headless", "--no-sandbox", "--disable-gpu", "--hide-scrollbars", "--no-proxy-server",
                        "--host-resolver-rules=MAP * ~NOTFOUND", f"--force-device-scale-factor={SCALE}", f"--user-data-dir={w/'p'}",
                        f"--window-size=1200,{int(max(1300, h + 40))}", f"--screenshot={png}", f.as_uri()], capture_output=True, timeout=60, check=True)
        im = Image.open(png).convert("RGB")
    pngs = []
    for i, b in enumerate(res["pages"], 1):
        p = html.with_name(f"{html.stem}_p{i}.png"); im.crop(tuple(round(x * SCALE) for x in b)).save(p); pngs.append(p.name)
    seen = {}
    for f in res["fields"]:
        seen[f["id"]] = seen.get(f["id"], 0) + 1
        if seen[f["id"]] > 1: f["id"] = f'{f["id"]}#{seen[f["id"]]}'
    for b in res["blocks"]:
        cnt = {}; out = []
        for k in b["fields"]:
            cnt[k] = cnt.get(k, 0) + 1; out.append(k if cnt[k] == 1 else f"{k}#{cnt[k]}")
        b["fields"] = out
    man = {"html": html.name, "pages": pngs, "page_px": [[round(b[2]-b[0]), round(b[3]-b[1])] for b in res["pages"]],
           "blocks": res["blocks"], "fields": [f | {"bbox": [round(min(1, max(0, v)), 5) for v in f["bbox"]]} for f in res["fields"]]}
    html.with_suffix(".manifest.json").write_text(json.dumps(man, ensure_ascii=False, indent=1), encoding="utf-8")
    return man

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--chromium", required=True, type=Path); ap.add_argument("html", nargs="+", type=Path)
    a = ap.parse_args()
    for h in a.html:
        m = render(a.chromium, h); print(h, len(m["pages"]), "pages", len(m["fields"]), "fields")
