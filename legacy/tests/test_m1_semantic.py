import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[2] / 'legacy/code/docgen_eval_scripts'
sys.path.insert(0, str(SCRIPTS))
from m1_semantic import VERSION, score, catalog, canonical


def reference():
    rows = [('party.name', 'text', 'Kim'), ('item.a.qty', 'decimal', '1.25'),
            ('item.b.qty', 'decimal', '-2'), ('party.code', 'identifier', '0012'),
            ('date', 'date', '2026-12-02'), ('memo', 'text', '')]
    return {'schema_version': VERSION, 'input_id': 'frozen-1', 'facts': [
        {'id': k, 'kind': t, 'meaning': k, 'state': 'filled' if v else 'empty', 'value': v}
        for k,t,v in rows]}


def read(e):
    return {'schema_version': VERSION, 'input_id': e['input_id'], 'document_id': 'candidate-1',
            'complete': True, 'page_count': 1, 'facts': [
        {'id': f['id'], 'state': f['state'], 'value': f['value'], 'page': 1,
         'bbox': [.1, .1+i*.1, .3, .15+i*.1], 'evidence': 'fixture read'}
        for i,f in enumerate(e['facts'])]}


class M1Tests(unittest.TestCase):
    def setUp(self):
        self.e = reference(); self.o = read(self.e); self.a = copy.deepcopy(self.o); self.b = copy.deepcopy(self.o)

    def test_identity_and_no_annotation(self):
        r = score(self.e,self.o); self.assertEqual(r['score'],1); self.assertEqual(r['training_integrity']['status'],'not_run'); self.assertFalse(r['automatic_approval'])

    def test_catalog_no_values(self):
        self.assertTrue(all(set(x)=={'id','meaning','kind'} for x in catalog(self.e)['facts']))

    def test_reorder_move_and_format(self):
        self.o['facts'][1]['value']='1.250'; self.o['facts'][4]['value']='2026년 12월 2일'
        self.o['facts'].reverse(); self.o['facts'][0]['bbox']=[.7,.8,.9,.95]
        self.assertEqual(score(self.e,self.o)['score'],1)

    def test_sign_decimal_identifier(self):
        for i,v in [(1,'125'),(2,'2'),(3,'12')]:
            o=copy.deepcopy(self.o);o['facts'][i]['value']=v
            self.assertEqual(score(self.e,o)['content_fidelity']['correct'],5)

    def test_near_not_correct(self):
        self.o['facts'][0]['value']='Kimm'; self.assertEqual(score(self.e,self.o)['score'],5/6)

    def test_decimal_grouping(self):
        self.assertEqual(canonical('1,234.50','decimal'),canonical('1234.5','decimal'))
        with self.assertRaises(ValueError):canonical('12,34','decimal')

    def test_missing(self):
        self.o['facts'].pop();r=score(self.e,self.o)['content_fidelity'];self.assertEqual((r['correct'],r['expected'],r['produced']),(5,6,5));self.assertEqual(r['score'],10/11);self.assertEqual(r['consistency'],'fail')

    def test_empty_vs_missing_vs_hallucination(self):
        self.o['facts'][-1].update(state='filled',value='invented');r=score(self.e,self.o)['content_fidelity'];self.assertEqual(r['failed']['memo'],'unexpected_value')

    def test_filled_to_empty(self):
        self.o['facts'][0].update(state='empty',value='');self.assertEqual(score(self.e,self.o)['content_fidelity']['failed']['party.name'],'value_missing')

    def test_extra(self):
        self.o['facts'].append({**self.o['facts'][0],'id':'extra:1'});r=score(self.e,self.o)['content_fidelity'];self.assertEqual(r['score'],12/13);self.assertEqual(r['consistency'],'fail')

    def test_swap(self):
        a,b=self.o['facts'][1:3];a['value'],b['value']=b['value'],a['value'];r=score(self.e,self.o)['content_fidelity'];self.assertEqual(r['correct'],4)

    def test_unreadable(self):
        self.o['facts'][0].update(state='unreadable',value=None);r=score(self.e,self.o)['content_fidelity'];self.assertIsNone(r['score']);self.assertEqual(r['confirmed_recall'],5/6);self.assertEqual(r['consistency'],'unknown')

    def test_incomplete_missing(self):
        self.o['complete']=False;self.o['facts'].pop();r=score(self.e,self.o)['content_fidelity'];self.assertEqual(r['unknown'],['memo']);self.assertIsNone(r['score'])

    def test_incomplete_all_present(self):
        self.o['complete']=False;self.assertIsNone(score(self.e,self.o)['score'])

    def test_all_absent(self):
        self.o['facts']=[];r=score(self.e,self.o)['content_fidelity'];self.assertEqual(r['score'],0);self.assertIsNone(r['precision'])

    def test_annotation_exact(self):
        self.assertEqual(score(self.e,self.o,self.a)['score'],1)

    def test_annotation_missing_and_extra(self):
        self.a['facts'].pop();self.a['facts'].append({**self.a['facts'][0],'id':'extra:label'});r=score(self.e,self.o,self.a)['training_integrity'];self.assertEqual(r['score'],10/13);self.assertEqual(r['failed']['memo'],'annotation_missing')

    def test_wrong_but_consistent_annotation(self):
        self.o['facts'][1]['value']=self.a['facts'][1]['value']='125';self.assertEqual(score(self.e,self.o,self.a)['score'],5/6)

    def test_box_correct(self):
        self.assertEqual(score(self.e,self.o,self.a,self.b,'box')['score'],1)

    def test_box_wrong_place_even_same_value(self):
        self.a['facts'][0]['bbox']=[.6,.6,.8,.8];self.b['facts'][0]['bbox']=[.6,.6,.8,.8];r=score(self.e,self.o,self.a,self.b,'box')['training_integrity'];self.assertEqual(r['failed']['party.name'],'annotation_location_mismatch')

    def test_box_correct_place_wrong_text(self):
        self.b['facts'][0]['value']='different';r=score(self.e,self.o,self.a,self.b,'box')['training_integrity'];self.assertEqual(r['failed']['party.name'],'annotation_crop_mismatch')

    def test_missing_box_is_unknown(self):
        self.b['facts'].pop();r=score(self.e,self.o,self.a,self.b,'box')['training_integrity'];self.assertIsNone(r['score']);self.assertEqual(r['unknown'],['memo'])

    def test_no_box_reads_is_unknown(self):
        self.assertIsNone(score(self.e,self.o,self.a,annotation_mode='box')['score'])

    def test_malformed_crop(self):
        self.b['facts'][0]['bbox']=[.2,.2,.3,.3]
        with self.assertRaises(ValueError):score(self.e,self.o,self.a,self.b,'box')

    def test_wrong_document(self):
        self.a['document_id']='other'
        with self.assertRaises(ValueError):score(self.e,self.o,self.a)

    def test_duplicate_identity_rejected(self):
        self.o['facts'].append(self.o['facts'][0])
        with self.assertRaises(ValueError):score(self.e,self.o)

    def test_new_record_counts_extra(self):
        self.o['facts'].append({**self.o['facts'][1],'id':'extra:item.c.qty'});self.assertEqual(score(self.e,self.o)['content_fidelity']['failed']['extra:item.c.qty'],'extra')

    def test_relation_fact(self):
        self.e['facts'].append({'id':'item.a.currency','meaning':'currency reference','kind':'relation','state':'filled','value':'currency.usd'})
        self.o=read(self.e);self.o['facts'][-1]['value']='currency.krw';self.assertEqual(score(self.e,self.o)['content_fidelity']['correct'],6)

    def test_cli(self):
        with tempfile.TemporaryDirectory() as d:
            d=Path(d)
            for name,obj in [('e',self.e),('o',self.o)]: (d/f'{name}.json').write_text(json.dumps(obj),encoding='utf8')
            subprocess.run([sys.executable,str(SCRIPTS/'m1_semantic.py'),'--expected',str(d/'e.json'),'--observed',str(d/'o.json'),'--output',str(d/'r.json')],check=True)
            self.assertEqual(json.loads((d/'r.json').read_text())['score'],1)

if __name__ == '__main__':unittest.main()
