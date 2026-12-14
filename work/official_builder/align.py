"""Run after build and extend, before package_set. Only the four target gen pages change."""
from pathlib import Path
import json,os
from playwright.sync_api import sync_playwright
import sys
sys.path.insert(0,'document_gen')
from docgen.registry import load_all
from docgen.render import render
from docgen.entities import make_profile
specs=load_all()
def html(id,seed=1000000):return render(specs[id],make_profile(seed),seed,sample_mark=True)[0]

B=Path(__file__).parent
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path=os.getenv('V2_BROWSER'))
 for file in ['cases','extra']:
  base=file=='cases'
  page=browser.new_page(viewport=dict(width=850 if base else 1200,height=1180),device_scale_factor=1.5)
  data=json.loads((B/(file+'.json')).read_text(encoding='utf8'))
  for c in data:
   code=c['id']
   if code not in ('P0037','P0038','P0082','P0092'):continue
   page.set_content(html(c['template'],c['seed']))
   page.evaluate('document.fonts.ready')
   align=(B/'align.js').read_text(encoding='utf8')
   if base:
    page.evaluate("""()=>{for(let el of document.querySelectorAll('.ov:not(.hid) .fv,.entry .fv')){
     let box=el.closest('.ov,.entry'),b=box.getBoundingClientRect(),r=el.getBoundingClientRect();
     if(r.width && (r.width>b.width-3||r.right>790)){
      el.style.transformOrigin='left center';el.style.transform='scaleX('+Math.max(.1,Math.min(b.width-4,789-r.left)/el.offsetWidth)+')'
     }
    }}""")
    aligned=page.evaluate(align,code)
    ops=page.evaluate((B/'edit.js').read_text(encoding='utf8'),[c['kind'],47,53,46,10,'전세보증금',18])
   else:
    js=(B/'extend.js').read_text(encoding='utf8')
    js=js.replace('if(k<0)return {}','window.added=('+align+')("'+code+'");')
    ops=page.evaluate(js,[8 if code=='P0082' else 10,1])['ops']
    aligned=page.evaluate('window.added')
   assert len(aligned)==1
   c['changes']=ops+aligned
   c['size']='중간'
   c['keys']=sorted(set(k for o in c['changes'] for k in o['keys']))
   for k in c['keys']:c['expected'][int(k)]='down'
   page.locator('body > section.page').first.screenshot(path=str(Path('dataset_v3/gen')/code/'p01.png'))
   print(code,len(ops))
  (B/(file+'.json')).write_text(json.dumps(data,ensure_ascii=False),encoding='utf8')
 browser.close()
