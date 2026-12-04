"""Image-only OpenCV baseline, NOT a VLM or validated general document reader.

Receives only randomized image jobs. No HTML, scene, oracle or expected grid is
read during extraction. Frozen constants; evaluated without per-case tuning.
Only largest ruled grid is attempted. Thus scope is explicitly incomplete for
natural multi-table documents; no natural whole-document pass can result.
"""
import json
from pathlib import Path
import cv2
import numpy as np
from common import EXP, dump, engines


def groups(indices):
    out = []
    for x in indices:
        if not out or x > out[-1][-1]+1: out.append([int(x)])
        else: out[-1].append(int(x))
    return [sum(g)/len(g) for g in out]


def read_image(path):
    im = cv2.imdecode(np.fromfile(str(path), dtype=np.uint8), cv2.IMREAD_GRAYSCALE)
    h, w = im.shape
    binary = (im < 180).astype('uint8') * 255
    hor = cv2.morphologyEx(binary, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (max(20, w//30), 1)))
    ver = cv2.morphologyEx(binary, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (1, max(16, h//50))))
    lines = cv2.bitwise_or(hor, ver)
    contours, _ = cv2.findContours(lines, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    candidates = []
    for c in contours:
        x, y, W, H = cv2.boundingRect(c)
        if W*H > w*h*.025 and W > w*.2 and H > h*.08:
            candidates.append((W*H, x, y, W, H))
    if not candidates: return None, {'reason': 'no sufficiently large ruled grid', 'candidates': 0}
    _, x, y, W, H = max(candidates)
    xs = groups(np.where((ver[y:y+H, x:x+W] > 0).sum(axis=0) > max(10, H*.12))[0])
    ys = groups(np.where((hor[y:y+H, x:x+W] > 0).sum(axis=1) > max(10, W*.12))[0])
    if len(xs)<2 or len(ys)<2 or (len(xs)-1)*(len(ys)-1) > 1000:
        return None, {'reason': 'ambiguous axes', 'candidates': len(candidates)}
    _, labels = cv2.connectedComponents((lines[y:y+H, x:x+W] == 0).astype('uint8'), connectivity=4)
    grid = []
    for ya, yb in zip(ys, ys[1:]):
        row = []
        for xa, xb in zip(xs, xs[1:]):
            lab = int(labels[int((ya+yb)/2), int((xa+xb)/2)])
            if not lab: return None, {'reason': 'slot center is boundary', 'candidates': len(candidates)}
            row.append('p'+str(lab))
        grid.append(row)
    return {'id': 'local_1', 'grid': grid, 'x_edges': [v+x for v in xs], 'y_edges': [v+y for v in ys]}, {'candidates': len(candidates), 'bbox': [x, y, x+W, y+H]}


def main():
    jobs = json.loads((EXP / 'reader_jobs/controlled_documents.json').read_text(encoding='utf-8'))
    rows = []
    for job in jobs:
        tables, audit = [], []
        for n, image in enumerate(job['images']):
            table, info = read_image(EXP / image)
            audit.append({'page': n+1, **info})
            if table:
                table.update(page=n+1)
                tables.append(table)
        # Largest-grid baseline inventory is not certified as exhaustive.
        result = {'complete': False, 'unknown_ids': [], 'tables': tables,
                  'reader': 'opencv_ruled_grid_baseline_v1', 'inventory_policy': 'largest-grid-per-page; not exhaustive',
                  'image_paths': job['images'], 'context_independence': 'algorithm image-only', 'audit': audit}
        dump(EXP / 'reads/opencv' / (job['blind_id']+'.json'), result)
        rows.append({'blind_id': job['blind_id'], 'tables': len(tables)})
    dump(EXP / 'results/opencv_extraction_inventory.json', rows)
    print('image-only extracts', len(rows))


def evaluate():
    local_engine, _ = engines()
    manifest = [json.loads(x) for x in (EXP / 'controlled_manifest.jsonl').read_text(encoding='utf-8').splitlines()]
    rows = []
    for item in manifest:
        read = json.loads((EXP / 'reads/opencv' / (item['blind_id']+'.json')).read_text(encoding='utf-8'))
        truth = json.loads((EXP / item['path'] / 'oracle_local.json').read_text(encoding='utf-8'))
        # A closed oracle inventory permits per-table extraction evaluation only.
        # This is not a blind whole-document completeness decision.
        if len(truth['tables']) == 1 and len(read['tables']) == 1:
            cand = {'complete': True, 'unknown_ids': [], 'tables': [dict(read['tables'][0], id='main')]}
            try:
                result = local_engine(truth, cand)
                rows.append({'item_id': item['item_id'], 'blind_id': item['blind_id'],
                             'status': 'per_table_compared_using_oracle_inventory',
                             'topology': result['topology']['score'], 'geometry': result['geometry']['score']})
            except ValueError as e:
                rows.append({'item_id': item['item_id'], 'status': 'invalid_grid', 'error': str(e)})
        else:
            rows.append({'item_id': item['item_id'], 'status': 'inventory_only',
                         'expected_tables': len(truth['tables']), 'detected_tables': len(read['tables'])})
    scores = [r for r in rows if 'topology' in r]
    summary = {'reader': 'opencv_ruled_grid_baseline_v1', 'not_vlm': True, 'pairs': len(rows),
               'per_table_compared': len(scores), 'exact_topology': sum(abs(r['topology']-1)<1e-9 for r in scores),
               'mean_geometry': sum(r['geometry'] for r in scores)/len(scores) if scores else None,
               'failed_or_unresolved': [r for r in rows if r.get('status') == 'invalid_grid' or ('topology' in r and r['topology'] < 1-1e-9)],
               'limitations': ['synthetic ruled diagrams only', 'oracle inventory used only after raw extraction for per-table evaluation', 'no independent VLM or whole-document completeness validation']}
    dump(EXP / 'results/opencv_per_table_rows.json', rows)
    dump(EXP / 'results/opencv_summary.json', summary)
    print(json.dumps({k: v for k, v in summary.items() if k != 'failed_or_unresolved'}, ensure_ascii=False))


if __name__ == '__main__':
    import sys
    if '--evaluate' in sys.argv: evaluate()
    else: main()
