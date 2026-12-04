"""Predeclared functional fixtures, exact oracle inputs, and SVG/HTML renders.

These are controlled diagrams, NOT additional natural government/bank forms.
The declarative scene is the oracle. It is never a reader input.
"""
from copy import deepcopy
from html import escape
import json
from pathlib import Path
import random
import shutil
import os
from common import EXP, REPO, dump, sha

PROFILES = [
    ('simple', 4, 3, False, False), ('wide', 4, 6, False, False),
    ('tall', 9, 3, False, False), ('merged', 5, 4, True, False),
    ('dense', 10, 6, True, False), ('mixed', 5, 5, True, True),
    ('two_column', 6, 4, False, True), ('small_table', 4, 4, True, True),
    ('unequal', 7, 5, True, False), ('many_rows', 12, 4, False, True),
]
# top, geometry, global: '=' requires exact equality in oracle layer;
# '<' means strictly less than the matching C0 score. No approval threshold.
VARIANTS = {
    'C0': ('=', '=', '='), 'C1_style': ('=', '=', '='),
    'C2_values': ('=', '=', '='), 'C3_semantic_swap': ('=', '=', '='),
    'L1_merge_1': ('<', '<', '='), 'L1_merge_2': ('<', '<', '='),
    'L1_merge_3': ('<', '<', '='), 'L2_split': ('conditional', 'conditional', '='),
    'L3_delete_row': ('<', '<', '='), 'L3_add_row': ('<', '<', '='),
    'L3_delete_col': ('<', '<', '='),
    'L4_width_5': ('=', '<', '='), 'L4_width_10': ('=', '<', '='),
    'L4_width_15': ('=', '<', '='), 'L5_height': ('=', '<', '='),
    'G1_move_5': ('=', '=', '<'), 'G1_move_10': ('=', '=', '<'),
    'G1_move_15': ('=', '=', '<'), 'G2_scale': ('=', '=', '<'),
    'G3_text_move': ('=', '=', '<'), 'X1_merge_move': ('<', '<', '<'),
    'X2_width_scale': ('=', '<', '<'),
    'B1_same_type_swap': ('=', '=', '='),
    'B2_equivalent_region_split': ('=', '=', '='),
    'B3_graphic_delete': ('=', '=', '<'), 'B4_table_delete': ('zero', 'zero', '<'),
    'B5_extra_page': ('=', '=', 'half'),
}


def base_scene(profile):
    name, rows, cols, merged, mixed = profile
    grid = [[f'c{r}_{c}' for c in range(cols)] for r in range(rows)]
    if merged:
        grid[0][1] = grid[0][0]
    width = 54 if mixed else 80
    height = 40 if mixed else 50
    box = [10, 22, 10 + width, 22 + height]
    x = [box[0] + width * c / cols for c in range(cols + 1)]
    y = [box[1] + height * r / rows for r in range(rows + 1)]
    if name == 'unequal':
        x = [10, 18, 34, 58, 74, 90]
    regions = [
        {'type': 'heading', 'bbox': [10, 5, 90, 10], 'text': '문서 구조 검증'},
        {'type': 'text', 'bbox': [10, 13, 90, 18], 'text': '신청인·거래 정보와 안내 문구'},
        {'type': 'table', 'bbox': box, 'text': '표 영역'},
        {'type': 'text', 'bbox': [10, 80, 68, 88], 'text': '유의사항: 신청 내용과 서명을 확인합니다.'},
        {'type': 'graphic', 'bbox': [77, 82, 87, 92], 'text': '도형'},
    ]
    if mixed:
        regions.append({'type': 'text', 'bbox': [69, 22, 90, 62], 'text': '본문 열: 안내·약정·설명'})
    return {'name': name, 'grid': grid, 'x': x, 'y': y, 'regions': regions,
            'style': 'default', 'value_mode': 'default', 'extra_page': False}


def merge(scene, n):
    g = scene['grid']
    for r in range(1, n + 1):
        g[r][-2] = g[r][-1] = f'merged{r}'


def affine_table(scene, sx=1, sy=1, dx=0, dy=0):
    box = next(r['bbox'] for r in scene['regions'] if r['type'] == 'table')
    ox, oy = box[:2]
    scene['x'] = [ox + (v - ox) * sx + dx for v in scene['x']]
    scene['y'] = [oy + (v - oy) * sy + dy for v in scene['y']]
    box[:] = [scene['x'][0], scene['y'][0], scene['x'][-1], scene['y'][-1]]


def variant_scene(base, variant):
    s = deepcopy(base)
    if variant == 'C1_style': s['style'] = 'blue'
    elif variant == 'C2_values': s['value_mode'] = 'new'
    elif variant == 'C3_semantic_swap': s['value_mode'] = 'swap'
    elif variant.startswith('L1_merge_'): merge(s, int(variant.rsplit('_', 1)[1]))
    elif variant == 'L2_split':
        s['grid'] = [[f's{r}_{c}' for c in range(len(row))] for r, row in enumerate(s['grid'])]
    elif variant == 'L3_delete_row':
        s['grid'].pop()
        y0, y1 = s['y'][0], s['y'][-1]
        s['y'] = [y0 + (y1 - y0) * i / len(s['grid']) for i in range(len(s['grid']) + 1)]
    elif variant == 'L3_add_row':
        s['grid'].append([f'added{c}' for c in range(len(s['grid'][0]))])
        y0, y1 = s['y'][0], s['y'][-1]
        s['y'] = [y0 + (y1 - y0) * i / len(s['grid']) for i in range(len(s['grid']) + 1)]
    elif variant == 'L3_delete_col':
        for row in s['grid']: row.pop()
        x0, x1 = s['x'][0], s['x'][-1]
        s['x'] = [x0 + (x1 - x0) * i / len(s['grid'][0]) for i in range(len(s['grid'][0]) + 1)]
    elif variant.startswith('L4_width_') or variant == 'X2_width_scale':
        amount = int(variant.rsplit('_', 1)[1]) if variant.startswith('L4') else 10
        s['x'][1] += (s['x'][2] - s['x'][1]) * amount / 20
    elif variant == 'L5_height':
        s['y'][1] += (s['y'][2] - s['y'][1]) * .5
    elif variant.startswith('G1_move_'):
        affine_table(s, dx=int(variant.rsplit('_', 1)[1]) / 3)
    elif variant == 'G2_scale': affine_table(s, sx=.85, sy=.85)
    elif variant == 'G3_text_move':
        r = s['regions'][3]
        r['bbox'][0] += 12; r['bbox'][2] += 12
    elif variant == 'X1_merge_move': merge(s, 1); affine_table(s, dx=5)
    elif variant == 'B1_same_type_swap':
        s['regions'][1]['text'], s['regions'][3]['text'] = s['regions'][3]['text'], s['regions'][1]['text']
    elif variant == 'B2_equivalent_region_split':
        r = s['regions'].pop(3); a, b, c, d = r['bbox']; mid = (a + c) / 2
        s['regions'] += [dict(r, bbox=[a, b, mid, d]), dict(r, bbox=[mid, b, c, d])]
    elif variant == 'B3_graphic_delete': s['regions'] = [r for r in s['regions'] if r['type'] != 'graphic']
    elif variant == 'B4_table_delete': s['regions'] = [r for r in s['regions'] if r['type'] != 'table']
    elif variant == 'B5_extra_page': s['extra_page'] = True
    if variant == 'X2_width_scale': affine_table(s, sx=.85, sy=.85)
    return s


def oracle(scene):
    has_table = any(r['type'] == 'table' for r in scene['regions'])
    local = {'complete': True, 'unknown_ids': [], 'tables': []}
    if has_table:
        local['tables'].append({'id': 'main', 'grid': scene['grid'],
                                'x_edges': scene['x'], 'y_edges': scene['y']})
    glob = {'complete': True, 'pages': [{'regions': [{k: r[k] for k in ('type', 'bbox')} for r in scene['regions']]}]}
    if scene['extra_page']: glob['pages'].append({'regions': [{'type': 'text', 'bbox': [10, 10, 90, 20]}]})
    return local, glob


def scene_html(scene):
    """SVG has declared cell rectangles, with clipped contents. Page is 800x1100."""
    color = '#205c91' if scene['style'] == 'blue' else '#222222'
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" preserveAspectRatio="none" width="800" height="1100">', '<rect width="100" height="100" fill="white"/>']
    for i, r in enumerate(scene['regions']):
        x, y, X, Y = r['bbox']
        if r['type'] == 'table':
            bounds = {}
            for ri, row in enumerate(scene['grid']):
                for ci, cell in enumerate(row):
                    if cell not in bounds: bounds[cell] = [ci, ri, ci + 1, ri + 1]
                    else: bounds[cell][2] = max(bounds[cell][2], ci + 1); bounds[cell][3] = max(bounds[cell][3], ri + 1)
            for n, (cell, (c0, r0, c1, r1)) in enumerate(bounds.items()):
                a, b, c, d = scene['x'][c0], scene['y'][r0], scene['x'][c1], scene['y'][r1]
                txt = f'{n + 1:02d}' if scene['value_mode'] == 'default' else f'{99 - n:02d}'
                if scene['value_mode'] == 'swap': txt = f'{(n + 1) % len(bounds) + 1:02d}'
                parts += [f'<rect x="{a}" y="{b}" width="{c-a}" height="{d-b}" fill="white" stroke="{color}" stroke-width=".16"/>',
                          f'<text x="{a+.5}" y="{(b+d)/2+.5}" font-size="1.4" fill="{color}">{txt}</text>']
        elif r['type'] == 'graphic':
            parts += [f'<rect x="{x}" y="{y}" width="{X-x}" height="{Y-y}" fill="#dce6e4" stroke="{color}" stroke-width=".2"/>',
                      f'<path d="M{x+1} {Y-1} L{x+3} {y+4} L{X-1} {y+1}" fill="none" stroke="{color}" stroke-width=".4"/>']
        else:
            parts.append(f'<rect x="{x}" y="{y}" width="{X-x}" height="{Y-y}" fill="#f3f3f3"/>')
            parts.append(f'<text x="{x+.5}" y="{y+min(2.5,(Y-y)*.7)}" font-size="{2 if r["type"]=="heading" else 1.3}" fill="{color}">{escape(r["text"])}</text>')
            if Y-y > 10:
                for yy in range(int(y+6), int(Y-1), 3):
                    parts.append(f'<text x="{x+.5}" y="{yy}" font-size="1.2" fill="{color}">문서의 안내 사항과 약정 내용을 확인합니다.</text>')
    parts.append('</svg>')
    extra = '<section class="page"><p style="margin:100px 80px">추가 페이지 안내</p></section>' if scene['extra_page'] else ''
    return '<!doctype html><meta charset="utf-8"><style>body{margin:0}.page{width:800px;height:1100px;overflow:hidden;font-family:"Malgun Gothic",sans-serif}svg{display:block}</style><section class="page">' + ''.join(parts) + '</section>' + extra


def build():
    from playwright.sync_api import sync_playwright
    manifest = []
    documents = []
    rng = random.Random(20261203)
    browser_path = Path.home() / 'AppData/Local/ms-playwright/chromium_headless_shell-1248/chrome-headless-shell-win64/chrome-headless-shell.exe'
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=str(browser_path), headless=True)
        page = browser.new_page(viewport={'width': 900, 'height': 1200})
        for profile in PROFILES:
            base = base_scene(profile)
            for variant, expect in VARIANTS.items():
                scene = variant_scene(base, variant)
                folder = EXP / 'controlled' / profile[0] / variant
                folder.mkdir(parents=True, exist_ok=True)
                loc, glo = oracle(scene)
                dump(folder / 'scene.json', scene)
                dump(folder / 'oracle_local.json', loc)
                dump(folder / 'oracle_global.json', glo)
                html = scene_html(scene)
                (folder / 'document.html').write_text(html, encoding='utf-8')
                page.set_content(html)
                page.evaluate('document.fonts.ready')
                imgs = []
                for n, el in enumerate(page.locator('.page').all()):
                    img = folder / f'page_{n+1}.png'
                    el.screenshot(path=str(img))
                    imgs.append(str(img.relative_to(EXP)))
                blind = 'D' + ''.join(rng.choices('23456789ABCDEFGHJKLMNPQRSTUVWXYZ', k=8))
                blind_dir = EXP / 'blind' / blind
                blind_dir.mkdir(parents=True, exist_ok=True)
                for n, im in enumerate(imgs): shutil.copy2(EXP / im, blind_dir / f'page_{n+1}.png')
                expected = dict(zip(('topology', 'geometry', 'global'), expect))
                if variant == 'L2_split':
                    expected['topology'] = expected['geometry'] = '<' if profile[3] else '='
                entry = {'item_id': f'{profile[0]}__{variant}', 'tier': 'controlled', 'profile': profile[0],
                         'variant': variant, 'expected': expected, 'path': str(folder.relative_to(EXP)),
                         'blind_id': blind, 'images': imgs, 'post_hoc': False}
                manifest.append(entry)
                documents.append({'blind_id': blind, 'images': [f'blind/{blind}/page_{i+1}.png' for i in range(len(imgs))],
                                  'complete': False, 'read_status': 'pending'})
            print('controlled', profile[0], len(VARIANTS), flush=True)
        browser.close()
    (EXP / 'controlled_manifest.jsonl').write_text(''.join(json.dumps(x, ensure_ascii=False) + '\n' for x in manifest), encoding='utf-8')
    dump(EXP / 'reader_jobs/controlled_documents.json', documents)
    return manifest


if __name__ == '__main__':
    build()
