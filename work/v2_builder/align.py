"""After build.py, vary the original row widths for five existing M2 cases."""
from build import B,D,forms,doc,recipe,JS,extra,W,H
import json,os,shutil
from playwright.sync_api import sync_playwright
cases=json.loads((B/'cases.json').read_text(encoding='utf8'))
plans={0:[[39,39],[26,52],[51,28]],3:[[29,39],[51,39],[39,39]],6:[[39,25],[39,51],[39,39]],9:[[30,48],[46,28],[30,48]],12:[[39,39],[30,52],[49,52]]}
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path=os.getenv('V2_BROWSER'))
 page=browser.new_page(viewport={'width':W,'height':H*2},device_scale_factor=1)
 for i,widths in plans.items():
  template=doc(i)
  title=forms[i][0].split('|')[0]
  c=next(x for x in cases if x['form']==title and x['kind']==4)
  code=c['id']
  standard=next(x for x in cases if x['form']==title and x['kind']==0)
  page.set_content(template)
  reserve=page.evaluate(JS,dict(ops=recipe(i,5),extra=extra[i],scale=None))['factors']
  page.set_content(template)
  result=page.evaluate(JS,dict(ops=[],extra=extra[i],scale=reserve))
  assert not result['errors']
  change=page.evaluate("""widths=>{
    const table=document.querySelector('#g2 table'),before=table.getBoundingClientRect()
    const rows=[...table.rows],txt=table.innerText
    const measure=()=>rows.map(row=>[...row.querySelectorAll('.lab')].map(e=>Math.round(e.getBoundingClientRect().right)))
    const gen=measure()
    rows.forEach((r,j)=>[...r.cells].forEach((cell,k)=>{
      const lab=cell.querySelector('.lab'),val=cell.querySelector('.value')
      lab.style.width=widths[j][k]+'%'
      val.style.width=(100-widths[j][k])+'%'
    }))
    if(Math.abs(before.height-table.getBoundingClientRect().height)>.2||txt!==table.innerText)throw Error('row reflow')
    const src=measure(), out=[]
    for(let j=0;j<2;j++){
      const xs=src.map(v=>v[j]),x=gen[0][j]
      if(xs.every(v=>v===x))continue
      const l=Math.min(...xs,x)-90,r=Math.max(...xs,x)+90
      const box=[1,l,before.y,r-l,before.height]
      out.push({op:'align',keys:['4','3'],src:[box],gen:[box],before:xs,after:gen.map(v=>v[j]),desc:'열 정렬 · '+rows.map(row=>row.cells[j].querySelector('.lab').innerText).join(' / ')+'의 라벨과 값 사이 경계가 한 줄로 맞춰짐. 왼쪽 기준 '+xs.join('·')+'px → '+x+'px'})
    }
    return out
  }""",widths)
  if i==0:
   for file in (D/'src'/standard['id']).glob('*.png'):shutil.copyfile(file,D/'gen'/code/file.name)
   c['changes']=[]
  c['changes']=[o for o in c['changes'] if o['op']!='align']+change
  page.screenshot(path=str(D/'src'/code/'p01.png'),clip=dict(x=0,y=0,width=W,height=H))
  print(code,len(change))
 browser.close()
(B/'cases.json').write_text(json.dumps(cases,ensure_ascii=False),encoding='utf8')
