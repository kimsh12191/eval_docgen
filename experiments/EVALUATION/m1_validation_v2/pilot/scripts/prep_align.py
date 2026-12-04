"""정렬 입력 준비: 맹검 이름의 후보 HTML, 원천 HTML(generated.html), 라벨 키 목록(값 없음), 서식별 정렬 작업 목록."""
import json, re, shutil, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from spec import FORMS, SEEDS, DEFAULT_SEEDS
EXP = Path(__file__).resolve().parents[1]
key = json.loads((EXP / 'blind_key.json').read_text(encoding='utf-8'))
(EXP / 'html').mkdir(exist_ok=True)
for bid, v in key.items():
    if v['kind'] == 'candidate':
        shutil.copy(EXP / 'candidates' / v['form'] / v['slot'].replace('+', '_') / 'candidate.html', EXP / 'html' / f'{bid}.html')
tasks = {}
for f in FORMS:
    seeds = SEEDS.get(f, DEFAULT_SEEDS)['sources']
    d = EXP / 'align' / f; d.mkdir(parents=True, exist_ok=True)
    shutil.copy(EXP / 'sources' / f / f's{seeds[0]}' / 'source.html', d / 'generated.html')
    keys = set()
    for sd in seeds:
        keys |= set(json.loads((EXP / 'sources' / f / f's{sd}' / 'label.json').read_text(encoding='utf-8')))
    keys = sorted({re.sub(r'\.\d+(?=\.|$)', '.*', k) for k in keys})
    (d / 'label_keys.json').write_text(json.dumps({'form': f, 'label_keys': keys, 'note': 'training label key schema only (no values)'}, ensure_ascii=False, indent=1), encoding='utf-8')
    src = sorted(b for b, v in key.items() if v['form'] == f and v['kind'] == 'source')
    cand = sorted(b for b, v in key.items() if v['form'] == f and v['kind'] == 'candidate')
    tasks[f] = {'sources': src, 'candidates': cand}
(EXP / 'align_tasks.json').write_text(json.dumps(tasks, ensure_ascii=False, indent=1), encoding='utf-8')
for f, t in tasks.items():
    print(f, 'SOURCES', ', '.join(t['sources']), '| CANDIDATES', len(t['candidates']))
