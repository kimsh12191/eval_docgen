import unittest
from unittest.mock import patch
import json,numpy as np
from astra_eval.m1.binding_roles import role_evidence,payload
from astra_eval.core.scoring import metric, part
from astra_eval.m1.verification import verify

def example(mode):
    headers=[[10,10,110,44],[114,10,214,44]]
    children=[[10,48,110,84],[114,48,214,84]]
    def make(hs,contents):
        im=np.full((120,240),255,np.uint8)
        words=[]
        for (l,y,r,v),text in zip(headers+children,hs+contents):
            if y==10:im[y:v,l:r]=205
            if text:
                words.append(dict(box=[l+13,y+5,r-13,v-5],text=text))
                rng=np.random.default_rng(sum(map(ord,text)))
                im[y+7:v-7,l+10:r-10]=np.where(rng.random((v-y-14,r-l-20))>.8,20,im[y,l])
        return dict(shape=im.shape,_gray=im,words=words,blocks=[dict(cells=headers+children)])
    roles=['발행일자','납부금액']
    body=['2025.07.05','64000']
    if mode=='empty':body=['','']
    if mode=='same':body=['65000','65000']
    p=make(roles,body)
    g=make(roles[::-1],body[::-1] if mode=='column' else body)
    nodes=[dict(id=i,box=b) for i,b in enumerate(headers)]
    ref=dict(box=[10,10,214,44],page=1)
    c=dict(src=ref,gen=ref,reason='slot exchange',key=roles[0],other=roles[1],swapped=[0,1],axis='B')
    return c,[p],[g],dict(graph=dict(src=dict(nodes=nodes)))

class BindingTests(unittest.TestCase):
    def test_counterpart_transport(self):
        for mode,want in [('key','loss'),('column','preserved'),('empty','review'),('same','review')]:
            with self.subTest(mode=mode):
                self.assertEqual(role_evidence(*example(mode))['decision'],want)

    def test_payload(self):
        for value in ('180,000','2026.03.05','123-45-6789','서울시종로구청운동'):
            self.assertTrue(payload(value))
        self.assertFalse(payload('청구금액'))
        c,p,g,m=example('key')
        c.update(key='23000',other='59000')
        self.assertEqual(role_evidence(c,p,g,m)['decision'],'review')

    def test_model_needs_two_different_structural_roles(self):
        m=metric(part([],[],4),part([],[],2))
        c=example('key')[0]
        for proof in [{},dict(relation='owner',before='신청인',after='신청인'),
                      dict(relation='header',before='7000',after='6000')]:
            answer=dict(id=1,decision='loss',evidence='판단 근거',**proof)
            reply=dict(choices=[dict(finish_reason='stop',message=dict(content=json.dumps(dict(items=[answer]))))])
            with patch('astra_eval.m1.deepseek.post',return_value=reply):
                result,audit=verify(m,[c],({'model':'private'},{}))
            self.assertEqual(result['B']['defects'],0)
            self.assertEqual(audit['answers'][0]['decision'],'unknown')
            self.assertEqual(result['B']['status'],'review')
