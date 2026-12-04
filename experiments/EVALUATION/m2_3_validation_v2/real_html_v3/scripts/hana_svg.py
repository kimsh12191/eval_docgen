"""Real Hana printed-vector/DOM mutations. No document-sized raster is introduced."""
from pathlib import Path
import sys, json, hashlib, os
from PIL import Image, ImageChops
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parents[3]
sys.path.insert(0, str(REPO / 'document_gen'))
from docgen.image import _serve_local

OUT = ROOT / 'hana_svg'
SOURCES = ROOT.parent / 'sources'
EXE = Path(os.environ['LOCALAPPDATA']) / 'ms-playwright/chromium_headless_shell-1248/chrome-headless-shell-win64/chrome-headless-shell.exe'

INIT = """() => {
document.querySelectorAll('.page').forEach((p,pi)=>Array.from(p.children).forEach((e,i)=>{if(e.tagName.toLowerCase()!='svg') e.dataset.expId=`p${pi+1}-e${i}`;}));
}"""
SNAP = """() => Array.from(document.querySelectorAll('.page')).flatMap((p,pi)=> {
const pr=p.getBoundingClientRect(); return Array.from(p.children).filter(e=>e.dataset.expId).map(e=> {
const r=e.getBoundingClientRect();return {id:e.dataset.expId,page:pi+1,classes:e.className,text:e.textContent,field_keys:Array.from(e.querySelectorAll('[data-field]')).map(n=>n.dataset.field),bbox:[r.x-pr.x,r.y-pr.y,r.right-pr.x,r.bottom-pr.y],style:e.getAttribute('style')};});})"""

# Split compound native rectangular subpaths, then move/delete the actual vector
# objects. No mask-edge remnants, screenshot patches or rasterization are used.
MOVE = """moves => {
const p=document.querySelector('.page'),svg=p.querySelector('svg.printed-lines');
const NS='http://www.w3.org/2000/svg', vb=svg.viewBox.baseVal, pr0=p.getBoundingClientRect(), sx=vb.width/pr0.width,sy=vb.height/pr0.height;
const make=(n,a)=>{const e=document.createElementNS(NS,n);for(const[k,v]of Object.entries(a))e.setAttribute(k,v);return e;};
Array.from(svg.querySelectorAll('path')).forEach(e=>{
const parts=e.getAttribute('d').match(/[Mm][^Mm]*/g)||[];
if(parts.length>1){for(const d of parts){const c=e.cloneNode(true);c.setAttribute('d',d);e.before(c);}e.remove();}
});
const vectors=[];
Array.from(svg.querySelectorAll('path')).forEach((e,i)=>{
const b=e.getBBox(),cx=(b.x+b.width/2)/sx,cy=(b.y+b.height/2)/sy;
const m=moves.find(m=>cx>=m.bbox[0]&&cx<=m.bbox[2]&&cy>=m.bbox[1]&&cy<=m.bbox[3]);
if(!m)return;
vectors.push({path:e.getAttribute('d'),bbox_before:[b.x/sx,b.y/sy,(b.x+b.width)/sx,(b.y+b.height)/sy],move:m});
if(m.delete)e.remove();else e.setAttribute('transform',`translate(${m.dx*sx} ${m.dy*sy})`);
});
const pr=p.getBoundingClientRect();
Array.from(p.children).filter(e=>e.dataset.expId&&!e.classList.contains('sample-mark')).forEach(e=>{
const r=e.getBoundingClientRect(),cx=r.x-pr.x+r.width/2,cy=r.y-pr.y+r.height/2;
const m=moves.find(m=>cx>=m.bbox[0]&&cx<=m.bbox[2]&&cy>=m.bbox[1]&&cy<=m.bbox[3]);
if(!m)return;if(m.delete){e.remove();return;}
e.style.left=(parseFloat(e.style.left)+m.dx)+'px';e.style.top=(parseFloat(e.style.top)+m.dy)+'px';
});
return {sx,sy,actual_vector_paths_changed:vectors};
}"""
MERGE = """cfg => {
const p=document.querySelector('.page'),svg=p.querySelector('svg.printed-lines');
const removed=Array.from(svg.querySelectorAll('path')).filter(e=>e.getAttribute('d')===cfg.path);
if(removed.length!==1)throw Error('Expected exactly one actual boundary: '+removed.length);
removed[0].remove();
const printed=Array.from(p.querySelectorAll(':scope > .printed'));
const a=printed.find(e=>e.textContent===cfg.labels[0]),b=printed.find(e=>e.textContent===cfg.labels[1]);
if(!a||!b)throw Error('Missing printed header labels');
const btext=b.textContent;a.textContent=cfg.combined;a.style.left=cfg.x+'px';a.style.width=cfg.width+'px';a.style.textAlign='center';b.remove();
return {removed_path:cfg.path,combined_from:[a.dataset.expId,b.dataset.expId],combined_text:cfg.combined};
}"""
VALUES = """cfg => {
const changes=[];
for(const pair of cfg){const a=Array.from(document.querySelectorAll('.page:first-of-type > .ov:not(.hid)')).find(e=>e.textContent.trim()===pair[0]);
if(!a)throw Error('Missing actual filled value '+pair[0]);const v=a.querySelector('.fv,.tx')||a;const old=v.textContent;v.textContent=pair[1];changes.push({id:a.dataset.expId,before:old,after:pair[1]});}return changes;
}"""

CONFIG = {
'001': {
 'title':'상속예금 명의변경(지급) 의뢰서 및 손해담보 확약서',
 'regions':{'approval':[519.7,7.3,735.6,83.4], 'identity':[57.2,343.6,735.6,405.1], 'assets':[57.2,445.4,735.1,631.6]},
 'move':[{'bbox':[519.7,7.3,735.6,83.4],'dx':-235,'dy':15}],
 'swap':[{'bbox':[519.7,7.3,735.6,83.4],'dx':0,'dy':336.3},{'bbox':[57.2,343.6,735.6,405.1],'dx':0,'dy':-336.3}],
 'merge':{'path':'M470.685 24.504L470.685 5.969','labels':['담당','책임자'],'combined':'담당 · 책임자','x':574.0,'width':107.0},
 'delete_col':[{'bbox':[681.55,7.3,735.6,83.4],'delete':True}],
 'values':[['박찬연','김민서'],['900210','880315'],['2025.04.21','2025.05.22']],
 'delete_row':[{'bbox':[57.2,601.5,735.6,632.0],'delete':True}],
},
'058': {
 'title':'융자상담 및 차입신청서(기업용)',
 'regions':{'approval':[509.6,124.6,737.5,198.8],'applicant_with_heading':[56.1,250.5,737.5,451.9],'loan_with_heading':[56.1,460.5,737.5,711.6]},
 'move':[{'bbox':[509.6,124.6,737.5,198.8],'dx':-235,'dy':-30}],
 'swap':[{'bbox':[56.1,250.5,737.5,451.9],'dx':0,'dy':260.0},{'bbox':[56.1,460.5,737.5,711.6],'dx':0,'dy':-210.0}],
 'merge':{'path':'M425.047 107.796L425.047 93.923','labels':['담 당','책임자'],'combined':'담당 · 책임자','x':510.0,'width':113.5},
 'delete_col':[{'bbox':[680.45,124.6,737.5,198.8],'delete':True}],
 'values':[['박찬연','김민서'],['264-82-36559','217-81-49283'],['010-5907-7253','010-6284-5139']],
}}

def write_json(path,obj):path.write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf8')
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def same_field(a,b):
 if a is None or b is None:return a==b
 return all(a[k]==b[k] for k in a if k!='bbox') and all(abs(x-y)<.05 for x,y in zip(a['bbox'],b['bbox']))

def m2_pairs(fid,op,cfg):
 approval=cfg['regions']['approval'];identity=cfg['regions'].get('identity',[56.1,269.4,737.5,451.9])
 if op=='swap':
  if fid=='001':return [{'table':'identity','reference_bbox':identity,'candidate_bbox':[57.2,7.3,735.6,68.8]},{'table':'approval','reference_bbox':approval,'candidate_bbox':[519.7,343.6,735.6,419.7]}]
  return [{'table':'applicant','reference_bbox':identity,'candidate_bbox':[56.1,529.4,737.5,711.9]},{'table':'loan','reference_bbox':[56.1,479.4,737.5,711.6],'candidate_bbox':[56.1,269.4,737.5,501.6]}]
 if op=='values':return [{'table':'identity' if fid=='001'else'applicant','reference_bbox':identity,'candidate_bbox':identity}]
 if op=='delete_row':return [{'table':'assets','reference_bbox':cfg['regions']['assets'],'candidate_bbox':[57.2,445.4,735.1,601.1]}]
 candidate=approval[:]
 if op=='move':
  m=cfg['move'][0];candidate=[v+(m['dx']if i%2==0 else m['dy'])for i,v in enumerate(approval)]
 if op=='delete_col':candidate[2]=681.55 if fid=='001' else 680.45
 return [{'table':'approval','reference_bbox':approval,'candidate_bbox':candidate}]

def main():
 OUT.mkdir(parents=True,exist_ok=True);manifest=[]
 with sync_playwright() as pw:
  browser=pw.chromium.launch(executable_path=str(EXE));page=browser.new_page(viewport={'width':1200,'height':1200},device_scale_factor=2)
  page.route('https://docgen.local/**',_serve_local)
  for fid,cfg in CONFIG.items():
   source=SOURCES/f'hana_official_{fid}'/'source.html';html=source.read_text(encoding='utf8')
   for op in ['C0','values','move','swap','merge','delete_col']+(['delete_row'] if 'delete_row'in cfg else []):
    folder=OUT/f'hana_official_{fid}'/op;folder.mkdir(parents=True,exist_ok=True)
    page.set_content(html,wait_until='load');page.evaluate('document.fonts.ready');page.evaluate(INIT)
    # The source's one-shot width-fitting script must not run twice after the
    # fitted transforms have been serialized. Preserve its already-fitted DOM.
    page.evaluate("document.querySelectorAll('script').forEach(e=>e.remove())")
    before=page.evaluate(SNAP);detail={};moves=[]
    if op=='values':detail=page.evaluate(VALUES,cfg['values'])
    if op in ['move','swap','delete_col','delete_row']:moves=cfg[op];detail=page.evaluate(MOVE,moves)
    if op=='merge':detail=page.evaluate(MERGE,cfg['merge'])
    after=page.evaluate(SNAP)
    result_html='<!DOCTYPE html>\n'+page.evaluate('document.documentElement.outerHTML')
    (folder/'document.html').write_text(result_html,encoding='utf8')
    # Re-load saved HTML; screenshots are a fresh rendering of the actual edited file.
    page.set_content(result_html,wait_until='load');page.evaluate('document.fonts.ready')
    after=page.evaluate(SNAP);images=[];crops=[]
    for i,el in enumerate(page.locator('.page').all(),1):
     img=folder/f'page_{i}.png';el.screenshot(path=str(img));images.append(str(img.relative_to(ROOT)))
    targets=[]
    if moves:
     for m in moves:
      targets.append(m['bbox'])
      if not m.get('delete'):targets.append([m['bbox'][0]+m['dx'],m['bbox'][1]+m['dy'],m['bbox'][2]+m['dx'],m['bbox'][3]+m['dy']])
    elif op=='values':targets=[cfg['regions'].get('identity',cfg['regions'].get('applicant_with_heading'))]
    else:targets=[cfg['regions']['approval']]
    if op=='delete_col':targets.append(cfg['regions']['approval'])
    if op=='delete_row':targets.append(cfg['regions']['assets'])
    im=Image.open(folder/'page_1.png')
    for j,b in enumerate(targets):
     box=(max(0,int((b[0]-4)*2)),max(0,int((b[1]-4)*2)),min(im.width,int((b[2]+4)*2)),min(im.height,int((b[3]+4)*2)))
     name=f'target_{j+1}.png';im.crop(box).save(folder/name);crops.append(str((folder/name).relative_to(ROOT)))
    bmap={v['id']:v for v in before};amap={v['id']:v for v in after}
    changed=[{'id':k,'before':bmap.get(k),'after':amap.get(k)} for k in bmap.keys()|amap.keys() if not same_field(bmap.get(k),amap.get(k))]
    note={
     'C0':'Unchanged source HTML serialized with inert experiment IDs; fresh Chromium rendering.',
     'values':'Only real existing filled value text changes; printed labels, vector paths and field containers are fixed.',
     'move':'Approval table moves as one composition unit, including every header, value, signature and stamp. Horizontal displacement is 235 CSS px, exceeding the table width.',
     'swap':'001: identity and approval grids exchange vertical slots, preserving their respective widths and x positions. 058: applicant and loan sections exchange reading order; both complete tables, values and section captions move. Different heights are packed into the existing combined span.',
     'merge':'Delete one exact SVG internal header boundary and combine/recenter its two real printed labels. The lower row stays separate; this is one header cell colspan change.',
     'delete_col':'Remove final approval column and its actual printed label/mark via native SVG path and DOM deletion. Existing penultimate internal boundary becomes the right table edge.',
     'delete_row':'Remove the last empty asset data row, including its two checkbox cells. Existing previous horizontal boundary closes the shortened table; following sections retain their coordinates.'
    }[op]
    expected={'M2':'same geometry / value-insensitive' if op in ['C0','values','move','swap'] else 'structural penalty expected', 'M3':'same composition' if op in ['C0','values'] else 'composition penalty expected'}
    confounds=['Absolute-position source has no semantic HTML table; table recognition must use rendered vector lines and text.','Sample watermark remains a fixed page overlay rather than table content.']
    if op=='swap':confounds+=['Table sizes differ. This is a vertical slot/order exchange with packing, not uniform scaling; x positions and all cell geometry remain unchanged.','Section title/reading-order relations change (001 identity caption remains at its source position).']
    if op in ['merge','delete_col','delete_row']:confounds+=['Text or mark content necessarily changes alongside topology. All visible retained content remains native vector/text.']
    if op=='merge':confounds+=['Only one header-row separator changes; full-column topology is intentionally retained below it.']
    metadata={'case_id':f'hana_official_{fid}_{op}','form_id':f'hana_official_{fid}','operation':op,'description':note,'source':str(source.relative_to(ROOT.parent)),'source_sha256':digest(source),'html':str((folder/'document.html').relative_to(ROOT)),'images':images,'crops':crops,'source_png_scale':2,'output_device_scale_factor':2,'coordinate_system':'CSS px relative to first page; bboxes are [left,top,right,bottom]','document_regions':cfg['regions'],'affected_regions':targets,'moves':moves,'edit_detail':detail,'dom_fields_before':before,'dom_fields_after':after,'changed_dom_fields':changed,'expected_direction':expected,'confounds':confounds,'supported':True,'raster_document_transform':False,'unsupported_operations':[]}
    metadata['m2_table_pairs']=m2_pairs(fid,op,cfg)
    metadata['m2_reference_bbox']=metadata['m2_table_pairs'][0]['reference_bbox']
    metadata['m2_candidate_bbox']=metadata['m2_table_pairs'][0]['candidate_bbox']
    metadata['dom_change_comparison_tolerance_css_px']=.05
    if op=='C0':
     src_im=Image.open(source.parent/'source_p1.png').convert('RGB');r=im.convert('RGB')
     metadata['source_png_comparison']={'source_size':src_im.size,'render_size':r.size,'pixel_exact':src_im.size==r.size and ImageChops.difference(src_im,r).getbbox() is None}
    write_json(folder/'operation.json',metadata)
    manifest.append({k:metadata[k] for k in ['case_id','form_id','operation','description','html','images','crops','expected_direction','supported'] }|{'operation_json':str((folder/'operation.json').relative_to(ROOT))})
  browser.close()
 write_json(OUT/'manifest.json',{'cases':manifest,'count':len(manifest),'unsupported':[{'form':'hana_official_058','operation':'row deletion','reason':'Main examination table has vertically spanning label cells and several heterogeneous row bands. Omitted rather than treating a crop/gap as a valid row deletion.'}],'method':'Actual original SVG subpaths and printed/value DOM are edited, then saved HTML is freshly rendered. No whole-page PNG is embedded. Compound filled rectangles are split into native subpaths before region translation/deletion.'})
 audits=[]
 for case in manifest:
  folder=ROOT/Path(case['html']).parent
  c0=OUT/case['form_id']/'C0'
  p2=ImageChops.difference(Image.open(folder/'page_2.png').convert('RGB'),Image.open(c0/'page_2.png').convert('RGB'))
  audits.append({'case_id':case['case_id'],'page_count':len(case['images']),'untouched_page2_diff_bbox':p2.getbbox(),'page2_pixel_identical_to_C0':p2.getbbox() is None,'visual_audit':'Inspected source and edited page compositions, merge header crops, deleted columns, and shortened asset table. Section swaps have no overlap. Approval moves exceed one table width.'})
 write_json(OUT/'audit.json',{'cases':audits,'all_page2_unchanged':all(a['page2_pixel_identical_to_C0'] for a in audits),'all_page_counts_preserved':all(a['page_count']==2 for a in audits),'metric_results':'Not measured by this generation script; expected_direction is a preregistered hypothesis, not a measured result.'})
 print(json.dumps({'manifest':str(OUT/'manifest.json'),'count':len(manifest)}))

if __name__=='__main__':main()
