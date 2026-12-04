"""Render real-form merge/split ladders; reject malformed or moving grids.

No metric is invoked. Frozen manifest is the input boundary for independent reads.
"""
import asyncio, copy, hashlib, importlib.util, json, math, os
from collections import Counter
from pathlib import Path
from statistics import median
from playwright.async_api import async_playwright
from PIL import Image, ImageChops

ROOT = Path(__file__).resolve().parents[1]
REAL = ROOT.parent
spec = importlib.util.spec_from_file_location('native_dom', REAL/'scripts/native_dom.py')
native = importlib.util.module_from_spec(spec)
spec.loader.exec_module(native)
DOCS = [('health_insurance_qualification','t1'),('building_register','t3'),('collateral_agreement','t3')]

JS = r"""
function mutate(p){
 let t=document.querySelector(`table[data-tid="${p.target}"]`),g=grid(t),by=new Map(g.cells.map(c=>[c.id,c]));
 const get=id=>t.querySelector(`[data-cid="${id}"]`);
 let desc=g.cells.map(c=>({...c,el:get(c.id)})), touched=[],text_destinations=[];
 if(p.kind.startsWith('merge')){
  for(let [aid,bid] of p.selection){
   let a=desc.find(c=>c.id===aid),b=desc.find(c=>c.id===bid),aa=a.el,bb=b.el;
   let ai=aa.querySelector('[data-content]')?.firstElementChild,bi=bb.querySelector('[data-content]')?.firstElementChild;
   if(!ai||!bi)throw Error('Missing frozen content wrapper');
   ai.append(p.kind==='merge_horizontal'?document.createTextNode(' '):document.createElement('br'));
   while(bi.firstChild)ai.append(bi.firstChild);
   if(p.kind==='merge_horizontal')aa.colSpan+=bb.colSpan;else aa.rowSpan+=bb.rowSpan;
   bb.remove();touched.push(aid,bid);
  }
 } else {
  let selected=new Set(p.selection);
  if(p.kind==='split_further_horizontal'){
   let cg=t.querySelector(':scope > colgroup'),old=[...cg.children];
   cg.replaceChildren(...old.flatMap(col=>{let a=col.cloneNode(),b=col.cloneNode();a.style.width=b.style.width=(parseFloat(col.style.width)/2)+'px';return [a,b]}));
   desc.forEach(c=>{c.col*=2;c.colspan*=2;c.el.colSpan=c.colspan});
  }
  let result=[];
  for(let c of desc){
   if(!selected.has(c.id)){result.push(c);continue}
   touched.push(c.id);
   let first=true,content=c.el.querySelector('[data-content]').firstElementChild.innerHTML,children=[];
   for(let y=c.row;y<c.row+c.rowspan;y++)for(let x=c.col;x<c.col+c.colspan;x++){
    let el=first?c.el:c.el.cloneNode(true);
    el.querySelector('[data-content]').firstElementChild.replaceChildren();
    if(!first){el.dataset.cid=c.id+'__split_'+y+'_'+x}
    el.rowSpan=el.colSpan=1;
    let child={id:el.dataset.cid,row:y,col:x,rowspan:1,colspan:1,el};result.push(child);children.push(child);first=false;
   }
   let widths=[...t.querySelector(':scope > colgroup').children].map(col=>parseFloat(col.style.width));
   let dest=children.reduce((best,ch)=>widths[ch.col]>widths[best.col]?ch:best,children[0]);
   dest.el.querySelector('[data-content]').firstElementChild.innerHTML=content;
   text_destinations.push({source:c.id,destination:dest.id,row:dest.row,col:dest.col,policy:'widest resulting atomic subcell; topmost tie'});
  }
  // Rebuild rows in logical column order; crossing rowspans are left to native DOM layout.
  [...t.rows].forEach((row,y)=>row.replaceChildren(...result.filter(c=>c.row===y).sort((a,b)=>a.col-b.col).map(c=>c.el)));
 }
 const out=grid(t);if(out.errors.length)throw Error('Invalid native DOM grid '+out.errors.join(';'));
 return {touched:[...new Set(touched)],result_cells:out.cells.filter(c=>touched.some(id=>c.id===id||c.id.startsWith(id+'__split_'))).map(c=>c.id),text_destinations};
}
"""

def save(p,obj):
 p.parent.mkdir(parents=True,exist_ok=True)
 p.write_text(json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf8')

def minimal(a):
 a=copy.deepcopy(a)
 for t in a['tables']:
  if t['errors']:raise ValueError(t['errors'])
  raw=copy.deepcopy({k:t[k] for k in ('rows','cols','slots','cells','x_edges','y_edges')})
  slots=t['slots']; nr,nc=t['rows'],t['cols']
  xs=[[] for _ in range(nc+1)];ys=[[] for _ in range(nr+1)]
  for c in t['cells']:
   r=c['bbox'];xs[c['col']].append(r['x']);xs[c['col']+c['colspan']].append(r['x']+r['width'])
   ys[c['row']].append(r['y']);ys[c['row']+c['rowspan']].append(r['y']+r['height'])
  keepx=[0]+[x for x in range(1,nc) if any(row[x-1]!=row[x] for row in slots)]+[nc]
  keepy=[0]+[y for y in range(1,nr) if any(slots[y-1][x]!=slots[y][x] for x in range(nc))]+[nr]
  if any(not xs[x] for x in keepx) or any(not ys[y] for y in keepy):raise ValueError('Unobserved physical boundary')
  xx=[median(xs[x]) for x in keepx];yy=[median(ys[y]) for y in keepy]
  if any(b<=a for a,b in zip(xx,xx[1:])) or any(b<=a for a,b in zip(yy,yy[1:])):raise ValueError('Non-increasing physical axes')
  t['slots']=[[slots[y][x] for x in keepx[:-1]] for y in keepy[:-1]]
  t['rows'],t['cols']=len(keepy)-1,len(keepx)-1
  for c in t['cells']:
   x0,x1,y0,y1=c['col'],c['col']+c['colspan'],c['row'],c['row']+c['rowspan']
   c.update(col=keepx.index(x0),colspan=keepx.index(x1)-keepx.index(x0),row=keepy.index(y0),rowspan=keepy.index(y1)-keepy.index(y0))
  t['x_edges'],t['y_edges']=xx,yy;t['native_grid']=raw
  t['lattice_note']='Minimal physical atomic lattice; globally invisible same-cell boundaries removed. Cell bboxes are exact DOM measurements.'
 return a

def selections(t,kind):
 cells=t['cells']
 if kind.startswith('merge'):
  used=set();pairs=[]
  for a in cells:
   for b in cells:
    match=(a['row']==b['row'] and a['rowspan']==b['rowspan'] and a['col']+a['colspan']==b['col']) if kind=='merge_horizontal' else (a['col']==b['col'] and a['colspan']==b['colspan'] and a['row']+a['rowspan']==b['row'])
    if match and a['id'] not in used and b['id'] not in used:
     pairs.append([a['id'],b['id']]);used.update((a['id'],b['id']));break
  return pairs
 if kind=='split_original':return [c['id'] for c in cells if c['rowspan']>1 or c['colspan']>1]
 return [c['id'] for c in cells if not c['text'].strip() and c['rowspan']==c['colspan']==1]

def maxdelta(a,b):return max(abs(a[k]-b[k]) for k in a)
def chars(a):return Counter(ch for b in a['blocks'] for ch in b['text'] if not ch.isspace())
def target(a,tid):return next(t for t in a['tables'] if t['id']==tid)
def rel(p):return p.relative_to(ROOT).as_posix()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def outside_pixels(source,candidate,table,page):
 a=Image.open(source).convert('RGB');b=Image.open(candidate).convert('RGB')
 if a.size!=b.size:raise ValueError('Page image dimensions changed')
 d=ImageChops.difference(a,b).convert('L')
 # Pixel coverage of actual table bbox; no additional margin.
 x0=math.floor(table['x']-page['x']);y0=math.floor(table['y']-page['y'])
 x1=math.ceil(table['x']+table['width']-page['x']);y1=math.ceil(table['y']+table['height']-page['y'])
 from PIL import ImageDraw
 ImageDraw.Draw(d).rectangle((x0,y0,x1-1,y1-1),fill=0)
 return {'changed_pixels_outside_table_bbox':sum(v>0 for v in d.getdata()),'table_pixel_coverage':[x0,y0,x1,y1],'page_image_size':list(a.size)}

async def main():
 records=[];rejected=[]
 exe=Path(os.environ['LOCALAPPDATA'])/'ms-playwright/chromium_headless_shell-1248/chrome-headless-shell-win64/chrome-headless-shell.exe'
 async with async_playwright() as pw:
  browser=await pw.chromium.launch(executable_path=str(exe))
  page=await browser.new_page(viewport={'width':1300,'height':1400},device_scale_factor=1)
  for doc,tid in DOCS:
   folder=ROOT/'data'/doc;folder.mkdir(parents=True,exist_ok=True)
   original=REAL/'native_dom'/doc/'baseline.html';html=original.read_text(encoding='utf8')
   await page.set_content(html);await page.evaluate('document.fonts.ready');await page.add_script_tag(content=JS)
   source=minimal(await page.evaluate('audit()'));src=target(source,tid)
   (folder/'source.html').write_text(html,encoding='utf8');save(folder/'source.oracle.json',source)
   await page.locator('.page').screenshot(path=str(folder/'source.png'))
   await page.locator(f'table[data-tid="{tid}"]').screenshot(path=str(folder/'source.table.png'))
   plans=[('merge_horizontal',[1,3,6]),('merge_vertical',[1,3,6])]
   if doc=='building_register':plans.append(('split_original',[1,2]))
   if doc=='collateral_agreement':plans.append(('split_original',[1,3,6]))
   if doc=='health_insurance_qualification':plans.append(('split_further_horizontal',[1,3,6]))
   for kind,levels in plans:
    choices=selections(src,kind)
    split_eligibility=[]
    if kind=='split_original':
     eligible=[]
     for cellid in choices:
      await page.set_content(html);await page.evaluate('document.fonts.ready');await page.add_script_tag(content=JS)
      await page.evaluate('(p)=>mutate(p)',{'target':tid,'kind':kind,'selection':[cellid]})
      probe=await page.evaluate('audit()')
      new_overflow=[c for c in probe['overflow'] if c['cell']==cellid or c['cell'].startswith(cellid+'__split_')]
      split_eligibility.append({'cell':cellid,'readable_without_new_content_overflow':not new_overflow,'overflow':new_overflow})
      if not new_overflow:eligible.append(cellid)
     save(folder/'split_readability_eligibility.json',split_eligibility)
     choices=eligible
    for k in levels:
     ident=f'{doc}__{kind}__k{k}'
     if len(choices)<k:
      rejected.append({'id':ident,'reason':f'Only {len(choices)} disjoint valid operations exist'});continue
     await page.set_content(html);await page.evaluate('document.fonts.ready');await page.add_script_tag(content=JS)
     try:
      log=await page.evaluate('(p)=>mutate(p)',{'target':tid,'kind':kind,'selection':choices[:k]})
      after=minimal(await page.evaluate('audit()'));dst=target(after,tid)
      bboxdelta={key:dst['bbox'][key]-src['bbox'][key] for key in src['bbox']}
      untouched=[]
      for tb in source['tables']:
       at=target(after,tb['id']);lookup={c['id']:c for c in at['cells']}
       for c in tb['cells']:
        if c['id'] not in log['touched']:
         if c['id'] not in lookup:raise ValueError('Untouched cell vanished '+c['id'])
         untouched.append({'id':c['id'],'max_bbox_delta':maxdelta(c['bbox'],lookup[c['id']]['bbox'])})
      block_delta=max((maxdelta(b['bbox'],next(q for q in after['blocks'] if q['id']==b['id'])['bbox']) for b in source['blocks']),default=0)
      if max(abs(v) for v in bboxdelta.values())>.04 or max((c['max_bbox_delta'] for c in untouched),default=0)>.04 or block_delta>.04:raise ValueError('Fixed geometry audit failed '+str(bboxdelta))
      if chars(source)!=chars(after):raise ValueError('Content character multiset changed')
      edited_overflow=[c for c in after['overflow'] if any(c['cell']==cid or c['cell'].startswith(cid+'__split_') for cid in log['touched'])]
      if kind.startswith('split') and edited_overflow:raise ValueError('Split text overflow; reject rather than clip '+str(edited_overflow))
      touchedcells=[c for c in src['cells'] if c['id'] in log['touched']]
      slotcount=sum(c['rowspan']*c['colspan'] for c in touchedcells)
      area=sum(c['bbox']['width']*c['bbox']['height'] for c in touchedcells)
      base=folder/f'{kind}__k{k}'
      candidate_html=base.with_suffix('.html');candidate_oracle=base.with_suffix('.oracle.json');candidate_png=base.with_suffix('.png');table_png=base.with_suffix('.table.png')
      candidate_html.write_text(await page.content(),encoding='utf8');save(candidate_oracle,after)
      await page.locator('.page').screenshot(path=str(candidate_png));await page.locator(f'table[data-tid="{tid}"]').screenshot(path=str(table_png))
      pixel_audit=outside_pixels(folder/'source.png',candidate_png,src['bbox'],source['page'])
      if pixel_audit['changed_pixels_outside_table_bbox']:raise ValueError('Pixels changed outside fixed table bbox '+str(pixel_audit))
      rec={'id':ident,'document':doc,'target':tid,'operation':kind,'direction':{'merge_horizontal':'horizontal','merge_vertical':'vertical','split_original':'original_atomic_subcells','split_further_horizontal':'horizontal'}[kind],'severity_k':k,'selection':choices[:k],**log,'source_physical_cell_count':len(src['cells']),'candidate_physical_cell_count':len(dst['cells']),'touched_source_physical_cell_count':len(log['touched']),'touched_result_physical_cell_count':len(log['result_cells']),'touched_source_slot_count':slotcount,'changed_slot_fraction':slotcount/(src['rows']*src['cols']),'changed_slot_fraction_definition':'Fraction of SOURCE minimal physical lattice slots belonging to any edited original cell; footprint, not count of pairwise topology disagreements.','changed_physical_area_fraction':area/sum(c['bbox']['width']*c['bbox']['height'] for c in src['cells']),'source_grid_shape':[src['rows'],src['cols']],'candidate_grid_shape':[dst['rows'],dst['cols']],'target_bbox_delta':bboxdelta,'outside_bbox_audit':{'max_untouched_cell_bbox_delta':max((c['max_bbox_delta'] for c in untouched),default=0),'max_block_bbox_delta':block_delta,'untouched_cells':untouched,'fixed_geometry_tolerance_px':.04,'passed':True},'content_character_multiset_preserved':True,'overflow_before':source['overflow'],'overflow_after':after['overflow'],'overflow_new_cell_ids':sorted(set(c['cell'] for c in after['overflow'])-set(c['cell'] for c in source['overflow'])),'all_native_grids_valid':True,'source_baseline_sha256':sha(original)}
      rec['outside_bbox_audit']['pixel_audit']=pixel_audit
      rec['split_readability_eligibility']=split_eligibility
      for label,p in [('source_html',folder/'source.html'),('source_png',folder/'source.png'),('source_table_png',folder/'source.table.png'),('source_oracle',folder/'source.oracle.json'),('candidate_html',candidate_html),('candidate_png',candidate_png),('candidate_table_png',table_png),('candidate_oracle',candidate_oracle)]:rec[label]=rel(p)
      records.append(rec);print(ident,src['rows'],src['cols'],'->',dst['rows'],dst['cols'],flush=True)
     except Exception as e:
      rejected.append({'id':ident,'reason':str(e)});print('REJECT',ident,str(e),flush=True)
  await browser.close()
 manifest={'schema_version':1,'kind':'real_existing_html_merge_split_severity_ladders','status':'frozen_before_independent_readings','render_engine':str(exe),'source_note':'Only copied pre-existing native_dom baseline HTML forms; no synthetic labels or data.','minimal_lattice':True,'screenshot_note':'PNG uses unchanged .page; table PNG is exact Playwright table element screenshot, without extra margin.','metrics_note':'No scores computed during construction. Actual scores belong to separate later artifacts.','records':records,'rejected':rejected,'successful_count':len(records),'rejected_count':len(rejected)}
 save(ROOT/'manifest.json',manifest)
 paths=sorted({ROOT/p for rec in records for key,p in rec.items() if key in {'source_html','source_png','source_table_png','source_oracle','candidate_html','candidate_png','candidate_table_png','candidate_oracle'}})
 save(ROOT/'frozen_artifact_hashes.json',{'manifest_sha256':sha(ROOT/'manifest.json'),'files':{rel(p):sha(p) for p in paths},'build_script_sha256':sha(Path(__file__))})
 print(json.dumps({'successful':len(records),'rejected':rejected},ensure_ascii=False))

if __name__=='__main__':asyncio.run(main())

