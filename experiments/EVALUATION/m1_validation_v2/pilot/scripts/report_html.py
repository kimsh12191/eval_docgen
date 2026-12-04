"""파일럿 결과를 사람이 보는 HTML(report.html)로 만든다.
python scripts/report_html.py   (score.py, score_posthoc.py 를 먼저 실행)
이미지는 상대 경로로 링크한다(파일을 pilot/ 밖으로 옮기면 깨짐).
"""
import json, re
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXP = HERE.parent
import sys
sys.path.insert(0, str(HERE))
from spec import DEFECTS

R = lambda p: json.loads((EXP / p).read_text(encoding='utf-8'))
key = R('blind_key.json')
manifest = {(m['form'], m['variant']): m for m in map(json.loads, (EXP / 'manifest.jsonl').read_text(encoding='utf-8').splitlines())}
pre = R('results/rows.json')
post = {(r['bid'], r.get('cond')): r for r in R('results_posthoc/rows.json')}


def title_of(form):
    h = (EXP / 'candidates' / form / 'C0' / 'candidate.html').read_text(encoding='utf-8')
    m = re.search(r'<title>(.*?)</title>', h, re.S)
    return (m.group(1).strip() if m else form)[:40]


FORMS = sorted({m['form'] for m in manifest.values()})
TITLE = {f: title_of(f) for f in FORMS}


def imgs(form, slot):
    d = EXP / 'candidates' / form / slot.replace('+', '_')
    return [str(p.relative_to(EXP)).replace('\\', '/') for p in sorted(d.glob('candidate*.png'))]


def facts(form, bid):
    p = EXP / 'align' / form / f'observed_{bid}.json'
    if not p.exists():
        return {}
    return {f['id']: f.get('value') for f in json.loads(p.read_text(encoding='utf-8'))['facts']}


def m1(form, cond, bid, d='results'):
    p = EXP / d / 'm1' / f'{form}_{cond.replace("+", "_")}_{bid}.json'
    return json.loads(p.read_text(encoding='utf-8')) if p.exists() else None


def issues(form, slot, bid, d):
    r = m1(form, slot, bid, d)
    if not r:
        return []
    lab = json.loads((EXP / 'candidates' / form / slot.replace('+', '_') / 'label.json').read_text(encoding='utf-8'))
    obs = facts(form, bid)
    out = []
    for k, st in r['semantic_elements'].get('failed', {}).items():
        out.append({'check': '요소', 'field': k, 'state': st, 'label': lab.get(k), 'read': obs.get(k)})
    for k in r['semantic_elements'].get('unknown', []):
        out.append({'check': '요소', 'field': k, 'state': 'unknown', 'label': lab.get(k), 'read': obs.get(k)})
    for x in r['semantic_relations'].get('failed', []) + r['semantic_relations'].get('unknown', []):
        out.append({'check': '관계', 'field': x['field_id'], 'state': x.get('state', 'unknown'),
                    'label': f"기대 역할: {x.get('expected_target')}", 'read': f"관측 역할: {x.get('observed_target')}"})
    for k, st in r['image_label_agreement'].get('failed', {}).items():
        out.append({'check': '라벨', 'field': k, 'state': st, 'label': lab.get(k), 'read': obs.get(k)})
    for k in r['image_label_agreement'].get('unknown', []):
        out.append({'check': '라벨', 'field': k, 'state': 'unknown', 'label': lab.get(k), 'read': obs.get(k)})
    return out


def detect_status(row, base):
    if row['consistency'] == 'pass':
        return 'missed'
    if row['affected']:
        if any(row['affected_hit'].values()):
            return 'detected'
        return 'fail_elsewhere' if row['consistency'] == 'fail' else 'null'
    new = {c: set(row['flagged'][c]) - base.get(c, set()) for c in row['flagged']}
    return 'new_failure' if any(new.values()) else 'no_new_failure'


def baselines(rows):
    b = defaultdict(lambda: defaultdict(set))
    for r in rows:
        if 'error' not in r and r['cond'] == 'C0':
            for c, v in r['flagged'].items():
                b[r['form']][c] |= set(v)
    return b


postrows = list(post.values())
B_PRE, B_POST = baselines(pre), baselines(postrows)


def judge(r, base):
    q = r['quadrant']
    if q in ('Q1', 'Q2'):
        return {'pass': 'pass', 'fail': 'false_alarm', 'unknown': 'undecided'}[r['consistency']]
    return detect_status(r, base)


cases, lrows, errors = [], [], []
for r in pre:
    if 'error' in r:
        errors.append({'form': r['form'], 'slot': r['slot'], 'model': r['model'], 'error': r['error']})
        continue
    rp = post.get((r['bid'], r['cond']))
    if r['quadrant'] == 'L':
        lrows.append({'form': r['form'], 'defect': r['defect'], 'model': r['model'],
                      'pre': judge(r, B_PRE[r['form']]), 'f1': r['f1']})
        continue
    m = manifest[(r['form'], r['slot'])]
    cases.append({
        'id': f"{r['form']}-{r['slot']}-{r['model']}", 'form': r['form'], 'title': TITLE[r['form']],
        'slot': r['slot'], 'quad': r['quadrant'], 'defect': r['defect'],
        'defect_name': DEFECTS[r['defect']]['name'] if r['defect'] else None,
        'support': r['support'], 'model': r['model'], 'bid': r['bid'],
        'expected': r['expected'], 'ops': m['ops'], 'affected': r['affected'],
        'pre': {'result': judge(r, B_PRE[r['form']]), 'checks': r['checks'], 'f1': r['f1'], 'rel': r['rel_acc'],
                'reacting': [c for c, v in r['affected_hit'].items() if v], 'issues': issues(r['form'], r['slot'], r['bid'], 'results')},
        'post': {'result': judge(rp, B_POST[r['form']]), 'checks': rp['checks'], 'f1': rp['f1'], 'rel': rp['rel_acc'],
                 'reacting': [c for c, v in rp['affected_hit'].items() if v], 'issues': issues(r['form'], r['slot'], r['bid'], 'results_posthoc')},
        'cand_img': imgs(r['form'], r['slot']), 'ref_img': imgs(r['form'], 'C0'),
        'cand_html': f"candidates/{r['form']}/{r['slot'].replace('+', '_')}/candidate.html",
    })

D = {'forms': [{'id': f, 'title': TITLE[f]} for f in FORMS], 'cases': cases, 'L': lrows, 'errors': errors,
     'defects': {d: {'name': v['name'], 'support': v['support']} for d, v in DEFECTS.items()}}

tpl = (HERE / 'report_template.html').read_text(encoding='utf-8')
html = tpl.replace('/*DATA*/null', json.dumps(D, ensure_ascii=False).replace('</', '<\\/'))
(EXP / 'report.html').write_text(html, encoding='utf-8')
print('report.html', len(cases), 'cases', len(lrows), 'label rows', len(errors), 'errors')
