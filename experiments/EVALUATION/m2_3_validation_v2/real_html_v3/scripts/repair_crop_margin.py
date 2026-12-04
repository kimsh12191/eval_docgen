"""Replace two polluted crop inputs with exact native table screenshots.

Original crop PNGs/reads/first-pass scores remain immutable. This corrects input
scope, not any visually read cells. Fresh blind context must read replacements.
"""
import json,hashlib
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]

def main():
    out=ROOT/'reader_jobs/crop_replacements.json'
    if out.exists():raise SystemExit('Already prepared')
    pairs=[('RM6PQ4JHE2','RSCOPEBUILDING','building_register','t0'),
           ('RLFUCEPV2F','RSCOPECORPORATE','corporate_registry','t1')]
    exe=Path.home()/'AppData/Local/ms-playwright/chromium_headless_shell-1248/chrome-headless-shell-win64/chrome-headless-shell.exe'
    records=[]
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=str(exe),headless=True)
        page=browser.new_page(viewport={'width':1300,'height':1400},device_scale_factor=1)
        for old,bid,form,tid in pairs:
            source=ROOT/'native_dom'/form/'baseline.html'
            page.goto(source.as_uri());page.evaluate('document.fonts.ready')
            folder=ROOT/'blind/m2'/bid;folder.mkdir(parents=True,exist_ok=True)
            p=folder/'page_1.png';page.locator(f'table[data-tid="{tid}"]').screenshot(path=str(p))
            records.append({'old_blind_id':old,'blind_id':bid,'metric':'m2',
                 'images':[str(p.relative_to(ROOT))],
                 'source_html':str(source.relative_to(ROOT)),'selector':f'table[data-tid="{tid}"]',
                 'reason':'Previous 3px context margin included an adjacent table row/fragment. Exact element screenshot removes neighbour pixels; target HTML/grid unchanged.',
                 'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
        browser.close()
    out.write_text(json.dumps({'replacements':records,'stage':'input-scope correction after visual audit; original raw and first-pass results preserved'},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    job=ROOT/'reader_jobs/jobs/m2_crop_scope.md'
    lines=['# Independent real-table crop reading',
      'Read ONLY this job, ../m2_prompt.md, and exact images below. Do not inspect any other job/read/result/HTML/script/manifest.',
      'Actually open each image with view_image. Read each independently. Anonymous physical grid labels, image-pixel x_edges/y_edges, complete/unknown, no scores/comparisons.',
      'Save reads/independent/m2_crop_scope/<blind_id>.json relative to real_html_v3. Include reader_provenance context_independence=true, method=visual_image_read, image_paths. No subagents.','']
    for r in records:lines+=['## '+r['blind_id'],str((ROOT/r['images'][0]).resolve()),'']
    job.write_text('\n'.join(lines),encoding='utf-8')
    print('Fresh reader job:',job)

if __name__=='__main__':main()
