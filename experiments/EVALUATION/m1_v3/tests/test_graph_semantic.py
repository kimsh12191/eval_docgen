import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from graph_semantic import score_graph

C = {'fields': [{'id': 'name', 'required': True}, {'id': 'rrn', 'required': True},
                {'id': 'rows.*.kind', 'required': True}, {'id': 'rows.*.date', 'required': True}],
     'relations': [{'id': 'name.role', 'field': 'name', 'predicate': 'role_of', 'target': 'debtor'},
                   {'id': 'rows.kind', 'field': 'rows.*.kind', 'predicate': 'belongs_to', 'target': 'rows.*'}]}
LABEL = {'name': '홍길동', 'rrn': '900101-1', 'rows.0.kind': 'A', 'rows.0.date': 'd0', 'rows.1.kind': 'B', 'rows.1.date': 'd1'}


def obs(ids, rel=None, complete=True, rel_complete=True, absent=()):
    rel = rel if rel is not None else {'name': 'debtor', 'rows.0.kind': 'rows.0', 'rows.1.kind': 'rows.1'}
    return {'complete': complete, 'relations_complete': rel_complete, 'absent': [{'id': a} for a in absent],
            'facts': [{'id': i, 'state': 'filled', 'value': 'v'} for i in ids],
            'relations': [{'rule_id': 'name.role' if k == 'name' else 'rows.kind', 'field_id': k, 'state': 'observed', 'target': t}
                          for k, t in rel.items()]}


ALL = list(LABEL)


def test_same_graph_passes():
    r = score_graph(C, obs(ALL), LABEL)
    assert r['consistency'] == 'pass', r


def test_missing_field():
    r = score_graph(C, obs([k for k in ALL if k != 'rrn']), LABEL)
    assert [x['id'] for x in r['missing']] == ['rrn'] and r['consistency'] == 'fail'


def test_missing_on_partial_read_is_unknown():
    r = score_graph(C, obs([k for k in ALL if k != 'rrn'], complete=False), LABEL)
    assert not r['missing'] and r['consistency'] == 'unknown'


def test_wrong_role():
    r = score_graph(C, obs(ALL, rel={'name': 'mortgagor', 'rows.0.kind': 'rows.0', 'rows.1.kind': 'rows.1'}), LABEL)
    assert r['relation'] == [{'id': 'name', 'expected': 'debtor', 'observed': 'mortgagor'}]


def test_record_dropped_in_image_only():
    ids = [k for k in ALL if not k.startswith('rows.1.')]
    r = score_graph(C, obs(ids, rel={'name': 'debtor', 'rows.0.kind': 'rows.0'}), LABEL)
    assert r['records'] == [{'id': 'rows', 'expected': 2, 'observed': 1}]


def test_record_dropped_in_both_passes():
    lab = {k: v for k, v in LABEL.items() if not k.startswith('rows.1.')}
    ids = [k for k in ALL if not k.startswith('rows.1.')]
    r = score_graph(C, obs(ids, rel={'name': 'debtor', 'rows.0.kind': 'rows.0'}), lab)
    assert r['consistency'] == 'pass', r


def test_extra_node_and_new_unbound_label():
    o = obs(ALL); o['facts'].append({'id': 'rows.2.kind', 'state': 'filled', 'value': 'X'})
    o['relations'].append({'rule_id': 'rows.kind', 'field_id': 'rows.2.kind', 'state': 'observed', 'target': 'rows.2'})
    r = score_graph(C, o, LABEL, unbound=[{'label': '직장 전화번호', 'value': '02-1'}, {'label': '번호', 'value': '1'}],
                    baseline_labels={'번호'})
    assert {x['id'] for x in r['extra']} == {'rows.2.kind', '직장 전화번호'}


def test_values_are_ignored():
    o = obs(ALL); o['facts'][0]['value'] = '전혀 다른 값'
    assert score_graph(C, o, LABEL)['consistency'] == 'pass'


def test_blank_rows_are_not_records():
    o = obs(ALL)
    o['facts'] += [{'id': 'rows.2.kind', 'state': 'empty', 'value': ''}, {'id': 'rows.2.date', 'state': 'empty', 'value': ''}]
    assert score_graph(C, o, LABEL)['consistency'] == 'pass'
