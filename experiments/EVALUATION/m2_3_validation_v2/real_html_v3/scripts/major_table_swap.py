"""Actual large table-order swap, documented addition after initial pilot.

Swap 전유부분/공용부분, not merely the small identifier rows. Preserve original
table geometry and combined occupied span; independently read as an M3 blindspot.
"""
import json,hashlib,shutil
from pathlib import Path
from playwright.sync_api import sync_playwright
from native_dom import JS
ROOT=Path(__file__).resolve().parents[1]
def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def dump(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def main():
    folder=ROOT/'native_dom/building_register/swap_major_tables';folder.mkdir(exist_ok=True)
    if (folder/'operation.json').exists():raise SystemExit('Already created')
    source=ROOT/'native_dom/building_register/baseline.html'
    exe=Path.home()/'AppData/Local/ms-playwright/chromium_headless_shell-1248/chrome-headless-shell-win64/chrome-headless-shell.exe'
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=str(exe),headless=True);page=browser.new_page(viewport={'width':1300,'height':1400},device_scale_factor=1)
        page.goto(source.as_uri());page.evaluate('document.fonts.ready');page.add_script_tag(content=JS)
        before=page.evaluate('audit()')
        delta=page.evaluate('''()=>{const a=document.querySelector('table[data-tid="t2"]'),b=document.querySelector('table[data-tid="t3"]');const ra=a.getBoundingClientRect(),rb=b.getBoundingClientRect();const gap=rb.top-ra.bottom;if(Math.abs(ra.left-rb.left)>.1||Math.abs(ra.width-rb.width)>.1||Math.abs(gap)>1)throw Error('Not contiguous same-width major tables');const dyB=ra.top-rb.top,dyA=rb.height+gap;a.style.transform=`translateY(${dyA}px)`;b.style.transform=`translateY(${dyB}px)`;return {dyA,dyB,gap,beforeA:a.textContent.slice(0,120),beforeB:b.textContent.slice(0,120)}}''')
        after=page.evaluate('audit()');page.locator('.page').screenshot(path=str(folder/'page_1.png'))
        (folder/'document.html').write_text(page.content(),encoding='utf-8')
        page.locator('table[data-tid="t2"]').screenshot(path=str(folder/'target.png'))
        base=ROOT/'blind/m2/RMAJORSOURCE';cand=ROOT/'blind/m2/RMAJORCANDIDATE';whole=ROOT/'blind/m3/RMAJORPAGE'
        for p in (base,cand,whole):p.mkdir(parents=True,exist_ok=True)
        page.locator('table[data-tid="t2"]').screenshot(path=str(cand/'page_1.png'))
        shutil.copy2(folder/'page_1.png',whole/'page_1.png')
        page.goto(source.as_uri());page.evaluate('document.fonts.ready');page.locator('table[data-tid="t2"]').screenshot(path=str(base/'page_1.png'))
        browser.close()
    record={'id':'building_register__swap_major_tables','form':'building_register','operation':'swap_major_tables','group':'swap_tables','track':'native',
       'reference_images':['native_dom/building_register/baseline.png'],'candidate_images':['native_dom/building_register/swap_major_tables/page_1.png'],
       'reference_html':'native_dom/building_register/baseline.html','candidate_html':'native_dom/building_register/swap_major_tables/document.html',
       'm2_reference':'RMAJORSOURCE','m2_candidate':'RMAJORCANDIDATE','m3_candidate':'RMAJORPAGE','target':'t2',
       'm2_scope':'one actual complete exclusive-part table, corresponding before/after identity',
       'operation_record':{'document':'building_register','operation':'swap_major_tables','target':'t2','targets':['t2','t3'],
          'oracle':'native_dom/building_register/swap_major_tables/oracle.json','delta':delta,
          'expected':'M2 unchanged. Current M3 same-type occupied union unchanged despite visible order swap. This tests usefulness for composition/order, not a calculator bug.'}}
    dump(folder/'oracle.json',{'before':before,'after':after,'operation':record['operation_record']})
    dump(folder/'operation.json',record)
    plan=load(ROOT/'reader_jobs/selection.json');baseline=next(c['m3_reference'] for c in plan['cases'] if c['form']=='building_register');record['m3_reference']=baseline
    docs=[{'key':'m2/building_register/major_source','metric':'m2','blind_id':'RMAJORSOURCE','images':['blind/m2/RMAJORSOURCE/page_1.png']},
          {'key':'m2/building_register/major_candidate','metric':'m2','blind_id':'RMAJORCANDIDATE','images':['blind/m2/RMAJORCANDIDATE/page_1.png']},
          {'key':'m3/building_register/major_candidate','metric':'m3','blind_id':'RMAJORPAGE','images':['blind/m3/RMAJORPAGE/page_1.png']}]
    jobs=[]
    for n,d in enumerate(docs):
        name=f'major_{d["metric"]}_{n+1}';metric=d['metric'];jobs.append({'job_id':name,'metric':metric,'blind_ids':[d['blind_id']]})
        text=f'''# Independent image reading
Read only this job, ../{metric}_prompt.md, and the exact image below. Do not inspect any other files/HTML/scores/reads/jobs.
Actually view the image with view_image. Read it independently. No scores/comparisons/subagents.
M2: anonymous physical grid with estimated image-pixel x_edges/y_edges, complete/unknown.
M3: full-page heading/table/text/graphic normalized 0..100 bbox, complete.
Write reads/independent/{name}/{d['blind_id']}.json under real_html_v3. Include reader_provenance context_independence=true, method=visual_image_read, image_paths.

{(ROOT/d['images'][0]).resolve()}
'''
        (ROOT/'reader_jobs/jobs'/(name+'.md')).write_text(text,encoding='utf-8')
    dump(ROOT/'reader_jobs/major_addition.json',{'cases':[record],'documents':docs,'jobs':jobs,
      'stage':'After initial 16 cases scored; larger composition test explicitly added before these new reads. Original small-header swap retained as auxiliary.'})
    print([j['job_id'] for j in jobs])
if __name__=='__main__':main()
