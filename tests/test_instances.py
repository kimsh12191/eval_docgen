import unittest
import numpy as np
from astra_eval.m1.instance_evidence import bottom_loss

def example(cut=False,records=3,partial=False):
    a=np.full((900,650),255,np.uint8)
    if cut:a[890:,110:410]=0
    words=[]
    for r in range(records):
        for c,t in enumerate(['성명','직위','주소','전화번호','담당자']):
            if partial and r==records-1 and c>=3:continue
            y=380+160*r+20*c
            words.append(dict(text=t,box=[30,y,90,y+16]))
    return [dict(page=1,shape=list(a.shape),_gray=a,words=words)]

class CensoringTests(unittest.TestCase):
    def test_complete_records_fewer(self):
        self.assertFalse(bottom_loss(example(),example(cut=True,records=2)))
    def test_partial_without_edge(self):
        self.assertFalse(bottom_loss(example(),example(partial=True)))
    def test_edge_without_partial(self):
        self.assertFalse(bottom_loss(example(),example(cut=True)))
    def test_cut(self):
        self.assertEqual(len(bottom_loss(example(),example(cut=True,partial=True))),1)


class SlotTests(unittest.TestCase):
    def test_direction(self):
        from astra_eval.m1.instance_evidence import slot_edits
        # Vertical key exchange, two distinct right-hand payloads.
        src=[dict(_gray=np.zeros((100,240)),shape=(100,240),words=[])]
        boxes=[[0,0,90,40],[94,0,190,40],[0,47,90,87],[94,47,190,87]]
        def nodes(keys):
            return [dict(id=str(i),text=keys[i],page=1,box=b,kind='cell') for i,b in enumerate(boxes)]
        a=nodes(['청구금액','100','납부일','20260101'])
        b=nodes(['납부일','100','청구금액','20260101'])
        edges=[['0','paired_with','1'],['2','paired_with','3']]
        m=dict(graph=dict(src=dict(nodes=a,edges=edges),gen=dict(nodes=b)),
               transport=dict(pairs=[(str(x),str(y),1.) for x,y in enumerate([2,1,0,3])]))
        self.assertEqual(len(slot_edits(src,src,m)[1]),1)
        m['transport']['pairs']=[(str(x),str(y),1.) for x,y in enumerate([2,3,0,1])]
        self.assertFalse(slot_edits(src,src,m)[1])
