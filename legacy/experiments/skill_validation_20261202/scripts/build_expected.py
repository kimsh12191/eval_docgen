"""docgen 라벨(신뢰 가능한 생성 입력)을 M1 expected.json으로 변환한다. seal/signature는 글자 칸이 아니므로 범위에서 뺀다."""
import json, glob, os, subprocess, sys
sys.path.insert(0, 'skills/docgen-m1-semantic/scripts')
import semantic_calculator as calc
ROOT = 'datasets/validation_20261202/sources'
KIND = {'amount': 'decimal', 'number': 'decimal', 'date': 'date', 'datetime': 'text', 'account_no': 'identifier',
        'rrn': 'identifier', 'phone': 'identifier', 'biz_no': 'identifier'}
SKIP = {'seal', 'signature'}
for lab in sorted(glob.glob(f'{ROOT}/*/labels.json')):
    d = os.path.dirname(lab); form = os.path.basename(d)
    facts = []; skipped = []; fallback = []
    for x in json.load(open(lab))['fields']:
        if x['type'] in SKIP or x.get('value') in (None,):
            skipped.append(x['key']); continue
        v = str(x['value'])
        kind = KIND.get(x['type'], 'text')
        if v.strip() and kind in ('decimal', 'date'):
            try: calc.canonical(v, kind)
            except Exception:  # 계산기가 표기를 못 받음: 명세가 허용하는 text로 내리고 기록(계산기는 수정하지 않는다)
                fallback.append({'id': x['key'], 'wanted': kind, 'value': v}); kind = 'text'
        facts.append({'id': x['key'], 'meaning': x['label'], 'kind': kind,
                      'state': 'filled' if v.strip() else 'empty', 'value': v if v.strip() else ''})
    json.dump({'schema_version': 'docgen-semantic-v1', 'input_id': form, 'facts': facts, 'skipped_out_of_scope': skipped, 'kind_fallback_to_text': fallback},
              open(f'{d}/expected.json', 'w'), ensure_ascii=False, indent=1)
    r = subprocess.run([sys.executable, 'skills/docgen-m1-semantic/scripts/semantic_calculator.py', '--expected', f'{d}/expected.json',
                        '--catalog-only', '--output', f'{d}/catalog.json'], capture_output=True, text=True)
    print(form, len(facts), 'skipped', len(skipped), 'fallback', len(fallback), r.stderr.strip()[:200] or 'catalog ok')
