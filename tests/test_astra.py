import unittest,json
from pathlib import Path
from astra_eval.m3 import cover, relation
from astra_eval.core.regions import overlap
from astra_eval.m2 import lattice
from astra_eval.core.matching import assign
from astra_eval.core.scoring import part, metric
from astra_eval.engine import public
from html.parser import HTMLParser

class Checks(unittest.TestCase):
    def test_thresholds(self):
        self.assertFalse(overlap([0,0,1,1],[1,0,2,1]))
        self.assertTrue(overlap([0,0,1,1],[.999,0,2,1]))
        self.assertEqual(relation((0,0,10,5),(6,0,16,5))[0],{'before'})
        self.assertEqual(relation((0,0,10,5),(5,0,15,5))[0],{'before','overlap'})
        self.assertEqual(relation((0,0,10,5),(4,0,14,5))[0],{'overlap'})
    def test_minimum_cover(self):
        self.assertEqual(cover([(1,2),(2,3),(2,4)]),[2])
        self.assertEqual(len(cover([(0,1),(1,2),(0,2)])),2)
    def test_grid(self):
        def grid(x):return lattice(dict(shape=(900,600),cells=[[2,5,x,45],[x+4,5,500,45],[2,49,500,89]]))
        self.assertEqual(grid(50),grid(200))
    def test_assignment(self):
        pairs,lost,extra=assign(['a','b'],['c','a'],lambda a,b:float(a==b),.5)
        self.assertEqual((pairs,lost,extra),([('a','a',1.)],['b'],['c']))
    def test_review(self):
        a=part([],['uncertain'],0)
        self.assertIsNone(metric(a,a)['score'])
        self.assertEqual(metric(a,part([{}],[],1))['score'],.7)
        self.assertNotIn('_gray',public(dict(_gray=1)))
    def test_report(self):
        class Check(HTMLParser):
            def __init__(self):
                super().__init__()
                self.images=self.buttons=self.rects=0
            def handle_starttag(self,tag,attrs):
                if tag=='image':
                    self.images+=1
                    assert dict(attrs)['href'].startswith('data:image/png;base64,')
                if tag=='button':self.buttons+=1
                if tag=='rect':self.rects+=1
        p=Path('results/example/report.html')
        if not p.is_file():self.skipTest('no sample')
        h=Check()
        h.feed(p.read_text(encoding='utf8'))
        self.assertEqual((h.images,h.buttons),(2,3))
        self.assertGreater(h.rects,2)
    def test_interventions(self):
        root=Path('results/controlled')
        if not (root/'results.csv').exists():self.skipTest('run controls first')
        def read(case):return json.loads((root/(case+'.json')).read_text(encoding='utf8'))
        for dim,name in enumerate(['semantic','local','move']):
            for n in [1,2,3]:
                m=read(name+str(n))
                self.assertEqual([m[k]['defects'] for k in ['M1','M2','M3']],[n if i==dim else 0 for i in range(3)])
        self.assertEqual(read('combined'),read('repeat'))
        self.assertTrue(all(v['score'] is None for v in read('blank').values()))
