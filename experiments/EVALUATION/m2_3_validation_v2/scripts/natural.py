"""Actual form image-preserving HTML transforms; no oracle/pseudo VLM reads.

Images are embedded in HTML and transformed by Chromium. This track tests page
transform invariance and supplies natural blind read jobs. Cell edits are in the
separate controlled track; these are not claimed as natural Local sensitivity.
"""
import base64
from html import escape
import json
from pathlib import Path
import random
import shutil
from PIL import Image
from common import EXP, dump, sha

CONDITIONS = {
    'C0': {'scale': 1, 'dx': 0, 'expected': ['=', '=', '=']},
    'G_move_1': {'scale': 1, 'dx': .01, 'expected': ['=', '=', '<']},
    'G_move_3': {'scale': 1, 'dx': .03, 'expected': ['=', '=', '<']},
    'G_scale_90': {'scale': .9, 'dx': .05, 'expected': ['=', '=', '<']},
    'G_extra_page': {'scale': 1, 'dx': 0, 'extra': True, 'expected': ['=', '=', 'n/(n+1)']},
}


def main():
    from playwright.sync_api import sync_playwright
    import cv2
    import numpy as np
    selected = json.loads((EXP / 'selection/selected.json').read_text(encoding='utf-8'))
    rng = random.Random(29122026)
    manifest, jobs = [], []
    exe = Path.home() / 'AppData/Local/ms-playwright/chromium_headless_shell-1248/chrome-headless-shell-win64/chrome-headless-shell.exe'
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=str(exe), headless=True)
        page = browser.new_page(viewport={'width': 1300, 'height': 1300})
        for src in selected:
            source_pages = []
            for path in src['images']:
                im = Image.open(EXP / path)
                width, height = im.size
                # Source pixel audit solely detects clipping confounds, not M2/M3 labels.
                arr = np.array(im.convert('RGB'))
                mask = np.min(arr, axis=2) < 160
                yy, xx = np.where(mask)
                bbox = [float(xx.min()/width), float(yy.min()/height), float(xx.max()/width), float(yy.max()/height)] if len(xx) else None
                source_pages.append({'path': path, 'width': 800, 'height': round(800*height/width),
                                     'content_bbox_fraction': bbox,
                                     'data': base64.b64encode((EXP / path).read_bytes()).decode('ascii')})
            for condition, op in CONDITIONS.items():
                folder = EXP / 'natural' / src['id'] / condition
                folder.mkdir(parents=True, exist_ok=True)
                blocks, clipping = [], []
                for n, p in enumerate(source_pages):
                    w, h = p['width'], p['height']; dx = w*op['dx']; dy = h*(1-op['scale'])/2
                    blocks.append(f'<section class="page" style="width:{w}px;height:{h}px"><img src="data:image/png;base64,{p["data"]}" style="width:{w}px;height:{h}px;transform:translate({dx}px,{dy}px) scale({op["scale"]});transform-origin:0 0"></section>')
                    b = p['content_bbox_fraction']
                    clipped = bool(b and (b[2]*op['scale']+op['dx'] > 1 or b[3]*op['scale']+(1-op['scale'])/2 > 1))
                    clipping.append({'page': n+1, 'source_content_bbox_fraction': b, 'content_clip_expected': clipped})
                if op.get('extra'):
                    blocks.append(f'<section class="page" style="width:800px;height:{source_pages[-1]["height"]}px"><p style="padding:80px">추가 안내 페이지</p></section>')
                html = '<!doctype html><meta charset="utf-8"><style>body{margin:0}.page{position:relative;overflow:hidden;background:white;margin:0}img{position:absolute;left:0;top:0;display:block}</style>' + ''.join(blocks)
                # Self-contained HTML intentionally keeps exact source pixels, no reflow.
                (folder / 'document.html').write_text(html, encoding='utf-8')
                page.set_content(html)
                page.wait_for_function('Array.from(document.images).every(x=>x.complete && x.naturalWidth>0)')
                images = []
                for n, el in enumerate(page.locator('.page').all()):
                    path = folder / f'page_{n+1}.png'
                    el.screenshot(path=str(path))
                    images.append(str(path.relative_to(EXP)))
                bid = 'N' + ''.join(rng.choices('23456789ABCDEFGHJKLMNPQRSTUVWXYZ', k=8))
                blind = EXP / 'blind' / bid
                blind.mkdir(parents=True, exist_ok=True)
                for n, img in enumerate(images): shutil.copy2(EXP / img, blind / f'page_{n+1}.png')
                entry = {'item_id': src['id']+'__'+condition, 'tier': 'natural', 'form': src['id'],
                         'variant': condition, 'reference': src['id']+'__C0',
                         'expected': dict(zip(('topology', 'geometry', 'global'), op['expected'])),
                         'images': images, 'blind_id': bid, 'source_provenance': src['provenance'],
                         'page_count': len(images), 'clip_audit': clipping,
                         'clipping_confound': any(x['content_clip_expected'] for x in clipping),
                         'limitations': ['bitmap-backed HTML transform; no reflow', 'no natural cell edits in this track'],
                         'post_hoc': False}
                manifest.append(entry)
                jobs.append({'blind_id': bid, 'images': [f'blind/{bid}/page_{n+1}.png' for n in range(len(images))], 'read_status': 'pending'})
            print('natural', src['id'], len(CONDITIONS), 'conditions', flush=True)
        browser.close()
    (EXP / 'natural_manifest.jsonl').write_text(''.join(json.dumps(x, ensure_ascii=False)+'\n' for x in manifest), encoding='utf-8')
    dump(EXP / 'reader_jobs/natural_documents.json', jobs)


if __name__ == '__main__': main()
