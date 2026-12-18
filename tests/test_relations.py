from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import json,unittest
import numpy as np
from astra_eval.m1.relation_graph import residuals,pairs,loss,stitched
from pipelines.combined import select
from pipelines.dashboard import truth_of

def page(image,words):
    return dict(shape=image.shape,page=1,_gray=image,
                words=[dict(text=t,box=b) for t,b in words])

class Relations(unittest.TestCase):
    def test_swap_inside_one_cell(self):
        im=np.full((200,400),255,np.uint8)
        im[80:99,40:99:5]=0
        im[80:99:4,160:219]=0
        gen=im.copy()
        gen[80:99,40:99],gen[80:99,160:219]=im[80:99,160:219],im[80:99,40:99]
        def words(a,b):return [(a,[40,80,99,99]),(b,[160,80,219,99])]
        p=page(im,words('국내','국외'))
        q=page(gen,words('국외','국내'))
        runs=list(stitched(residuals(p,q,0,0),p,q,0,0))
        self.assertEqual(len(list(pairs(runs,p,q))),1)
        self.assertEqual(list(residuals(p,p,0,0)),[])

    def test_question_needs_stable_control(self):
        a=np.full((160,480),255,np.uint8)
        a[52:68,300:324:3]=0
        r=dict(src=dict(box=[60,50,210,70]),gen=dict(box=[60,50,210,70]),
               key='출력하시겠습니까',ink=[120,0])
        p=page(a,[('출력하시겠습니까?',r['src']['box']),('아니오',[300,52,325,68])])
        self.assertTrue(loss(p,p,r,0,0)[2])
        self.assertIsNone(loss(p,page(a*0,[]),r,0,0))

    def test_combined_select_and_truth(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/'A.png').touch()
            (root/'B').mkdir()
            (root/'B/p01.png').touch()
            (root/'B.html').write_text('untrusted')
            args=SimpleNamespace(src_dir=root,gen_dir=root,ids='B,A',ids_file=None)
            self.assertEqual([r['pair_id'] for r in select(args)],['B','A'])
            extra=root/'comparison.html'
            extra.write_text('<script id="data" type="application/json">{"cases":[{"id":"B"}]}</script>')
            self.assertEqual(truth_of(extra),{'B':{'id':'B'}})
            args.ids='MISSING'
            with self.assertRaises(ValueError):select(args)
