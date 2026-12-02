import argparse,base64,html,json
from pathlib import Path
E=lambda x:html.escape(str(x if x is not None else ''),quote=True)
def load(p):return json.loads(p.read_text(encoding='utf-8'))
def fmt(x):return '—' if x is None else f'{x:.3f}'
def inside(root,path):
 p=(root/path).resolve();p.relative_to(root.resolve());return p
def picture(root,path,label):
 p=inside(root,path)
 if not p.is_file():return f'<figure><figcaption>{E(label)}</figcaption><p>Missing image</p></figure>'
 mime={'.png':'image/png','.jpg':'image/jpeg','.jpeg':'image/jpeg','.webp':'image/webp'}[p.suffix.lower()]
 return f'<figure><figcaption>{E(label)}</figcaption><img alt="{E(label)}" src="data:{mime};base64,{base64.b64encode(p.read_bytes()).decode()}"></figure>'
def grid(t):
 if not t or not t.get('grid'):return '—'
 g=t['grid'];seen={};cells=[]
 for i,row in enumerate(g):
  for j,v in enumerate(row):seen.setdefault(v,[]).append((i,j))
 for points in seen.values():
  r=min(a for a,b in points);c=min(b for a,b in points);h=max(a for a,b in points)-r+1;w=max(b for a,b in points)-c+1
  cells.append(f'<rect x="{c*24}" y="{r*20}" width="{w*24}" height="{h*20}" fill="#edf2f6" stroke="#64748b" stroke-width=".7"/>')
 return f'<svg class="grid" viewBox="-1 -1 {len(g[0])*24+2} {len(g)*20+2}">'+''.join(cells)+'</svg>'
def build(run,output):
 root=Path(run).resolve();manifest=load(root/'experiment.json');rows=[]
 for c in manifest['cases']:
  p=inside(root,c['scores']);s=load(p) if p.is_file() else None;e=s.get('effective') if s else None
  rows.append((e['geometry']['score'] if e else None,c,s))
 rows.sort(key=lambda r:(r[0] is None,r[0] or 0));summary=[];articles=[]
 for i,(geo,c,s) in enumerate(rows):
  e=s.get('effective') if s else None;top=e['topology']['score'] if e else None;upper=e['geometry']['upper'] if e else None
  title=E(c.get('source_name',c['id']))+' · '+E(c['id']);anchor=f'case-{i}'
  summary.append(f'<tr><td><a href="#{anchor}">{title}</a></td><td>{fmt(top)}</td><td>{fmt(geo)}</td><td>{fmt(upper)}</td><td>{E(e["scope"] if e else c.get("status","not_run"))}</td></tr>')
  d=inside(root,c['scores']).parent
  a={t['id']:t for t in load(d/'original_grid.json')['tables']} if (d/'original_grid.json').exists() else {}
  b={t['id']:t for t in load(d/'generated_grid.json')['tables']} if (d/'generated_grid.json').exists() else {}
  details=[]
  if e:
   for k,v in sorted(e['tables'].items(),key=lambda x:(x[1]['geometry'] is None,x[1]['geometry'] or 0)):
    details.append(f'<tr><td>{E(k)}</td><td>{grid(a.get(k))}</td><td>{grid(b.get(k))}</td><td>{fmt(v["topology"])}</td><td>{fmt(v["geometry"])}</td><td>{E(v["status"])} {E(v.get("evidence"))}</td></tr>')
  else:details.append('<tr><td colspan="6">Not evaluated. Check run status and logs.</td></tr>')
  hp=inside(root,c['html']);link=f'<p><a download="generated.html" href="data:application/octet-stream;base64,{base64.b64encode(hp.read_bytes()).decode()}">Download generated HTML</a></p>' if hp.is_file() else ''
  articles.append(f'<article id="{anchor}"><h2>{title}</h2><p class="score">Topology {fmt(top)} | Geometry {fmt(geo)}–{fmt(upper)} | Coverage {fmt(e["geometry"]["coverage"] if e else None)} | Damage {E(e["confirmed_damage_count"] if e else None)}</p><div class="pair">{picture(root,c["original"],"Original")}{picture(root,c["generated"],"Generated render")}</div>{link}<table><tr><th>Table</th><th>Original grid</th><th>Generated grid</th><th>Top.</th><th>Geo.</th><th>Evidence / state</th></tr>{"".join(details)}</table></article>')
 css='body{margin:auto;max-width:1250px;padding:20px;font:15px/1.5 system-ui,sans-serif;background:#f3f5f8;color:#172334}article,section{padding:20px;background:white;border:1px solid #d6dce5;margin:20px 0}table{border-collapse:collapse;width:100%;font-size:13px}td,th{border-bottom:1px solid #dce2e9;padding:8px;text-align:left}th{background:#edf1f5}.pair{display:grid;grid-template-columns:1fr 1fr;gap:12px}figure{margin:0;min-width:0}img{width:100%;height:auto;border:1px solid #d6dce5}.grid{width:100%;max-width:150px;max-height:120px}.score{font-size:20px;font-weight:600}'
 doc=f'<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src &#39;none&#39;; style-src &#39;unsafe-inline&#39;; img-src data:;"><title>Offline M4 comparison</title><style>{css}</style></head><body><h1>M4 comparison</h1><p>Generator: {E(manifest.get("generator_model"))} · Reader: {E(manifest.get("reader_model"))}</p><p>Experimental. Separate Topology and Geometry; damage/missing zero, uncertainty no lower-bound credit. Partial scope is not full-document score.</p><section><h2>Lowest scores first</h2><table><tr><th>Case</th><th>Topology</th><th>Geometry lower</th><th>Geometry upper</th><th>Scope / state</th></tr>{"".join(summary)}</table></section>{"".join(articles)}</body></html>'
 Path(output).write_text(doc,encoding='utf-8');return len(rows)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--run',required=True);p.add_argument('--output');a=p.parse_args();out=a.output or str(Path(a.run)/'report.html');print(f'{build(a.run,out)} cases: {out}')
