"""정렬 결과의 형식만 검사한다(점수 계산 없음). python validate_inputs.py contract.json [observed.json ...]"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[5] / 'skills/docgen-m1-semantic/scripts'))
from training_semantic import rules, confirmed_absent
from semantic_calculator import index_facts
from semantic_relations import relation_rules, field_match, validate_location

c = json.load(open(sys.argv[1], encoding='utf-8'))
rs = rules(c); fields = {f['id'] for f, _ in rs}; rel = {r['id']: r for r in relation_rules(c, fields)}
missing_req = [f['id'] for f, _ in rs if 'required' not in f]
assert not missing_req, 'every field needs explicit required true/false: ' + ', '.join(missing_req)
print('contract OK:', len(rs), 'fields,', len(rel), 'relations')
for p in sys.argv[2:]:
    o = json.load(open(p, encoding='utf-8'))
    try:
        assert o['input_id'] == c['input_id'], 'input_id must equal contract input_id'
        facts = index_facts(o, 'observed', location=True)
        confirmed_absent(o, facts)
        assert type(o.get('relations_complete')) is bool, 'relations_complete must be boolean'
        seen = set()
        for r in o.get('relations', []):
            rule = rel[r['rule_id']]
            assert field_match(rule['field'], r['field_id']), 'field_id does not match rule ' + r['rule_id']
            assert (r['rule_id'], r['field_id']) not in seen, 'duplicate relation read'; seen.add((r['rule_id'], r['field_id']))
            if r['state'] == 'observed':
                assert r.get('target') and '*' not in r['target'] and r.get('evidence'), 'observed relation needs target/evidence'
                validate_location(dict(r, id=r['field_id']), o['page_count'])
            else:
                assert r['state'] == 'unreadable' and r.get('target') is None, 'unreadable relation needs target null'
        print(p, 'OK:', len(facts), 'facts,', len(o.get('relations', [])), 'relation reads')
    except Exception as e:
        print(p, 'INVALID:', repr(e))
