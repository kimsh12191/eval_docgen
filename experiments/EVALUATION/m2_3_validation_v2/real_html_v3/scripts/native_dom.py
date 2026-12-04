"""Actual HTML DOM perturbations. DOM audits are privileged oracle data only."""
import asyncio, json, os, hashlib
from collections import Counter
from pathlib import Path
from playwright.async_api import async_playwright

ROOT=Path(__file__).resolve().parents[1]
SOURCES=ROOT.parent/'sources'
OUT=ROOT/'native_dom'
DOCS=['health_insurance_qualification','family_relation_certificate','building_register','corporate_registry','collateral_agreement']
OPS=['values_only','merge_columns','merge_rows','delete_row','delete_column','move_table','swap_tables','reorder_table_sections','swap_body_contents']
JS=r"""
const rect=e=>{let r=e.getBoundingClientRect();return {x:r.x,y:r.y,width:r.width,height:r.height}};
const edges=a=>[...new Set(a.map(x=>Math.round(x*64)/64))].sort((a,b)=>a-b);
function grid(t){
 let rows=[...t.rows], cells=[], slots=[], errors=[];
 rows.forEach((r,ri)=>{slots[ri]??=[];let ci=0; [...r.cells].forEach(c=>{
  while(slots[ri][ci])ci++; let rs=c.rowSpan,cs=c.colSpan,id=c.dataset.cid;
  if(rs<1||cs<1||ri+rs>rows.length)errors.push('invalid span '+id);
  for(let y=ri;y<ri+rs;y++){slots[y]??=[];for(let x=ci;x<ci+cs;x++){if(slots[y][x])errors.push('overlap');slots[y][x]=id}}
  cells.push({id,row:ri,col:ci,rowspan:rs,colspan:cs,bbox:rect(c),text:c.textContent});ci+=cs;
 })});let n=Math.max(...slots.map(r=>r.length));if(slots.some(r=>r.length!==n||Array.from({length:n},(_,i)=>r[i]).some(x=>!x)))errors.push('ragged');
 return {id:t.dataset.tid,bbox:rect(t),owner_block:t.closest('[data-bid]')?.dataset.bid,parent_context:{tag:t.parentElement.tagName,classes:t.parentElement.className,bbox:rect(t.parentElement),overflow:getComputedStyle(t.parentElement).overflow},rows:rows.length,cols:n,slots,cells,x_edges:edges(cells.flatMap(c=>[c.bbox.x,c.bbox.x+c.bbox.width])),y_edges:edges(cells.flatMap(c=>[c.bbox.y,c.bbox.y+c.bbox.height])),errors};
}
function audit(){return {page:rect(document.querySelector('.page')),blocks:[...document.querySelector('.page').children].filter(e=>e.dataset.bid).map(e=>({id:e.dataset.bid,bbox:rect(e),text:e.textContent})),tables:[...document.querySelectorAll('table')].map(grid),overflow:[...document.querySelectorAll('[data-content]')].filter(e=>e.scrollWidth>e.clientWidth+1||e.scrollHeight>e.clientHeight+1).map(e=>({cell:e.parentElement.dataset.cid,scrollWidth:e.scrollWidth,clientWidth:e.clientWidth,scrollHeight:e.scrollHeight,clientHeight:e.clientHeight}))}}
function freeze(){
 let page=document.querySelector('.page'),pr=rect(page),blocks=[...page.children].filter(e=>getComputedStyle(e).display!=='none'&&rect(e).width>0).map((e,i)=>({e,b:rect(e),id:'b'+i}));
 let tables=[...document.querySelectorAll('table')];tables.forEach((t,i)=>{t.dataset.tid='t'+i;[...t.rows].forEach((r,j)=>[...r.cells].forEach((c,k)=>c.dataset.cid=`t${i}r${j}c${k}`))});
 window.originalAudit=audit();let measurements=tables.map(t=>({t,g:grid(t),borders:Object.fromEntries(['Top','Bottom','Left','Right'].map(side=>['border'+side,getComputedStyle(t)['border'+side]])),rh:[...t.rows].map(r=>rect(r).height),styles:[...t.querySelectorAll('th,td')].filter(c=>c.closest('table')===t).map(c=>({c,p:getComputedStyle(c).padding,v:getComputedStyle(c).verticalAlign}))}));
 blocks.forEach(({e,b,id})=>{e.dataset.bid=id;Object.assign(e.style,{position:'absolute',left:(b.x-pr.x)+'px',top:(b.y-pr.y)+'px',width:b.width+'px',height:b.height+'px',margin:'0',boxSizing:'border-box'})});
 measurements.forEach(({t,g,borders,rh,styles})=>{
  if(g.errors.length)throw Error('reject original grid '+g.id+': '+g.errors);
  Object.assign(t.style,borders);t.style.tableLayout='fixed';t.style.width=g.bbox.width+'px';t.style.height=g.bbox.height+'px';
  t.querySelectorAll(':scope > colgroup').forEach(x=>x.remove());let cg=document.createElement('colgroup');
  // Use logical column boundaries, including tables with spanning header cells.
  let xx=Array(g.cols+1).fill(null);g.cells.forEach(c=>{xx[c.col]=c.bbox.x;xx[c.col+c.colspan]=c.bbox.x+c.bbox.width});
  if(xx.some(x=>x===null))throw Error('unresolved column edge');
  for(let i=0;i<g.cols;i++){let col=document.createElement('col');col.style.width=(xx[i+1]-xx[i])+'px';cg.append(col)}t.prepend(cg);
  [...t.rows].forEach((r,i)=>{r.style.height=rh[i]+'px';[...r.cells].forEach(c=>{c.style.removeProperty('width');c.removeAttribute('width')})});
  styles.forEach(({c,p,v})=>{let w=document.createElement('div'),inner=document.createElement('div');w.dataset.content='1';while(c.firstChild)inner.append(c.firstChild);w.append(inner);Object.assign(w.style,{position:'absolute',inset:'0',padding:p,boxSizing:'border-box',display:'flex',flexDirection:'column',justifyContent:v==='middle'?'center':v==='bottom'?'flex-end':'flex-start'});c.append(w);Object.assign(c.style,{position:'relative',padding:'0',height:'0',overflow:'visible'})});
 });return audit();
}
function change(op){
 let ts=[...document.querySelectorAll('table')], gs=ts.map(grid),idx=gs.map((g,i)=>({g,i})).filter(({g})=>g.rows>=2&&g.cols>=2&&!g.errors.length).sort((a,b)=>b.g.cells.length-a.g.cells.length)[0]?.i, t=ts[idx],g=gs[idx];
 if(!t)return {supported:false,reason:'No valid multirow multicolumn table'};
 let log={supported:true,target:g.id,operation:op};const get=id=>document.querySelector(`[data-cid="${id}"]`);
 if(op==='values_only'){
  let cs=g.cells.filter(c=>get(c.id).tagName==='TD'&&c.text.trim()&&c.rowspan===1&&c.colspan===1),pair=null;
  for(let a of cs)for(let b of cs)if(a.id!==b.id&&a.text!==b.text&&Math.abs(a.bbox.width-b.bbox.width)<.1&&Math.abs(a.bbox.height-b.bbox.height)<.1){pair=[a,b];break}
  if(!pair){for(let a of cs)for(let b of cs)if(a.id!==b.id&&a.text!==b.text){pair=[a,b];break}}
  if(!pair)return {supported:false,reason:'No unequal existing data values'};
  let [a,b]=pair,aa=get(a.id).firstElementChild,bb=get(b.id).firstElementChild,html=aa.innerHTML;aa.innerHTML=bb.innerHTML;bb.innerHTML=html;log.cells=[a.id,b.id];log.method='Exchange existing unequal data values; no synthetic text';
 }else if(op==='merge_columns'||op==='merge_rows'){
  let pair=null;for(let a of g.cells)for(let b of g.cells){let match=op==='merge_columns'?a.row===b.row&&a.rowspan===b.rowspan&&a.col+a.colspan===b.col:a.col===b.col&&a.colspan===b.colspan&&a.row+a.rowspan===b.row;if(match&&a.text.trim()&&b.text.trim()){pair=[a,b];break}}
  if(!pair)return {supported:false,reason:'No rectangular adjacent nonempty cells'};
  let [a,b]=pair,aa=get(a.id),bb=get(b.id),ai=aa.firstElementChild.firstElementChild,bi=bb.firstElementChild.firstElementChild;ai.append(op==='merge_columns'?document.createTextNode(' '):document.createElement('br'));while(bi.firstChild)ai.append(bi.firstChild);
  if(op==='merge_columns')aa.colSpan+=bb.colSpan;else aa.rowSpan+=bb.rowSpan;bb.remove();log.cells=[a.id,b.id];log.contents='Both original contents retained in survivor; horizontal space or vertical br separator';
 }else if(op==='delete_row'){
  let row=[...Array(g.rows).keys()].reverse().find(r=>g.cells.some(c=>c.row===r&&c.text.trim())&&g.cells.filter(c=>c.row<=r&&c.row+c.rowspan>r).every(c=>c.row===r&&c.rowspan===1));
  if(row===undefined)return {supported:false,reason:'No row free of crossing rowspans'};log.deleted=g.cells.filter(c=>c.row===row);t.rows[row].remove();t.style.height=g.bbox.height+'px';
 }else if(op==='delete_column'){
  let col=[...Array(g.cols).keys()].reverse().find(k=>g.cells.filter(c=>c.col<=k&&c.col+c.colspan>k).every(c=>c.col===k&&c.colspan===1));
  if(col===undefined)return {supported:false,reason:'No column free of spanning cells; reject rather than repair'};let cg=t.querySelector('colgroup'),oldsum=[...cg.children].reduce((s,c)=>s+parseFloat(c.style.width),0);log.deleted=g.cells.filter(c=>c.col===col);log.deleted.forEach(c=>get(c.id).remove());cg.children[col].remove();let cols=[...cg.children],sum=cols.reduce((s,c)=>s+parseFloat(c.style.width),0);cols.forEach(c=>c.style.width=(parseFloat(c.style.width)*oldsum/sum)+'px');
 }else if(op==='move_table'){
  const page=rect(document.querySelector('.page')),blocks=[...document.querySelector('.page').children].filter(e=>e.dataset.bid),overlap=(a,b)=>Math.min(a.x+a.width,b.x+b.width)>Math.max(a.x,b.x)-4&&Math.min(a.y+a.height,b.y+b.height)>Math.max(a.y,b.y)-4;
  let choice=null;
  for(let entry of gs.map((g,i)=>({g,i})).sort((a,b)=>b.g.bbox.width*b.g.bbox.height-a.g.bbox.width*a.g.bbox.height)){
   let el=ts[entry.i],r=entry.g.bbox,obstacles=[...blocks.filter(b=>b!==el&&!b.contains(el)).map(rect),...ts.filter(b=>b!==el&&!b.contains(el)&&!el.contains(b)).map(rect)];
   // A table can be nested beside title/signature text. Preserve those actual text boxes too.
   let walker=document.createTreeWalker(document.querySelector('.page'),NodeFilter.SHOW_TEXT);while(walker.nextNode()){let node=walker.currentNode;if(!node.textContent.trim()||el.contains(node)||node.parentElement.closest('style,script'))continue;let range=document.createRange();range.selectNodeContents(node);for(let rr of range.getClientRects())if(rr.width&&rr.height)obstacles.push({x:rr.x,y:rr.y,width:rr.width,height:rr.height})}
   for(let ancestor=el.parentElement;ancestor&&ancestor!==document.querySelector('.page');ancestor=ancestor.parentElement){let ar=rect(ancestor),st=getComputedStyle(ancestor);for(let [edge,width] of [['Top',ar.width],['Bottom',ar.width],['Left',ar.height],['Right',ar.height]]){let bw=parseFloat(st['border'+edge+'Width']);if(bw>0)obstacles.push(edge==='Top'?{x:ar.x,y:ar.y,width,height:bw}:edge==='Bottom'?{x:ar.x,y:ar.y+ar.height-bw,width,height:bw}:edge==='Left'?{x:ar.x,y:ar.y,width:bw,height:width}:{x:ar.x+ar.width-bw,y:ar.y,width:bw,height:width})}}
   for(let frame of document.querySelectorAll('.page div')){if(frame.closest('table')||el.contains(frame))continue;let ar=rect(frame),st=getComputedStyle(frame);for(let edge of ['Top','Bottom','Left','Right']){let bw=parseFloat(st['border'+edge+'Width']);if(bw<=0)continue;obstacles.push(edge==='Top'?{x:ar.x,y:ar.y,width:ar.width,height:bw}:edge==='Bottom'?{x:ar.x,y:ar.y+ar.height-bw,width:ar.width,height:bw}:edge==='Left'?{x:ar.x,y:ar.y,width:bw,height:ar.height}:{x:ar.x+ar.width-bw,y:ar.y,width:bw,height:ar.height})}}
   let poses=[],ys=[r.y],xs=[r.x];for(let y=page.y+20;y+r.height<=page.y+page.height-20;y+=8)ys.push(y);for(let x=page.x+20;x+r.width<=page.x+page.width-20;x+=8)xs.push(x);let parent=rect(el.parentElement),nested=el.parentElement!==document.querySelector('.page');for(let y of ys)for(let x of xs){let q={x,y,width:r.width,height:r.height},distance=Math.hypot(x-r.x,y-r.y),insideParent=!nested||(q.x>=parent.x&&q.y>=parent.y&&q.x+q.width<=parent.x+parent.width+.1&&q.y+q.height<=parent.y+parent.height+.1);if(distance>=120&&insideParent&&!obstacles.some(b=>overlap(q,b)))poses.push({x,y,distance})}
   poses.sort((a,b)=>b.distance-a.distance);if(poses.length){choice={el,g:entry.g,...poses[0]};break}
  }
  if(!choice)return {supported:false,reason:'No substantial relocation (>=120px) available inside unchanged page without overlapping fixed document blocks'};
  let dx=choice.x-choice.g.bbox.x,dy=choice.y-choice.g.bbox.y;choice.el.style.transform=`translate(${dx}px,${dy}px)`;log.target=choice.g.id;log.translation=[dx,dy];log.method='Substantial relocation into measured blank page space; 4px clearance from other fixed blocks and tables';
 }else if(op==='swap_tables'){
  let j=gs.findIndex((b,i)=>i!==idx&&!ts[i].contains(t)&&!t.contains(ts[i]));if(j<0)return {supported:false,reason:'No independent second table'};let b=gs[j];t.style.transform=`translate(${b.bbox.x-g.bbox.x}px,${b.bbox.y-g.bbox.y}px)`;ts[j].style.transform=`translate(${g.bbox.x-b.bbox.x}px,${g.bbox.y-b.bbox.y}px)`;log.targets=[g.id,b.id];log.note='Origins exchanged; each table retains its own width and height';
 }else if(op==='reorder_table_sections'){
  let page=document.querySelector('.page'),children=[...page.children].filter(e=>e.dataset.bid),topTables=children.filter(e=>e.tagName==='TABLE'),first=topTables[0],second=topTables[1];
  if(document.querySelector('table.fm')&&topTables.length>=3){first=topTables[1];second=topTables[2]}
  if(!first||!second)return {supported:false,reason:'No pair of top-level table sections'};
  let i=children.indexOf(first),j=children.indexOf(second),group2=children.slice(i+1,j+1),r1=rect(first),r2=rect(second),g2top=Math.min(...group2.map(e=>rect(e).y)),g2bottom=Math.max(...group2.map(e=>rect(e).y+rect(e).height)),gap=g2top-r1.y-r1.height;
  if(gap < -.1)return {supported:false,reason:'Original selected section groups overlap; reject clean reorder'};
  let dy2=r1.y-g2top,dy1=g2bottom-g2top+gap;
  group2.forEach(e=>{e.style.transform=`translateY(${dy2}px)`;page.insertBefore(e,first)});first.style.transform=`translateY(${dy1}px)`;
  log.target=first.dataset.tid;log.targets=[first.dataset.tid,second.dataset.tid];log.groups={first:[first.dataset.bid],second:group2.map(e=>e.dataset.bid),first_translation:[0,dy1],second_translation:[0,dy2],original_gap:gap,total_occupied_envelope_preserved:true};log.method='Exchange complete adjacent top-level table sections including intervening attached heading/body blocks; repack vertical positions preserving original intergroup gap and overall footprint';
 }else if(op==='swap_body_contents'){
  let els=[...document.querySelectorAll('.page > div,.page > p,.page > ul')].filter(e=>!e.querySelector('table')&&e.textContent.trim()&&rect(e).width>0),pair=null;
  for(let a of els)for(let b of els)if(a!==b&&a.textContent!==b.textContent&&Math.abs(rect(a).width-rect(b).width)<.01&&Math.abs(rect(a).height-rect(b).height)<.01){pair=[a,b];break}
  if(!pair)return {supported:false,reason:'No two distinct existing equal-sized top-level body text blocks'};let [a,b]=pair,html=a.innerHTML;a.innerHTML=b.innerHTML;b.innerHTML=html;log.blocks=[a.dataset.bid,b.dataset.bid];log.content_kind=a.classList.contains('art')&&b.classList.contains('art')?'section_heading_content_swap':'body_note_content_swap';
 }
 let bad=ts.filter(x=>x.isConnected).map(grid).filter(x=>x.errors.length);if(bad.length)throw Error('Candidate rejected: '+JSON.stringify(bad));return log;
}
"""

def write_json(p,obj):p.write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf-8')
def union_area(rects):
 xs=sorted({x for r in rects for x in (r['x'],r['x']+r['width'])}); area=0
 for x1,x2 in zip(xs,xs[1:]):
  spans=sorted((r['y'],r['y']+r['height']) for r in rects if r['x']<x2 and r['x']+r['width']>x1)
  end=-float('inf');height=0
  for y1,y2 in spans:height+=max(0,y2-max(y1,end));end=max(end,y2)
  area+=(x2-x1)*height
 return area
def union_iou(before,after):
 a=[x['bbox'] for x in before['tables']];b=[x['bbox'] for x in after['tables']];ab=union_area(a+b);return (union_area(a)+union_area(b)-ab)/ab if ab else 1
def outside(r,p):return r['x']<p['x']-.1 or r['y']<p['y']-.1 or r['x']+r['width']>p['x']+p['width']+.1 or r['y']+r['height']>p['y']+p['height']+.1
def intersection(r,q):return max(0,min(r['x']+r['width'],q['x']+q['width'])-max(r['x'],q['x']))*max(0,min(r['y']+r['height'],q['y']+q['height'])-max(r['y'],q['y']))
def chars(a):return Counter(c for b in a['blocks'] for c in b['text'] if not c.isspace())
async def main():
 OUT.mkdir(parents=True,exist_ok=True); manifest=[];validation=[]
 exe=Path(os.environ['LOCALAPPDATA'])/'ms-playwright/chromium_headless_shell-1248/chrome-headless-shell-win64/chrome-headless-shell.exe'
 async with async_playwright() as pw:
  browser=await pw.chromium.launch(executable_path=str(exe))
  page=await browser.new_page(viewport={'width':1300,'height':1400},device_scale_factor=1)
  for name in DOCS:
   folder=OUT/name;folder.mkdir(exist_ok=True); source=SOURCES/name/'source.html'
   await page.goto(source.as_uri());await page.evaluate('document.fonts.ready');await page.locator('.page').screenshot(path=str(folder/'source.png'));await page.add_script_tag(content=JS)
   original=await page.evaluate('audit()') if False else await page.evaluate('freeze()')
   frozen=await page.content();(folder/'baseline.html').write_text(frozen,encoding='utf-8')
   await page.locator('.page').screenshot(path=str(folder/'baseline.png'))
   write_json(folder/'baseline.oracle.json',original)
   write_json(folder/'source.oracle.json',await page.evaluate('window.originalAudit'))
   for op in OPS:
    await page.set_content(frozen);await page.add_script_tag(content=JS)
    before=await page.evaluate('audit()')
    try:log=await page.evaluate('(op)=>change(op)',op)
    except Exception as e:log={'supported':False,'reason':str(e)}
    record={'document':name,'operation':op,'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),**log}
    if log['supported']:
     after=await page.evaluate('audit()'); target=log.get('target'); b=next((x for x in before['tables'] if x['id']==target),None);a=next((x for x in after['tables'] if x['id']==target),None)
     delta={k:round(a['bbox'][k]-b['bbox'][k],6) for k in b['bbox']} if a and b else {}
     record['target_bbox_delta']=delta;record['outer_size_changed']=any(abs(delta.get(k,0))>.1 for k in ['width','height'])
     record['expected']={'M2':'No grid/topology reaction' if op in ['values_only','move_table','swap_tables','reorder_table_sections','swap_body_contents'] else {'merge_columns':'One adjacent horizontal cell boundary removed; survivor colspan increases','merge_rows':'One adjacent vertical cell boundary removed; survivor rowspan increases','delete_row':'Logical row count decreases by one','delete_column':'Logical column count decreases by one'}[op]}
     record['overflow_cells_before']=len(before['overflow']);record['overflow_cells_after']=len(after['overflow']);record['confounds']=['Native CSS overflow remains visible; oracle records content scroll overflow.', 'Moved/swapped tables may overlap fixed neighbors; intersection audit is included.']
     iou=union_iou(before,after);record['table_region_union_iou']=iou
     record['expected']['M3']='Same-type table occupied-region union unchanged; expected no reaction' if abs(iou-1)<1e-8 else f'Table occupied-region union changes; oracle geometric union IoU={iou:.8f}; actual reader response must be measured'
     if record['outer_size_changed']:record['confounds'].append('Table outer size changed by native collapsed-border layout; actual delta is logged.')
     targets=log.get('targets',[target]);record['target_context_audit']=[{'id':tab['id'],'outside_page':outside(tab['bbox'],after['page']),'outside_parent':outside(tab['bbox'],tab['parent_context']['bbox']),'parent':tab['parent_context']} for tab in after['tables'] if tab['id'] in targets]
     if any(x['outside_page'] for x in record['target_context_audit']):record['confounds'].append('Target table extends beyond page and is clipped by page overflow hidden.')
     if any(x['outside_parent'] for x in record['target_context_audit']):record['confounds'].append('Target table escapes its original parent region; context/frame mismatch is a composition confound.')
     new_overlaps=[]
     for tab in after['tables']:
      if tab['id'] not in targets:continue
      old=next(x for x in before['tables'] if x['id']==tab['id'])
      for block in after['blocks']:
       if block['id']==tab.get('owner_block'):continue
       oldblock=next(x for x in before['blocks'] if x['id']==block['id']);area=intersection(tab['bbox'],block['bbox']);prior=intersection(old['bbox'],oldblock['bbox'])
       if area>prior+max(tab['bbox']['width'],tab['bbox']['height'],block['bbox']['width'],block['bbox']['height'])*.1:new_overlaps.append({'table':tab['id'],'other_block':block['id'],'before_area':prior,'after_area':area})
     record['new_independent_block_overlaps']=new_overlaps
     if new_overlaps:record['confounds'].append('Actual new overlap with independent document blocks; origin-swap is a confounded layout stress case, not a clean composition success.')
     record['clean_composition_geometry']=not new_overlaps and not any(x['outside_page'] or x['outside_parent'] for x in record['target_context_audit'])
     if op in ['reorder_table_sections','swap_body_contents'] and abs(iou-1)<1e-8:record['perceptual_metric_blind_spot']='Visible content/order changes while same-type occupied region union remains unchanged; high region score is not perceptual success.'
     expected_chars=chars(before)
     for deleted in log.get('deleted',[]):expected_chars.subtract(c for c in deleted['text'] if not c.isspace())
     preserved=+expected_chars==chars(after)
     record['content_character_multiset_preserved_except_explicit_deletions']=preserved
     unaffected=[{'id':tab['id'],'max_bbox_delta':max(abs(tab['bbox'][k]-next(u for u in before['tables'] if u['id']==tab['id'])['bbox'][k]) for k in tab['bbox'])} for tab in after['tables'] if tab['id'] not in targets]
     record['untargeted_table_bbox_audit']=unaffected
     validation.append({'document':name,'operation':op,'content_preserved_except_deletion':preserved,'all_grids_valid':all(not x['errors'] for x in after['tables']),'max_untargeted_table_bbox_delta':max((x['max_bbox_delta'] for x in unaffected),default=0),'outer_size_changed':record['outer_size_changed']})
     intersects=[]
     for tab in after['tables']:
      if tab['id'] not in log.get('targets',[target]):continue
      r=tab['bbox'];
      for block in after['blocks']:
       q=block['bbox']; dx=min(r['x']+r['width'],q['x']+q['width'])-max(r['x'],q['x']);dy=min(r['y']+r['height'],q['y']+q['height'])-max(r['y'],q['y'])
       if dx>1 and dy>1:intersects.append({'table':tab['id'],'block':block['id'],'area':round(dx*dy,3),'note':'Includes own/ancestor block; inspect against baseline'})
     record['block_intersections']=intersects
     (folder/(op+'.html')).write_text(await page.content(),encoding='utf-8');await page.locator('.page').screenshot(path=str(folder/(op+'.png')))
     await page.locator(f'table[data-tid="{target}"]').screenshot(path=str(folder/(op+'.table.png')))
     write_json(folder/(op+'.oracle.json'),{'before':before,'after':after,'operation':record})
     record['html']=str((folder/(op+'.html')).relative_to(ROOT));record['png']=str((folder/(op+'.png')).relative_to(ROOT));record['oracle']=str((folder/(op+'.oracle.json')).relative_to(ROOT))
    write_json(folder/(op+'.operation.json'),record);manifest.append(record)
  await browser.close()
 write_json(OUT/'manifest.json',{'kind':'native document DOM perturbations','oracle_warning':'DOM geometry and expected responses are oracle only, never blind-reader inputs','baseline':'Same frozen native HTML used for every candidate','records':manifest,'supported':sum(x['supported'] for x in manifest),'unsupported':sum(not x['supported'] for x in manifest)})
 write_json(OUT/'validation.json',validation)
 print(json.dumps({'manifest':str(OUT/'manifest.json'),'supported':sum(x['supported'] for x in manifest),'unsupported':sum(not x['supported'] for x in manifest)}))

if __name__=='__main__':asyncio.run(main())
