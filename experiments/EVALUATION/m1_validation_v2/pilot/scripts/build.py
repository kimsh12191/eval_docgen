"""파일럿 자료 생성: 원천(seed 2개) · 후보(seed 1개 + Q1/Q2/Q3/Q4 변형) · 렌더 · 학습 라벨 · 변형 기록
· 맹검 ID · 판독 작업 배정 · manifest.jsonl(사전 등록 기대 판정).
python scripts/build.py [--dry]   (--dry: 렌더 없이 조작만 검사)
"""
import hashlib, json, random, re, shutil, sys
from pathlib import Path
from bs4 import BeautifulSoup

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import dg, ops
from spec import (FORMS, SEEDS, DEFAULT_SEEDS, SECTIONS, DEFECTS, Q4, Q4_OPS, Q4_EXPECT, READER_MODELS)

EXP = dg.EXP
DRY = '--dry' in sys.argv
TITLES = {}


def label_doc(fields):
    out = {}
    for f in fields:
        v = f.get('value')
        if v is None or (isinstance(v, str) and not v.strip()):
            continue
        out[f['key']] = v if isinstance(v, str) else str(v)
    return out


def strip_corrections(html):
    s = BeautifulSoup(html, 'html.parser')
    for el in s.select('s.corr-old, .corr-seal'):
        el.decompose()
    return str(s)


def dropped_keys(op, label):
    name = op[0]
    if name == 'delete':
        return [op[1]]
    if name == 'delete_record':
        pre = f'{op[1]}.{op[2]}.'
        return [k for k in label if k.startswith(pre)]
    return []


def dom_map(html):
    s = BeautifulSoup(html, 'html.parser')
    return {x['data-field']: ops.text_of(x) for x in s.find_all(attrs={'data-field': True})}


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def plan():
    """후보 목록: (form, variant_id, quadrant, defect, ops, label_mode, relayout_base, expect)."""
    items = []
    for f in FORMS:
        items.append((f, 'C0', 'Q1', None, [], 'same', False, {'check': 'all', 'detect': 'pass'}))
        items.append((f, 'V1', 'Q2', None, [('v1',)], 'same', False, {'check': 'all', 'detect': 'pass'}))
        items.append((f, 'V4', 'Q2', None, [('v4',)], 'same', True, {'check': 'all', 'detect': 'pass'}))
    for d, spec in DEFECTS.items():
        for f, o in spec['cases']:
            items.append((f, d, 'Q3', d, o, spec['label'], False, spec['expect']))
    for f, d in Q4:
        items.append((f, 'V4+' + d, 'Q4', d, Q4_OPS[(f, d)], DEFECTS[d]['label'], True, Q4_EXPECT[d]))
    return items


def main():
    rng = random.Random(20261204)
    items = plan()
    manifest, docs = [], []          # docs: 판독 대상 문서(원천 + 후보)
    sh = None if DRY else dg.Shooter().__enter__()
    try:
        for f in FORMS:
            seeds = SEEDS.get(f, DEFAULT_SEEDS)
            # 원천
            for sd in seeds['sources']:
                html, fields = dg.make_html(f, sd)
                html = strip_corrections(html)
                d = EXP / 'sources' / f / f's{sd}'
                d.mkdir(parents=True, exist_ok=True)
                (d / 'source.html').write_text(html, encoding='utf-8')
                (d / 'label.json').write_text(json.dumps(label_doc(fields), ensure_ascii=False, indent=1), encoding='utf-8')
                imgs = [] if DRY else sh.shot(html, d / 'source.png')['images']
                docs.append({'form': f, 'slot': f'S{sd}', 'kind': 'source', 'images': [str(Path(p).relative_to(EXP)) for p in imgs]})
            # 후보 기준(seed)
            base_html, cfields = dg.make_html(f, seeds['candidate'])
            base_html = strip_corrections(base_html)
            base_label = label_doc(cfields)
            title = ops.text_of(BeautifulSoup(base_html, 'html.parser').title) if BeautifulSoup(base_html, 'html.parser').title else f
            TITLES[f] = title
            v4_html = ops.v4(base_html, title, SECTIONS[f])
            for (form, vid, quad, defect, o, lmode, relayout, expect) in [x for x in items if x[0] == f]:
                label = dict(base_label)
                src_html = v4_html if relayout else base_html
                if o and o[0][0] == 'v1':
                    html = ops.v1(base_html)
                elif o and o[0][0] == 'v4':
                    html = v4_html
                else:
                    html = ops.apply(src_html, o, relayout=relayout) if o else src_html
                if o and o[0][0] not in ('v1', 'v4'):
                    assert html != src_html, f'{f} {vid}: operation changed nothing'
                dropped = [k for op in o for k in dropped_keys(op, label)] if lmode == 'drop' else []
                for k in dropped:
                    label.pop(k, None)
                cd = EXP / 'candidates' / f / vid.replace('+', '_')
                cd.mkdir(parents=True, exist_ok=True)
                (cd / 'candidate.html').write_text(html, encoding='utf-8')
                (cd / 'label.json').write_text(json.dumps(label, ensure_ascii=False, indent=1), encoding='utf-8')
                log = {'form': f, 'variant': vid, 'quadrant': quad, 'defect': defect, 'ops': [list(x) for x in o],
                       'label_mode': lmode, 'label_dropped': dropped, 'relayout': relayout, 'dom': dom_map(html)}
                (cd / 'perturbation.json').write_text(json.dumps(log, ensure_ascii=False, indent=1), encoding='utf-8')
                imgs = [] if DRY else sh.shot(html, cd / 'candidate.png')['images']
                docs.append({'form': f, 'slot': vid, 'kind': 'candidate', 'images': [str(Path(p).relative_to(EXP)) for p in imgs]})
                manifest.append({'item_id': f'm1p-{f}-{vid}', 'form': f, 'variant': vid, 'quadrant': quad, 'defect': defect,
                                 'defect_name': DEFECTS[defect]['name'] if defect else None,
                                 'support': DEFECTS[defect]['support'] if defect else None,
                                 'expected_check': expect['check'], 'expected_detect': expect['detect'],
                                 'expected_failure_type': expect.get('failure'), 'ops': [list(x) for x in o],
                                 'label_mode': lmode, 'label_dropped': dropped, 'truth_kind': 'exact', 'tier': 'T1',
                                 'html_sha256': None if DRY else sha(cd / 'candidate.html'), 'post_hoc': False})
                print(f, vid, quad, 'pages', len(imgs), flush=True)
    finally:
        if sh is not None:
            sh.__exit__(None, None, None)
    if DRY:
        print('dry ok:', len(manifest), 'candidates'); return
    assign(docs, manifest, rng)


def assign(docs, manifest, rng):
    """맹검 ID, 판독 모델 배정, 판독 작업 묶음.
    - 원천: sonnet 이 읽는다(계약 도출 기준을 한 모델로 고정).
    - 후보: 사분면별로 섞어 opus/sonnet/haiku 를 고르게 배정. C0 는 세 모델 모두가 읽는다(판독 잡음).
    - 한 작업(판독자)은 같은 서식을 두 장 이상 보지 않는다."""
    blind = EXP / 'blind'
    shutil.rmtree(blind, ignore_errors=True); blind.mkdir()
    used, key, reads = set(), {}, []

    def bid():
        while True:
            b = 'P' + ''.join(rng.choice('ABCDEFGHJKLMNPQRSTUVWXYZ23456789') for _ in range(5))
            if b not in used:
                used.add(b); return b
    quad = {(m['form'], m['variant']): m['quadrant'] for m in manifest}
    cands = [d for d in docs if d['kind'] == 'candidate' and d['slot'] != 'C0']
    by_q = {}
    for d in cands:
        by_q.setdefault(quad[(d['form'], d['slot'])], []).append(d)
    for q, lst in sorted(by_q.items()):
        rng.shuffle(lst)
        for i, d in enumerate(lst):
            reads.append((d, READER_MODELS[i % 3]))
    for d in docs:
        if d['kind'] == 'source':
            reads.append((d, 'sonnet'))
        elif d['slot'] == 'C0':
            for m in READER_MODELS:
                reads.append((d, m))
    for d, m in reads:
        b = bid()
        pages = []
        for pi, p in enumerate(d['images'], 1):
            dst = blind / f'{b}_p{pi}.png'
            shutil.copy(EXP / p, dst); pages.append(dst.name)
        key[b] = {'form': d['form'], 'slot': d['slot'], 'kind': d['kind'], 'model': m, 'pages': pages}
    # 작업 묶음: 모델별로, 한 작업에 서식이 겹치지 않게 최대 4문서 / 6쪽
    jobs = {}
    for m in READER_MODELS:
        ids = [b for b, v in key.items() if v['model'] == m]
        rng.shuffle(ids)
        buckets = []
        for b in ids:
            v = key[b]
            for bk in buckets:
                if (len(bk) < 4 and all(key[x]['form'] != v['form'] for x in bk)
                        and sum(len(key[x]['pages']) for x in bk) + len(v['pages']) <= 6):
                    bk.append(b); break
            else:
                buckets.append([b])
        for i, bk in enumerate(buckets, 1):
            jobs[f'{m}-{i:02d}'] = [{'blind_id': b, 'pages': key[b]['pages']} for b in bk]
    (EXP / 'blind_key.json').write_text(json.dumps(key, ensure_ascii=False, indent=1), encoding='utf-8')
    (EXP / 'jobs.json').write_text(json.dumps(jobs, ensure_ascii=False, indent=1), encoding='utf-8')
    with open(EXP / 'manifest.jsonl', 'w', encoding='utf-8') as fh:
        for m in manifest:
            fh.write(json.dumps(m, ensure_ascii=False) + '\n')
    print('reads', len(key), 'jobs', len(jobs), {m: sum(1 for v in key.values() if v['model'] == m) for m in READER_MODELS})


if __name__ == '__main__':
    main()
