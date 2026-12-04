"""판독 무결성 검사(공유 임시 폴더 스크립트 충돌 대비): JSON 유효, document_id = 파일 이름, page_count = 쪽 수,
그리고 판독 값이 자기 문서의 DOM 값과 가장 많이 겹치는지(다른 서식 값이 섞이지 않았는지)."""
import json, re, sys
from pathlib import Path
EXP = Path(__file__).resolve().parents[1]
key = json.loads((EXP / 'blind_key.json').read_text(encoding='utf-8'))
dom = {}
for p in (EXP / 'candidates').glob('*/*/perturbation.json'):
    d = json.loads(p.read_text(encoding='utf-8'))
    dom.setdefault(d['form'], set()).update(v for v in d['dom'].values() if v and len(v) >= 4)
for p in (EXP / 'sources').glob('*/*/label.json'):
    dom.setdefault(p.parts[-3], set()).update(v for v in json.loads(p.read_text(encoding='utf-8')).values() if v and len(v) >= 4)
norm = lambda s: re.sub(r'\s+', '', s)
dom = {f: {norm(v) for v in vs} for f, vs in dom.items()}
bad = 0
for bid, info in sorted(key.items()):
    p = EXP / 'reads' / f'{bid}.json'
    if not p.exists():
        continue
    try:
        r = json.loads(p.read_text(encoding='utf-8'))
    except Exception as e:
        print(bid, 'INVALID JSON', e); bad += 1; continue
    probs = []
    if r.get('document_id') != bid: probs.append(f"document_id={r.get('document_id')}")
    if r.get('page_count') != len(info['pages']): probs.append(f"page_count={r.get('page_count')} expected {len(info['pages'])}")
    vals = set()
    def walk(x):
        if isinstance(x, dict):
            for k, v in x.items():
                if k in ('value', 'text', 'raw_text') and isinstance(v, str) and len(v) >= 4: vals.add(norm(v))
                else: walk(v)
        elif isinstance(x, list):
            for v in x: walk(v)
    walk(r)
    score = {f: sum(any(v in d or d in v for d in ds) for v in vals) for f, ds in dom.items()}
    best = max(score, key=score.get)
    if best != info['form'] and score[best] > score[info['form']]:
        probs.append(f'values look like {best} ({score[best]}) not {info["form"]} ({score[info["form"]]})')
    if probs:
        bad += 1; print(bid, info['form'], info['slot'], info['model'], '|', '; '.join(probs))
print('checked', sum(1 for b in key if (EXP / 'reads' / f'{b}.json').exists()), 'of', len(key), 'problems', bad)
