from pathlib import Path
import json,os,shutil,re
from playwright.sync_api import sync_playwright
import sys
sys.path.insert(0,'document_gen')
from docgen.registry import load_all
from docgen.render import render
from docgen.entities import make_profile
specs=load_all()
def html(id,seed=1000000):return render(specs[id],make_profile(seed),seed,sample_mark=True)[0]
ids=[x if x.startswith('gov') else 'hana_official_'+x for x in 'gov_income gov_business_proof gov_financial_proof gov_tax_payment_history gov_vat_base gov_national_tax gov_pension_withholding gov_local_assessment gov_local_tax gov_retirement_withholding 139 011 061 408 051 024 001 006 054 199'.split()]

plans=[[29,31,60,5],[11,12,7,0],[12,13,15,1],[19,20,23,8],[21,22,9,9],[18,19,23,0],[37,38,25,3],[27,29,31,7],[84,86,26,4],[17,18,35,3],[17,18,19,11],[24,28,40,11],[29,31,18,0],[45,46,11,2],[9,10,11,3],[36,38,23,18],[11,12,28,9],[60,61,59,1],[47,53,46,10],[56,58,78,16]]
names='지급총액 상호 사업자등록번호 납부금액 매출액 납세자성명 연금액 세액 체납내역 법인명 출금계좌 발급기준일 성명 생년월일 대출계좌 생년월일 상속계좌 출금계좌 전세보증금 수취인계좌'.split()
B=Path(__file__).parent
D=Path('dataset_v3')
cases=[]
types=['라벨 교환과 항목 누락','표 경계와 구역 배치 손상']
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path=os.getenv('V2_BROWSER'))
 page=browser.new_page(viewport=dict(width=850,height=1180),device_scale_factor=1.5)
 for i,id in enumerate(ids):
  seed=1000000 if i in (16,17) else 1000000+i
  h=html(id,seed)
  title=Path('document_gen/docgen/forms',id,'FORM.md').read_text(encoding='utf8').split(' (`')[0].strip('# ')
  for k in [-1,0,1]:
   code=f'P{i*2+max(k,0)+1:04}'
   page.set_content(h)
   page.evaluate("""async()=>{await document.fonts.ready;
    for(let el of document.querySelectorAll('.ov:not(.hid) .fv,.entry .fv')){
     let box=el.closest('.ov,.entry'),b=box.getBoundingClientRect(),r=el.getBoundingClientRect();
     if(r.width && (r.width>b.width-3||r.right>790)){
      el.style.transformOrigin='left center';el.style.transform='scaleX('+Math.max(.1,Math.min(b.width-4,789-r.left)/el.offsetWidth)+')'
     }
    }
   }""")
   pages=page.locator('section.page')
   n=pages.count()
   assert 1<=n<=2,(id,n)
   folder=D/('src' if k<0 else 'gen')/code
   folder.mkdir(parents=True,exist_ok=True)
   if k>=0:
    ops=page.evaluate((B/'edit.js').read_text(encoding='utf8'),[k,*plans[i],names[i],i])
    if k:shutil.copytree(original,D/'src'/code,dirs_exist_ok=True)
    tags=sorted(set(j for o in ops for j in o['keys']))
    cases.append(dict(id=code,form=title,template=id,seed=seed,sector='정부' if i<10 else '하나은행',kind=k,type=types[k],pages=n,changes=ops,keys=tags,group=['M1 + M2','M2 + M3'][k],size='중간' if len(ops)>3 else '경미',expected=['down' if str(j) in tags else 'check' for j in range(7)]))
    print(code,id,n,[o['desc'] for o in ops],flush=True)
   else:original=folder
   for j in range(n):
    dest=folder/f'p{j+1:02}.png'
    if k>=0 and j:shutil.copyfile(original/dest.name,dest)
    else:pages.nth(j).screenshot(path=str(dest))
   if k>=0:(B/'cases.json').write_text(json.dumps(cases,ensure_ascii=False),encoding='utf8')
 browser.close()

