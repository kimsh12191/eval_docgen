import hashlib,json,sys,unittest
from pathlib import Path
from playwright.sync_api import sync_playwright
R=Path(__file__).resolve().parents[1];OLD=R.parent;TOP=OLD.parent;REPO=OLD.parents[3]
def load(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    failures=[]
    for root,path in ((R,'input_freeze.json'),(R,'new_raw_freeze.json'),(R,'new_raw_freeze_replacement.json'),(OLD/'m2_sensitivity','reads/raw_freeze.json'),(OLD,'reads/raw_freeze_v3.json')):
        for item in load(root/path)['files']:
            if sha(root/item['path'])!=item['sha256']:failures.append(str(root/item['path']))
    for item in load(R/'calculator_freeze.json')['files']:
        if sha(REPO/item['path'])!=item['sha256']:failures.append(item['path'])
    frozen=load(OLD/'m2_sensitivity/frozen_artifact_hashes.json')
    for path,digest in frozen['files'].items():
        if sha(OLD/'m2_sensitivity'/path)!=digest:failures.append(path)
    sys.path[:0]=[str(REPO/'skills/docgen-m2-local/scripts'),str(REPO/'skills/docgen-m3-global/scripts')]
    suite=unittest.TestSuite(unittest.TestLoader().discover(str(REPO/'tests/unit'),pattern=p) for p in ('test_m4_grid.py','test_m4_geometry.py','test_m6_layout.py','test_structure_v2.py'))
    result=unittest.TextTestRunner(verbosity=1).run(suite)
    assert result.wasSuccessful()
    summary=load(R/'results/conclusion.json');assert summary['m2_exact_affected_correct']==25
    assert summary['m2_extraction_correct']==47 and summary['m3_partial']==13
    raw_plan=load(R/'reader_plan.json');effective=[]
    for job in raw_plan['jobs']:
        assert len({x['form'] for x in job['documents']})==len(job['documents'])
        for d in job['documents']:
            p=R/'reads_replacement'/(d['blind_id']+'.json')
            if not p.exists():p=R/'reads'/(d['blind_id']+'.json')
            data=load(p);assert len(data['pages'])==len(d['images'])
            assert not any('?' in str(v.get('identity','')) for page in data['pages'] for v in page['regions'])
            effective.append(p)
    (R/'preview').mkdir(exist_ok=True);js=[];missing=[];broken=[]
    exe=Path.home()/'AppData/Local/ms-playwright/chromium_headless_shell-1248/chrome-headless-shell-win64/chrome-headless-shell.exe'
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=str(exe),headless=True)
        page=browser.new_page(viewport={'width':1440,'height':1100});page.on('pageerror',lambda e:js.append(str(e)))
        for destination in (R/'report.html',TOP/'report.html'):
            page.goto(destination.resolve().as_uri())
            assert page.locator('.ladder').count()==9 and page.locator('.case').count()==17
            assert page.locator('#good-cards .card').count()==3 and page.locator('#bad-cards .card').count()==3
            page.evaluate("document.querySelectorAll('img').forEach(i=>i.loading='eager')")
            page.wait_for_function('Array.from(document.images).every(i=>i.complete)')
            broken+=page.evaluate('Array.from(document.images).filter(i=>!i.naturalWidth).map(i=>i.src)')
            links=page.locator('a[href]').evaluate_all('(a)=>a.map(x=>x.getAttribute("href"))')
            missing += [href for href in links if not href.startswith(('#','http')) and not (destination.parent/href.split('#')[0]).exists()]
            page.locator('[data-series="0"] button').last.click()
            assert '12/40셀' in page.locator('[data-series="0"] .level-content').inner_text()
            page.locator('[data-filter="values"]').click();assert page.locator('.case:not(.hidden)').count()==2
            page.locator('[data-filter="all"]').click();assert page.locator('.case:not(.hidden)').count()==17
        page.evaluate("window.scrollTo({top:0,behavior:'instant'})");page.screenshot(path=str(R/'preview/report_top.png'))
        page.locator('#good-cards .card').first.screenshot(path=str(R/'preview/split_comparison.png'))
        page.locator('#bad-cards .card').first.screenshot(path=str(R/'preview/m3_remaining_problem.png'))
        page.locator('[data-series="2"] button').last.click();page.locator('[data-series="2"]').screenshot(path=str(R/'preview/split_ladder.png'))
        page.set_viewport_size({'width':390,'height':844});page.evaluate("window.scrollTo({top:0,behavior:'instant'})")
        page.screenshot(path=str(R/'preview/report_mobile.png'));overflow=page.evaluate('document.documentElement.scrollWidth>innerWidth')
        browser.close()
    assert not failures and not js and not missing and not broken and not overflow,(failures,js,missing,broken,overflow)
    out={'status':'pass','tests_run':result.testsRun,'cases':17,'merge_split_conditions':25,'series':9,
         'independent_m3_documents':len(effective),'independent_m3_pages':31,'preserved_m3_raw_files':26,
         'immutable_failures':failures,'javascript_errors':js,'broken_images':broken,'missing_links':missing,
         'mobile_overflow':overflow,'report_sha256':sha(R/'report.html'),'entry_report_sha256':sha(TOP/'report.html'),
         'scope':'Calculator/regression/browser/artifact verification. Does not establish independent metric validity.'}
    (R/'results/report_verification.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print(json.dumps(out,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
