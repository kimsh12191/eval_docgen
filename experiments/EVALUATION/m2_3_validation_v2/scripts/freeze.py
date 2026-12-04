import json
from common import EXP, REPO, dump, sha

paths = sorted((EXP / 'scripts').glob('*.py')) + [EXP / 'PREREGISTRATION.md']
paths += sorted((REPO / 'skills/docgen-m2-local/scripts').glob('*.py'))
paths += sorted((REPO / 'skills/docgen-m3-global/scripts').glob('*.py'))
for name in ['controlled_manifest.jsonl', 'natural_manifest.jsonl', 'selection/selected.json']:
    p = EXP / name
    if p.exists(): paths.append(p)
target = EXP / 'prereg_hashes.json'
if target.exists(): raise SystemExit('Already frozen: do not overwrite. Record deviations and use a versioned freeze.')
dump(target, {'stage': 'before_first_score', 'date_local': '2026-12-03',
              'files': [{'path': str(p.relative_to(REPO)), 'sha256': sha(p)} for p in paths]})
print('frozen', len(paths), 'files')
