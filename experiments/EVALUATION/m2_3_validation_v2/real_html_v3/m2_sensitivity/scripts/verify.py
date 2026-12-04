"""Verify repeated-read report, immutable raw data, and actual render provenance."""
import hashlib,json
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    frozen=load(ROOT/'frozen_artifact_hashes.json');raw=load(ROOT/'reads/raw_freeze.json');errors=[]
    if sha(ROOT/'manifest.json')!=frozen['manifest_sha256']:errors.append('Manifest changed')
    for path,digest in frozen['files'].items():
        if sha(ROOT/path)!=digest:errors.append(path)
    for f in raw['files']:
        if sha(ROOT/f['path'])!=f['sha256']:errors.append(f['path'])
        d=load(ROOT/f['path'])
        if d.get('reader_provenance',{}).get('context_independence') is not True:errors.append('provenance:'+f['path'])
    m=load(ROOT/'manifest.json');s=load(ROOT/'results/summary.json')
    assert m['successful_count']==25 and s['variants']==25 and s['raw_reads']==59
    assert all(r['outside_bbox_audit']['passed'] and r['content_character_multiset_preserved'] and not r['overflow_new_cell_ids'] for r in m['records'])
    (ROOT/'preview').mkdir(exist_ok=True)
    js=[];exe=Path.home()/'AppData/Local/ms-playwright/chromium_headless_shell-1248/chrome-headless-shell-win64/chrome-headless-shell.exe'
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=str(exe),headless=True);page=browser.new_page(viewport={'width':1450,'height':1100})
        page.on('pageerror',lambda e:js.append(str(e)));page.goto((ROOT/'report.html').resolve().as_uri())
        page.evaluate("document.querySelectorAll('img').forEach(i=>i.loading='eager')");page.wait_for_function('Array.from(document.images).every(i=>i.complete)')
        broken=page.evaluate('Array.from(document.images).filter(i=>!i.naturalWidth).map(i=>i.src)')
        assert page.locator('.series').count()==9 and page.locator('.plot svg').count()==18
        page.screenshot(path=str(ROOT/'preview/report_top.png'))
        first=page.locator('.series').first;first.locator('button[data-k="1"]').click()
        assert first.locator('.level-title').inner_text()=='1개 편집'
        first.locator('button[data-k="6"]').click()
        first.screenshot(path=str(ROOT/'preview/merge_ladder.png'))
        split=page.locator('.series').filter(has=page.locator('h2').filter(has_text='기존 셀을 더 잘게 분할'))
        split.screenshot(path=str(ROOT/'preview/split_ladder.png'))
        links=page.locator('a[href]').evaluate_all('(a)=>a.map(x=>x.getAttribute("href"))')
        missing=[href for href in links if not href.startswith(('#','http')) and not (ROOT/href).exists()]
        page.set_viewport_size({'width':390,'height':844});page.evaluate("window.scrollTo({top:0,behavior:'instant'})")
        page.screenshot(path=str(ROOT/'preview/report_mobile.png'));overflow=page.evaluate('document.documentElement.scrollWidth>innerWidth')
        browser.close()
    assert not errors and not js and not broken and not missing and not overflow,(errors,js,broken,missing,overflow)
    result={'status':'pass','variants':25,'raw_reads':59,'series':9,'plots':18,'data_hash_failures':errors,
      'javascript_errors':js,'broken_images':broken,'missing_links':missing,'mobile_overflow':overflow,
      'report_sha256':sha(ROOT/'report.html'),'source_artifact_count':len(frozen['files']),
      'raw_files_verified':len(raw['files']),'notes':'Artifact/browser verification, not a human review or calibrated noise guarantee.'}
    (ROOT/'results/report_verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
