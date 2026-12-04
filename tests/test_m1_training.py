"""Behavioral checks for training scope, required structure and genuine labels."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / 'skills/docgen-m1-semantic/scripts'
sys.path.insert(0, str(SCRIPTS))
from training_semantic import score_training, contract_catalog


def fact(k, value='Kim'):
    return {'id': k, 'state': 'filled', 'value': value, 'page': 1,
            'bbox': [.1, .2, .3, .4], 'evidence': 'visible labeled value'}


def binding(rule, field, target):
    return {'rule_id': rule, 'field_id': field, 'target': target, 'state': 'observed',
            'page': 1, 'bbox': [.1, .2, .3, .4], 'evidence': 'visible role and owning group'}


class TrainingM1Tests(unittest.TestCase):
    def setUp(self):
        self.c = {'schema_version': 'docgen-training-contract-v1', 'input_id': 'task',
                  'fields': [{'id': 'name', 'meaning': 'name', 'kind': 'text', 'required': True},
                             {'id': 'items.*.qty', 'meaning': 'quantity of item', 'kind': 'decimal', 'required': True},
                             {'id': 'items.*.code', 'meaning': 'item identity', 'kind': 'identifier'}],
                  'relations': [{'id': 'name.role', 'field': 'name', 'predicate': 'role_of',
                                 'target': 'supplier', 'meaning': 'visible party role of name'},
                                {'id': 'qty.owner', 'field': 'items.*.qty', 'predicate': 'belongs_to',
                                 'target': 'items.*', 'meaning': 'visible item owning quantity'}]}
        self.o = {'schema_version': 'docgen-semantic-v1', 'input_id': 'task', 'document_id': 'doc',
                  'complete': True, 'page_count': 1, 'facts': [fact('name'), fact('items.a.qty', '2')],
                  'relations_complete': True,
                  'relations': [binding('name.role', 'name', 'supplier'),
                                binding('qty.owner', 'items.a.qty', 'items.a')]}
        self.a = copy.deepcopy(self.o)

    def run_score(self):
        return score_training(self.c, self.o, self.a)

    def test_changed_values_and_layout_allowed(self):
        self.o['facts'][0].update(value='New name', bbox=[.5,.5,.8,.8])
        self.a['facts'][0]['value'] = 'New name'
        self.assertEqual(self.run_score()['consistency'], 'pass')

    def test_added_duplicate_record_and_reordering_allowed(self):
        self.o['facts'].append(fact('items.b.qty', '2'))
        self.o['relations'].append(binding('qty.owner', 'items.b.qty', 'items.b'))
        self.a = copy.deepcopy(self.o)
        self.a['facts'].reverse()
        self.assertEqual(self.run_score()['score'], 1)

    def test_required_missing_on_both_sides_does_not_hide(self):
        self.o['facts'].pop(0); self.a['facts'].pop(0)
        r = self.run_score()
        self.assertEqual(r['score'], 1)
        self.assertEqual(r['required_structure']['failed'], {'name': 'missing'})
        self.assertEqual(r['consistency'], 'fail')

    def test_optional_unrelated_text_excluded(self):
        self.o['facts'].append(fact('extra:footnote'))
        r = self.run_score()
        self.assertEqual(r['score'], 1)
        self.assertIn('extra:footnote', r['excluded_ids'])

    def test_wrong_binding(self):
        self.a['facts'][1]['value'] = '20'
        self.assertEqual(self.run_score()['score'], .5)

    def test_missing_and_extra_labels(self):
        self.a['facts'].pop()
        self.a['facts'].append(fact('items.b.qty', '2'))
        r = self.run_score()
        self.assertEqual(r['image_label_agreement']['failed']['items.a.qty'], 'missing_annotation')
        self.assertEqual(r['image_label_agreement']['failed']['items.b.qty'], 'extra_annotation')

    def test_required_field_per_record(self):
        self.o['facts'].append(fact('items.b.code', 'B'))
        self.a = copy.deepcopy(self.o)
        self.assertEqual(self.run_score()['required_structure']['failed'], {'items.b.qty': 'missing'})

    def test_missing_required_group(self):
        self.o['facts'] = self.o['facts'][:1]; self.a = copy.deepcopy(self.o)
        self.assertEqual(self.run_score()['required_structure']['failed'], {'items.*.qty': 'missing'})

    def test_no_labels_only_structure(self):
        r = score_training(self.c, self.o)
        self.assertEqual(r['required_structure']['consistency'], 'pass')
        self.assertEqual(r['image_label_agreement']['status'], 'not_run')
        self.assertIsNone(r['score']); self.assertEqual(r['consistency'], 'unknown')

    def test_unreadable_and_incomplete(self):
        self.o['facts'][0].update(state='unreadable', value=None)
        self.assertIsNone(self.run_score()['score'])
        self.o['complete'] = False
        self.o['facts'].pop(0)
        self.assertEqual(self.run_score()['required_structure']['unknown'], ['name'])

    def test_blanks_opt_in_and_filled_label_not_hidden(self):
        self.c['fields'].append({'id': 'memo', 'meaning': 'memo', 'kind': 'text'})
        self.o['facts'].append(dict(fact('memo'), state='empty', value=''))
        self.a = copy.deepcopy(self.o)
        self.assertIn('memo', self.run_score()['excluded_ids'])
        self.a['facts'][-1].update(state='filled', value='invented')
        self.assertLess(self.run_score()['score'], 1)
        self.a = copy.deepcopy(self.o)
        self.c['fields'][-1]['evaluate_empty'] = True
        self.assertNotIn('memo', self.run_score()['excluded_ids'])

    def test_empty_scope_no_perfect_score(self):
        self.c['fields'] = [{'id': 'optional', 'kind': 'text', 'meaning': 'optional'}]
        self.c['relations'] = []
        self.o['relations'] = []
        self.assertEqual(self.run_score()['image_label_agreement']['status'], 'not_applicable')
        self.assertIsNone(self.run_score()['score'])

    def test_no_image_facts_extra_labels(self):
        self.o['facts'] = []
        self.assertEqual(self.run_score()['score'], 0)
        self.o['complete'] = False
        self.assertIsNone(self.run_score()['score'])

    def test_box_requires_independent_crop(self):
        r = score_training(self.c, self.o, self.a, annotation_mode='box')
        self.assertIsNone(r['score'])
        self.assertEqual(score_training(self.c, self.o, self.a, copy.deepcopy(self.o), 'box')['score'], 1)

    def test_catalog_and_cli(self):
        self.assertEqual(contract_catalog(self.c)['fields'], self.c['fields'])
        self.assertTrue(all('target' not in r for r in contract_catalog(self.c)['relations']))
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            for name, data in [('contract', self.c), ('observed', self.o), ('annotation', self.a)]:
                (p / (name+'.json')).write_text(json.dumps(data), encoding='utf-8')
            args = [sys.executable, str(SCRIPTS/'semantic_calculator.py'), '--contract', str(p/'contract.json'),
                    '--observed', str(p/'observed.json'), '--annotation', str(p/'annotation.json'), '--output', str(p/'out.json')]
            subprocess.run(args, cwd=p, check=True, capture_output=True)
            self.assertEqual(json.loads((p/'out.json').read_text())['consistency'], 'pass')

    def test_matching_labels_cannot_hide_wrong_semantic_role(self):
        self.o['relations'][0]['target'] = 'buyer'
        r = self.run_score()
        self.assertEqual(r['image_label_agreement']['score'], 1)
        self.assertEqual(r['semantic_elements']['consistency'], 'pass')
        self.assertEqual(r['semantic_relations']['consistency'], 'fail')
        self.assertEqual(r['semantic_relations']['failed'][0]['state'], 'wrong_role_or_binding')
        self.assertEqual(r['consistency'], 'fail')

    def test_wrong_item_owner_even_with_same_value(self):
        self.o['relations'][1]['target'] = 'items.b'
        self.assertEqual(self.run_score()['semantic_relations']['score'], .5)

    def test_relations_not_read_is_not_pass(self):
        self.o.pop('relations'); self.o.pop('relations_complete')
        r = self.run_score()
        self.assertEqual(r['semantic_relations']['status'], 'not_run')
        self.assertEqual(r['consistency'], 'unknown')

    def test_missing_relation_in_closed_inventory(self):
        self.o['relations'].pop()
        self.assertEqual(self.run_score()['semantic_relations']['failed'][0]['state'], 'missing_relation')

    def test_relation_inventory_incomplete_and_unreadable(self):
        self.o['relations_complete'] = False
        self.assertIsNone(self.run_score()['score'])
        self.o['relations_complete'] = True
        self.o['relations'][0].update(state='unreadable', target=None)
        self.assertIsNone(self.run_score()['semantic_relations']['score'])

    def test_no_source_relation_scope_is_not_pass(self):
        self.c.pop('relations'); self.o.pop('relations'); self.o.pop('relations_complete')
        self.assertEqual(self.run_score()['consistency'], 'unknown')

    def test_relation_evidence_validation(self):
        for attribute, value in [('evidence', ''), ('bbox', [0,0,0,0]), ('page', 2), ('target', '')]:
            with self.subTest(attribute=attribute):
                o = copy.deepcopy(self.o); o['relations'][0][attribute] = value
                with self.assertRaises(ValueError):
                    score_training(self.c, o, self.a)

    def test_relation_schema_validation(self):
        for attribute, value in [('field', 'outside'), ('predicate', 'anything'), ('target', 'items.*')]:
            with self.subTest(attribute=attribute):
                c = copy.deepcopy(self.c); c['relations'][0][attribute] = value
                with self.assertRaises(ValueError):
                    contract_catalog(c)
        self.o['relations'].append(copy.deepcopy(self.o['relations'][0]))
        with self.assertRaises(ValueError):
            self.run_score()

    def test_confirmed_absent_stays_failure_when_inventory_partial(self):
        # One unrelated ambiguity must not erase a verified missing required field.
        self.o['complete'] = False
        self.o['facts'].pop(0); self.o['relations'].pop(0)
        self.o['absent'] = [{'id': 'name', 'evidence': 'no name caption or value in any block'}]
        r = self.run_score()
        self.assertEqual(r['semantic_elements']['failed'], {'name': 'missing'})
        self.assertEqual(r['semantic_relations']['failed'][0]['state'], 'missing_field')
        self.assertEqual(r['image_label_agreement']['per_fact']['name'], 'extra_annotation')
        self.assertEqual(r['consistency'], 'fail')
        self.assertIsNone(r['score'])

    def test_no_required_fields_is_not_vacuous_pass(self):
        for f in self.c['fields']:
            f.pop('required', None)
        r = self.run_score()
        self.assertEqual(r['semantic_elements']['status'], 'not_run')
        self.assertNotEqual(r['consistency'], 'pass')

    def test_last_segment_wildcard_list_present(self):
        # A list field such as tasks.* must count its observed items, not demand the literal 'tasks.*'.
        self.c['fields'].append({'id': 'tasks.*', 'meaning': 'delegated task', 'kind': 'text', 'required': True})
        self.o['facts'].append(fact('tasks.0', 'task one'))
        self.a = copy.deepcopy(self.o)
        r = self.run_score()
        self.assertEqual(r['semantic_elements']['failed'], {})
        self.assertIn('tasks.0', r['semantic_elements']['per_fact'])

    def test_absent_validation(self):
        for bad in ([{'id': 'name', 'evidence': 'x'}],            # also observed
                    [{'id': 'items.*.qty', 'evidence': 'x'}],     # wildcard
                    [{'id': 'memo'}]):                            # no evidence
            self.o['absent'] = bad
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.run_score()


if __name__ == '__main__':
    unittest.main()
