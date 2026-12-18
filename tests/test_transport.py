import unittest
from types import SimpleNamespace
import numpy as np
from astra_eval.m1.transport import signature, adjacency, transport


class CorrespondenceTests(unittest.TestCase):
    def test_polarity_and_padding(self):
        patch=np.full((40,90),245,np.uint8)
        patch[6:20,14:23]=23
        patch[8:12,23:37]=23
        other=np.pad(255-patch,8,constant_values=10)
        v,r=signature(patch,[0,0,90,40])
        u,s=signature(other,[0,0,106,56])
        self.assertAlmostEqual(r,s)
        self.assertGreater(float(v@u),.9999)

    def test_no_ink(self):
        self.assertIsNone(signature(np.full((30,50),130,np.uint8),[0,0,50,30]))

    def test_subpixel_boundaries(self):
        neighbors=adjacency([[0,0,50,40],[54,1,120,39],[0,44,120,85]],(300,300))
        self.assertEqual(neighbors[0]['right'],1)
        self.assertEqual(neighbors[1]['below'],2)

    def test_residual_does_not_reuse_duplicate(self):
        def make(n):
            return SimpleNamespace(vector={k:np.array([1.,0.],np.float32) for k in range(n)},
                cells={k:dict(box=[0,20*k,10,20*k+10],page=1) for k in range(n)},
                t=lambda k:'shared',aspect=dict.fromkeys(range(n),1),
                pages=[],links={k:{} for k in range(n)})
        mapping,_,residual=transport(make(2),make(1))
        self.assertEqual(mapping,{0:0})
        self.assertEqual(residual[1],0)
