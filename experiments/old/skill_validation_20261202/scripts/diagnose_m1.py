"""M1 실패 항목 진단. 점수는 바꾸지 않는다. 기대값이 후보 HTML의 보이는 글자에 있는지로 원인을 가른다(진단용 오라클, 점수 보정 아님):
 reader_error = HTML에는 기대값이 있는데 판독값이 다름 / generation_defect = HTML 자체에 기대값이 없음 / extra_scope = 기대 범위 밖 사실."""
import json, glob, re, collections, html as H
E = 'experiments/skill_validation_20261202'; D = 'datasets/validation_20261202'
key = json.load(open(f'{E}/blind_key.json')); out = []
def vis(path):
    t = open(path, encoding='utf-8').read(); t = re.sub(r'<(script|style)[\s\S]*?</\1>', ' ', t); t = re.sub(r'<[^>]+>', ' ', t)
    return re.sub(r'\s+', ' ', H.unescape(t))
norm = lambda s: re.sub(r'\s+', '', s)
for p in sorted(glob.glob(f'{E}/results/m1/*_r1.json')):
    b = p.split('/')[-1][:-8]; k = key[b]; d = json.load(open(p)); c = d['content_fidelity']
    if not c.get('failed'): continue
    exp = {f['id']: f for f in json.load(open(f"{D}/sources/{k['form']}/expected.json"))['facts']}
    obs = {f['id']: f for f in json.load(open(f'{E}/reads/m1/{b}_r1.json'))['facts']}
    hp = f"{D}/candidates/{k['form']}/{k['scenario']}.html"; text = norm(vis(hp))
    for fid, cat in c['failed'].items():
        if cat == 'extra':
            out.append({'blind': b, 'form': k['form'], 'scenario': k['scenario'], 'fact': fid, 'category': 'extra', 'read': obs.get(fid, {}).get('value'), 'cause': 'extra_scope'}); continue
        e = exp[fid]['value']; r = obs.get(fid, {}).get('value')
        in_html = norm(e) in text
        out.append({'blind': b, 'form': k['form'], 'scenario': k['scenario'], 'fact': fid, 'category': cat, 'expected': e, 'read': r,
                    'expected_in_candidate_html': in_html, 'cause': 'reader_error' if in_html else 'generation_defect_or_changed'})
json.dump(out, open(f'{E}/results/m1_failure_diagnosis.json', 'w'), ensure_ascii=False, indent=1)
cnt = collections.Counter((o['scenario'], o['category'], o['cause']) for o in out)
for k, v in sorted(cnt.items()): print(k, v)
