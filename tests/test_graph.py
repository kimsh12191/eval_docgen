import json
from pathlib import Path
import unittest
import numpy as np
from astra_eval.m1.field_graph import Graph, has_two
from astra_eval.core.matching import annotate
from astra_eval.engine import public,evaluate

class GraphTests(unittest.TestCase):
    def sample(self):
        # Two leaf headers under a common parent, followed by two records.
        boxes=[[5,5,205,35],[5,39,103,75],[107,39,205,75],
               [5,79,103,108],[107,79,205,108],[5,112,103,141],[107,112,205,141],[209,5,288,75],[209,79,288,108],[209,112,288,141]]
        labels=[dict(cell=i,text=t,box=boxes[i]) for i,t in enumerate(
            ['정산','금액','일자','300','20260302','400','20260501'])]
        r=dict(id='1.0',box=[5,5,288,141],labels=labels,cells=boxes,page=1,digest='grid')
        p=dict(page=1,shape=[300,300],blocks=[r],words=labels,error=None,digest='same',
               _gray=np.full((300,300),255,dtype=np.uint8))
        annotate([p])
        return [p]

    def test_parent_and_record(self):
        g=Graph(self.sample())
        self.assertEqual(g.target(g.nodes['1.0/c1'],'qualified_by')['text'],'정산')
        self.assertEqual(g.target(g.nodes['1.0/c3'],'column_key')['text'],'금액')
        self.assertEqual(g.target(g.nodes['1.0/c5'],'column_key')['text'],'금액')
        for x,rel,y in g.edges:
            self.assertIn(x,g.nodes)
            self.assertIn(y,g.nodes)

    def test_weak_evidence(self):
        bits=np.zeros((20,100),dtype=bool)
        bits[2:13,5:27]=True
        self.assertFalse(has_two(bits))
        bits[2:13,56:81]=True
        self.assertTrue(has_two(bits))

    def test_repeat(self):
        a,b=self.sample(),self.sample()
        first=public(evaluate(a,b)['metrics'])
        self.assertEqual(first,public(evaluate(a,b)['metrics']))
        self.assertEqual(first['M1']['defects'],0)

    def test_examples(self):
        root=Path('results/m1_study/examples')
        if not root.exists():self.skipTest('case reports not installed')
        for file in root.glob('*/result.json'):
            data=json.loads(file.read_text(encoding='utf8'))
            html=(file.parent/'report.html').read_text(encoding='utf8')
            self.assertIn('data-link=',html)
            self.assertIn('id="src1"',html)
            self.assertEqual(data['usage']['vlm_calls'],0)
            for side in ('src','gen'):
                graph=data['metrics']['M1']['graph'][side]
                ids={n['id'] for n in graph['nodes']}
                self.assertTrue(all(a in ids and b in ids for a,_,b in graph['edges']))
