import json,unittest
from unittest.mock import patch
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
from astra_eval.m1 import deepseek as ds, verification
from astra_eval.core.scoring import metric, part
from astra_eval.m1.proposals import adjudicate,framed,fixed_bindings

def make_question(a='B'):
    box=dict(box=[10,10,40,30],id='a',page=1)
    return dict(axis=a,src=box,gen=box,key='이름',reason='test')

def sample(ids=(1,),decision='loss'):
    items=[dict(id=i,decision=decision,evidence='고정 입력과 헤더 연결 변경',relation='header',before='신청인 주소',after='대리인 주소') for i in ids]
    return dict(usage=dict(prompt_tokens=127,completion_tokens=28),
                choices=[dict(finish_reason='stop',message=dict(content=json.dumps(dict(items=items))))])

class VerificationTests(unittest.TestCase):
    def setUp(self):
        self.m=metric(part([],[],4),part([],[],2))
        self.config=({'model':'test'},{})

    def test_private(self):
        with TemporaryDirectory() as d:
            p=Path(d)/'cfg.json'
            def load(url):
                p.write_text(json.dumps(dict(openai_compatible=dict(base_url=url,model='test'))))
                return ds.settings(p)
            self.assertEqual(load('http://192.168.3.5:80/v1')['model'],'test')
            for url in ['http://localhost/v1','https://8.8.8.8/v1','http://169.254.169.254/v1',
                        'http://x@10.0.0.1/v1','http://127.0.0.1/path']:
                with self.assertRaises(ValueError):load(url)

    def test_offline(self):
        with patch.object(ds,'post') as post:
            for qs,config in [([],self.config),([make_question()],None)]:
                m,a=verification.verify(self.m,qs,config)
                self.assertIs(m,self.m)
                self.assertEqual(a['attempts'],0)
            post.assert_not_called()

    def test_usage_and_isolation(self):
        data=dict(issues=[],observations=dict(src=[],gen=[]),metrics=dict(M1=self.m,M2={'score':1},M3={'score':.5}))
        with patch.object(verification,'prepare',return_value=(self.m,[make_question()])),patch.object(ds,'make_request'),patch.object(ds,'post',return_value=sample()) as post:
            usage=verification.apply(data,self.config[0])
            post.assert_called_once()
        self.assertEqual(usage['input_tokens'],127)
        self.assertEqual(usage['output_tokens'],28)
        self.assertEqual(data['metrics']['M1']['B']['defects'],1)
        self.assertEqual(self.m['B']['defects'],0)
        self.assertEqual(data['metrics']['M2'],{'score':1})
        self.assertEqual(data['metrics']['M3'],{'score':.5})

    def test_abstain_invalid_and_timeout(self):
        for reply in [sample([1,1]),sample([2]),sample([]),sample(decision='down'),None]:
            with patch.object(ds,'post',return_value=reply,side_effect=None if reply else TimeoutError()):
                qs=[make_question()]*2 if reply and reply==sample([1,1]) else [make_question()]
                m,a=verification.verify(self.m,qs,self.config)
                self.assertIs(m,self.m)
                self.assertEqual(a['status'],'failed')
                self.assertEqual(a['input_tokens'],127 if reply else None)
        with patch.object(ds,'post',return_value=sample(decision='unknown')):
            m,a=verification.verify(self.m,[make_question()],self.config)
            self.assertEqual(m['status'],'review')
            self.assertEqual(m['defects'],0)

    def test_no_double_penalty(self):
        m=adjudicate(self.m,[make_question('A'),make_question('B')])
        self.assertEqual(m['defects'],1)
        self.assertEqual(m['B']['defects'],0)

    def test_request(self):
        page=dict(_gray=np.full((120,200),255,np.uint8),shape=[120,200],words=[])
        for text_only in [True,False]:
            req=ds.make_request([page],[page],[make_question()]*3,'test',text_only)
            self.assertEqual(json.dumps(req).count('data:image/'),0 if text_only else 1)
            self.assertFalse(req['chat_template_kwargs']['enable_thinking'])
        self.assertFalse(framed(page,[10,10,40,30]))

    def test_fixed_edge_requires_stationary_body(self):
        def page():
            im=np.full((100,120),255,np.uint8)
            im[10:70,5:35]=180
            im[15:25,55:65]=0
            return dict(_gray=im,blocks=[dict(cells=[[38,10,110,35],[38,39,110,64]])])
        a,b=page(),page()
        def cell(i,y):
            return dict(kind='cell',page=1,id=i,text=i,box=[5,y,35,y+25])
        x,y='소속','역할'
        m=dict(graph=dict(src=dict(nodes=[cell(x,10),cell(y,39)]),gen=dict(nodes=[cell(y,10),cell(x,39)])),
               transport=dict(pairs=[[x,x,1],[y,y,1]]))
        c=dict(key=x,other=y,swapped=[x,y],src=dict(box=[5,10,35,64]),gen=dict(box=[5,10,35,64]))
        self.assertTrue(fixed_bindings([a],[b],m,c))
        b['_gray'][15:25,55:65]=255
        self.assertFalse(fixed_bindings([a],[b],m,c))


    def test_transport(self):
        # In-memory HTTP adapter to check path, wire JSON and returned usage.
        from urllib.parse import urlsplit
        cfg=dict(url=urlsplit('http://127.0.0.1:8080/v1'),model='test',
                 key_env='ASTRA_TEST_UNUSED',timeout=1)
        with patch.object(ds.http.client,'HTTPConnection') as conn:
            client=conn.return_value
            res=client.getresponse.return_value
            res.status=200
            res.read.return_value=json.dumps(sample()).encode()
            q=make_question()
            p=dict(_gray=np.full((60,60),255,np.uint8),shape=[60,60],words=[])
            payload=ds.make_request([p],[p],[q],'test')
            m,a=verification.verify(self.m,[q],(cfg,payload))
            method,path,body,headers=client.request.call_args.args
            self.assertEqual((method,path),('POST','/v1/chat/completions'))
            self.assertEqual(json.loads(body),payload)
            self.assertEqual((a['accepted'],m['defects']),(1,1))
            res.status=302
            m,a=verification.verify(self.m,[q],(cfg,payload))
            self.assertEqual((a['http'],m['defects']),('HTTP 302',0))
            self.assertEqual(client.request.call_count,2)

    def test_no_score_for_missing_observations(self):
        data=dict(issues=['empty'],observations=dict(src=[],gen=[]),metrics=dict(M1=dict(score=None)))
        with patch.object(ds,'post') as post:
            verification.apply(data,self.config[0])
            self.assertIsNone(data['metrics']['M1']['score'])
            post.assert_not_called()
