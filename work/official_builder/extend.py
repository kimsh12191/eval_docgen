from pathlib import Path
import os,shutil
from playwright.sync_api import sync_playwright
import json
import sys
sys.path.insert(0,'document_gen')
from docgen.registry import load_all
from docgen.render import render
from docgen.entities import make_profile
specs=load_all()
def html(id,seed=1000000):return render(specs[id],make_profile(seed),seed,sample_mark=True)[0]
ids=['hana_official_149','hana_official_413','gov_building_general','gov_withholding','hana_official_003','hana_official_015','gov_building_unit','gov_land','hana_official_058','hana_official_428','hana_official_055','hana_official_052']

B=Path(__file__).parent
D=Path('dataset_v3')
types=['기록·항목 정합성','라벨·셀 구조 손상','구역 순서 변경','구역 이동과 내용 손실','대규모 복합 오류']
cases=[]
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path=os.getenv('V2_BROWSER'))
 page=browser.new_page(viewport=dict(width=1200,height=1180),device_scale_factor=1.5)
 for i,id in enumerate(ids):
  h=html(id)
  title=Path('document_gen/docgen/forms',id,'FORM.md').read_text(encoding='utf8').split(' (`')[0].strip('# ')
  for k in range(-1,5):
   code=f'P{41+5*i+max(0,k):04}'
   page.set_content(h)
   page.evaluate('document.fonts.ready')
   out=page.evaluate((B/'extend.js').read_text(encoding='utf8'),[i,k])
   pages=page.locator('body > section.page')
   n=pages.count()
   assert n,code
   folder=D/('src' if k<0 else 'gen')/code
   folder.mkdir(parents=True,exist_ok=True)
   if k<0:original=folder
   else:
    if k:shutil.copytree(original,D/'src'/code,dirs_exist_ok=True)
    ops=out['ops']
    tags=sorted(set(j for o in ops for j in o['keys']))
    for op in ops:
     for side in ('src','gen'):
      for pn,x,y,w,height in op[side]:
       assert 0<pn<=n and min(x,y,w,height)>0 and x+w<1121 and y+height<1585,(code,op)
    cases.append(dict(id=code,form=title,template=id,seed=1000000,sector='정부' if id.startswith('gov') else '하나은행',kind=k+2,type=types[k],pages=n,changes=ops,keys=tags,group=['M1','M2','M3','M1 + M2 + M3','M1 + M2 + M3'][k],size='경미' if len(ops)<=3 else '중간' if len(ops)<=6 else '복잡',expected=['down' if str(j) in tags else 'check' for j in range(7)],landscape=i in (2,6,7)))
   for j in range(n):
    dest=folder/f'p{j+1:02}.png'
    if k>=0 and j+1 not in out['dirty']:shutil.copyfile(original/dest.name,dest)
    else:pages.nth(j).screenshot(path=str(dest))
   if k>=0:(B/'extra.json').write_text(json.dumps(cases,ensure_ascii=False),encoding='utf8')
  print(i,id,n,flush=True)
 browser.close()
