"""맹검 사본(무작위 ID)과 판독 작업 목록을 만든다. 시나리오 이름(F/R/Q/P_*)은 판독자에게 보이지 않는다."""
import json, os, random, shutil, glob
random.seed(20261202)
D = 'datasets/validation_20261202'; E = 'experiments/skill_validation_20261202'
items = []  # (form, scenario, role, png)
for form in sorted(os.listdir(f'{D}/sources')):
    items.append((form, 'SRC', 'reference', f'{D}/sources/{form}/source.png'))
    for p in sorted(glob.glob(f'{D}/candidates/{form}/*.png')):
        s = os.path.basename(p)[:-4]
        items.append((form, s, 'probe' if s.startswith('P_') else 'candidate', p))
ids = random.sample(range(100000, 999999), len(items)); key = {}
for (form, s, role, p), n in zip(items, ids):
    bid = f'b{n}'; shutil.copy(p, f'{E}/blind/{bid}.png'); key[bid] = {'form': form, 'scenario': s, 'role': role, 'src': p}
json.dump(key, open(f'{E}/blind_key.json', 'w'), ensure_ascii=False, indent=1)
by = {(v['form'], v['scenario']): k for k, v in key.items()}
m1, st = [], []
REP_M1 = [('employment_certificate', 'F'), ('pay_stub', 'F'), ('bank_statement', 'F')]
REP_ST = [('employment_certificate', 'F'), ('pay_stub', 'F'), ('bank_statement', 'F'), ('pay_stub', 'SRC'), ('bank_statement', 'SRC')]
for bid, v in key.items():
    if v['role'] != 'reference':
        m1.append({'job': f'm1_{bid}_r1', 'blind': bid, 'form': v['form'], 'rep': 1})
    if v['role'] != 'probe':
        st.append({'job': f'st_{bid}_r1', 'blind': bid, 'form': v['form'], 'rep': 1})
for f, s in REP_M1: m1.append({'job': f'm1_{by[(f, s)]}_r2', 'blind': by[(f, s)], 'form': f, 'rep': 2})
for f, s in REP_ST: st.append({'job': f'st_{by[(f, s)]}_r2', 'blind': by[(f, s)], 'form': f, 'rep': 2})
json.dump({'m1': m1, 'struct': st}, open(f'{E}/jobs.json', 'w'), indent=1)
print(len(key), 'images; m1 jobs', len(m1), 'struct jobs', len(st))
