"""설계 프로브: 자연 생성이 아니라 F.html을 직접 고친 결함. 타당성 주장의 근거가 아니라 계산기 반응 확인용."""
import json, re, os
D = 'datasets/validation_20261202'
meta = {}

def load(form):
    return (open(f'{D}/candidates/{form}/F.html', encoding='utf-8').read(),
            json.load(open(f'{D}/sources/{form}/expected.json'))['facts'])

def uniq(html, v):
    return len(v) >= 3 and html.count(v) == 1

def save(form, name, html, info):
    os.makedirs(f'{D}/candidates/{form}', exist_ok=True)
    open(f'{D}/candidates/{form}/{name}.html', 'w', encoding='utf-8').write(html)
    meta[f'{form}/{name}'] = info

# swap: 두 값을 맞바꿈(연결 오류)
for form, a, b in [('employment_certificate', 'employee.name', 'company.ceo'),
                   ('commercial_invoice', 'items.0.amount', 'items.1.amount')]:
    html, facts = load(form); fv = {f['id']: f['value'] for f in facts}
    va, vb = fv[a], fv[b]; assert uniq(html, va) and uniq(html, vb), (form, va, vb)
    h = html.replace(va, '\0A').replace(vb, va).replace('\0A', vb)
    save(form, 'P_swap', h, {'kind': 'swap', 'base': f'{form}/F', 'affected_ids': [a, b], 'injected_count': 2})

# drop: 단일 출현 값 3개를 빈 문자열로
for form in ['pay_stub', 'loan_application']:
    html, facts = load(form)
    cand = [f for f in facts if f['state'] == 'filled' and uniq(html, f['value'])]
    pick = [cand[int(len(cand) * q)] for q in (0.2, 0.5, 0.8)]
    h = html
    for f in pick: h = h.replace(f['value'], '')
    save(form, 'P_drop', h, {'kind': 'drop', 'base': f'{form}/F', 'affected_ids': [f['id'] for f in pick], 'injected_count': 3})

# row: 반복 행 1개 삭제
for form, prefix, k, anchor in [('bank_statement', 'rows', 9, 'datetime'), ('resident_registration_copy', 'members', 1, 'rrn')]:
    html, facts = load(form); fv = {f['id']: f['value'] for f in facts}
    key = fv[f'{prefix}.{k}.{anchor}']; i = html.find(key); assert i >= 0 and html.count(key) == 1, (form, key)
    s = html.rfind('<tr', 0, i); e = html.find('</tr>', i) + 5
    save(form, 'P_row', html[:s] + html[e:], {'kind': 'row', 'base': f'{form}/F', 'row_prefix': f'{prefix}.{k}.',
         'affected_ids': [x for x in fv if x.startswith(f'{prefix}.{k}.')], 'removed_html_chars': e - s})
json.dump(meta, open(f'{D}/probes.json', 'w'), ensure_ascii=False, indent=1)
for k, v in meta.items(): print(k, v['kind'], len(v['affected_ids']), v['affected_ids'][:4])
