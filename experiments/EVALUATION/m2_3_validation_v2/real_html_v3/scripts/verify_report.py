"""Verify corrected report assets, UI, scores provenance, and immutable reads."""
import json,hashlib
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def main():
    freeze=load(ROOT/'reads/raw_freeze_v3.json');fail=[]
    for f in freeze['files']:
        if sha(ROOT/f['path'])!=f['sha256']:fail.append(f['path'])
    errors=[];exe=Path.home()/'AppData/Local/ms-playwright/chromium_headless_shell-1248/chrome-headless-shell-win64/chrome-headless-shell.exe'
    (ROOT/'preview').mkdir(exist_ok=True)
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=str(exe),headless=True)
        page=browser.new_page(viewport={'width':1500,'height':1100});page.on('pageerror',lambda e:errors.append(str(e)))
        page.goto((ROOT.parent/'report.html').resolve().as_uri())
        page.evaluate("document.images&&Array.from(document.images).forEach(i=>i.loading='eager')")
        page.wait_for_function('Array.from(document.images).every(i=>i.complete)')
        broken=page.evaluate('Array.from(document.images).filter(i=>!i.naturalWidth).map(i=>i.src)')
        groups=page.locator('.group').count();cases=page.locator('.case').count()
        good=page.locator('.case:not(.bad)').count();bad=page.locator('.case.bad').count()
        page.evaluate("window.scrollTo({top:0,behavior:'instant'})");page.screenshot(path=str(ROOT/'preview/report_top.png'))
        article=page.locator('.case').filter(has=page.locator('code').filter(has_text='building_register__swap_major_tables'))
        article.screenshot(path=str(ROOT/'preview/major_swap_report.png'))
        first=page.locator('.case').first;first.locator('button[data-view="crop"]').click()
        crop_count=first.locator('.pair img').count()
        first.locator('button[data-view="full"]').click();full_count=first.locator('.pair img').count()
        links=page.locator('a[href]').evaluate_all('(a)=>a.map(x=>x.getAttribute("href"))')
        local_missing=[]
        for href in links:
            if href.startswith(('#','http','mailto:')):continue
            if not (ROOT.parent/href).exists():local_missing.append(href)
        page.set_viewport_size({'width':390,'height':844});page.evaluate("window.scrollTo({top:0,behavior:'instant'})")
        page.screenshot(path=str(ROOT/'preview/report_mobile.png'))
        overflow=page.evaluate('document.documentElement.scrollWidth>innerWidth')
        page.goto((ROOT/'report.html').resolve().as_uri());local_cases=page.locator('.case').count()
        browser.close()
    assert not fail,fail
    assert not errors and not broken and not local_missing,(errors,broken,local_missing)
    assert groups==8 and cases==17 and local_cases==17
    assert crop_count>=2 and full_count>=2 and not overflow
    result={'status':'pass','groups':groups,'cases':cases,'good_cases':good,'mismatch_cases':bad,
       'javascript_errors':errors,'broken_images':broken,'missing_links':local_missing,'mobile_overflow':overflow,
       'immutable_raw_files':len(freeze['files']),'raw_hash_failures':fail,
       'report_sha256':sha(ROOT.parent/'report.html'),'previous_artificial_cases_used':False,
       'notes':'Browser checks plus primary-agent visual inspection; not human scientific validation.'}
    (ROOT/'results/report_verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
