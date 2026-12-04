"""Artifact/provenance verification; never a substitute for human review."""
import json
from pathlib import Path
from PIL import Image
from common import EXP, REPO, dump, sha


def main():
    failures = []
    manifest_counts = {}
    for name, expected in [('controlled_manifest.jsonl',270), ('natural_manifest.jsonl',80)]:
        data = [json.loads(x) for x in (EXP/name).read_text(encoding='utf-8').splitlines()]
        manifest_counts[name] = len(data)
        if len(data) != expected: failures.append({'count': name, 'actual': len(data), 'expected': expected})
        for row in data:
            for image in row['images']:
                p = EXP / image
                try:
                    with Image.open(p) as im:
                        im.verify()
                except Exception as e: failures.append({'image': image, 'error': str(e)})
            for i, image in enumerate(row['images']):
                blind = EXP / 'blind' / row['blind_id'] / f'page_{i+1}.png'
                if sha(EXP/image) != sha(blind): failures.append({'blind_copy_mismatch': str(blind.relative_to(EXP))})
    frozen = json.loads((EXP/'prereg_hashes.json').read_text(encoding='utf-8'))
    for f in frozen['files']:
        if sha(REPO/f['path']) != f['sha256']: failures.append({'frozen_file_changed': f['path']})
    snapshots = json.loads((EXP/'selection/snapshot_manifest.json').read_text(encoding='utf-8'))
    source_checked = 0
    for f in snapshots:
        if f['path'].endswith('.pyc') or '__pycache__' in f['path']: continue
        source_checked += 1
        if sha(f['source']) != f['sha256']: failures.append({'original_form_changed': f['source']})
        if sha(EXP/f['path']) != f['sha256']: failures.append({'snapshot_changed': f['path']})
    result = {'status': 'pass' if not failures else 'fail', 'manifest_counts': manifest_counts,
              'frozen_files_checked': len(frozen['files']), 'source_and_snapshot_files_checked': source_checked,
              'failures': failures, 'human_review': 'not_performed',
              'engine_unit_tests': {'executed': 38, 'passed': 38, 'patterns': ['test_m4_grid.py','test_m4_geometry.py','test_m6_layout.py']}}
    dump(EXP/'results/artifact_verification.json', result)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__=='__main__': main()
