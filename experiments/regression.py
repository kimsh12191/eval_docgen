"""Replay the frozen image observations and compare entire public metric objects."""
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json
import os
from pathlib import Path

from astra_eval.engine import evaluate, public
from astra_eval.m1.verification import apply
from experiments.bench import load
from experiments.hybrid.bench_hybrid import load_v3


def digest(data):
    raw = json.dumps(public(data), ensure_ascii=False, sort_keys=True, separators=(',', ':'))
    return hashlib.sha256(raw.encode()).hexdigest()


def replay(eid):
    if eid.startswith('P'):
        folder = next(p for p in (Path('results/transfer/v3'), Path('results/transfer/v3-extra')) if (p / (eid+'.json')).exists())
        pages = load_v3(folder, eid)
    else:
        pages = load(eid)
    data = evaluate(pages['src'], pages['gen'])
    checks = {key: digest(v) for key, v in data['metrics'].items()}
    checks['issues'] = digest(data['issues'])
    checks['usage'] = digest(apply(data))
    checks['M1_local'] = digest(data['metrics']['M1'])
    return dict(eid=eid, **checks)


def run():
    if os.environ.get('PYTHONHASHSEED') != '0':
        raise SystemExit('Set PYTHONHASHSEED=0 to reproduce the reference run.')
    out = Path('results/work/refactor')
    before = [json.loads(line) for line in (out/'before.jsonl').read_text().splitlines()]
    if len(before) != 400 or len({r['eid'] for r in before}) != 400:
        raise ValueError('Expected 400 distinct reference results')
    differences = {}
    with (out/'after.jsonl').open('w', encoding='utf8') as f, ProcessPoolExecutor(3) as pool:
        for old, new in zip(before, pool.map(replay, [row['eid'] for row in before]), strict=True):
            print(json.dumps(new), file=f, flush=True)
            if old != new:
                differences[old['eid']] = [k for k in old if new.get(k) != old[k]]
    summary = dict(pairs=len(before), identical=len(before)-len(differences), differences=differences)
    (out/'summary.json').write_text(json.dumps(summary, indent=2), encoding='utf8')
    print(summary['identical'], '/', len(before))
    if differences:
        raise SystemExit('Results changed. See results/work/refactor/summary.json.')


if __name__ == '__main__':
    run()

