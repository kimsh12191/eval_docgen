"""Check final reader report in Chromium, including filters and overlays."""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright
from common import EXP, dump, sha


def main():
    errors=[]
    exe=Path.home()/'AppData/Local/ms-playwright/chromium_headless_shell-1248/chrome-headless-shell-win64/chrome-headless-shell.exe'
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=str(exe),headless=True)
        page=browser.new_page(viewport={'width':1440,'height':1100},device_scale_factor=1)
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.goto((EXP/'report.html').resolve().as_uri())
        page.evaluate("document.querySelectorAll('img').forEach(x=>x.loading='eager')")
        page.wait_for_function("Array.from(document.images).every(x=>x.complete)")
        broken=page.evaluate("Array.from(document.images).filter(x=>!x.naturalWidth).map(x=>x.src)")
        counts={'all':page.locator('.case:visible').count()}
        for key in ('good','problem','uncertain'):
            page.locator(f'button[data-filter="{key}"]').click()
            counts[key]=page.locator('.case:visible').count()
        page.locator('button[data-filter="all"]').click()
        page.evaluate("window.scrollTo({top:0,behavior:'instant'})")
        page.screenshot(path=str(EXP/'preview/report_desktop.png'))
        page.locator('#case-6 button[data-overlay="m3"]').click()
        mode=page.locator('body').get_attribute('data-overlay')
        page.locator('#case-6').screenshot(path=str(EXP/'preview/report_same_image_overlay.png'))
        frame_error=page.evaluate("Math.max(...Array.from(document.querySelectorAll('.canvas')).map(c=>Math.abs(c.querySelector('img').getBoundingClientRect().height-c.querySelector('svg').getBoundingClientRect().height)))")
        page.locator('#case-5 button[data-overlay="m2"]').click()
        m2_mode=page.locator('body').get_attribute('data-overlay')
        page.set_viewport_size({'width':390,'height':844})
        page.locator('button[data-filter="all"]').click()
        page.evaluate('window.scrollTo(0,0)')
        page.screenshot(path=str(EXP/'preview/report_mobile.png'))
        overflow=page.evaluate('document.documentElement.scrollWidth>window.innerWidth')
        rows=page.locator('#all-body tr').count()
        noise=page.locator('#noise-body tr').count()
        browser.close()
    assert counts=={'all':9,'good':4,'problem':2,'uncertain':3},counts
    assert rows==17 and noise==7
    assert not errors and not broken,(errors,broken)
    assert mode=='m3' and m2_mode=='m2'
    assert frame_error<1 and not overflow,(frame_error,overflow)
    dump(EXP/'results/report_html_verification.json',{'status':'pass','filters':counts,
          'comparison_rows':rows,'repeat_rows':noise,'broken_images':broken,'javascript_errors':errors,
          'overlay_alignment_height_error_px':frame_error,'mobile_horizontal_overflow':overflow,
          'report_sha256':sha(EXP/'report.html'),
          'data_files_unchanged':[{'path':name,'sha256':sha(EXP/name)} for name in
             ['results/independent_summary.json','results/layer_a_summary.json','reads/independent/raw_freeze.json']],
          'screenshots':['preview/report_desktop.png','preview/report_same_image_overlay.png','preview/report_mobile.png']})
    print(json.dumps({'filters':counts,'rows':rows,'repeat':noise,'js_errors':errors,'broken_images':broken,'mobile_overflow':overflow}))


if __name__=='__main__':main()
