"""Independent, deterministic checks without OCR or evaluation labels."""
import unittest
import numpy as np
from astra_eval.m1.records.comparison import inspect_group
from astra_eval.m1.records.people import sequence, complete_split
from astra_eval.m1.records.roles import parallel_changes
from astra_eval.m1.records.tables import headless


def token(text,x,y,page=1):
    return dict(page=page,id=f'{page}/{x}/{y}',key=text,text=text,box=[x,y,x+30,y+10])


def rows(values,names='abcd'):
    return [dict(name=token(n,0,i*40),role=token('id',40,i*40),value=token(v,80,i*40),
                 direction='right') for i,(n,v) in enumerate(zip(names,values))]


def table(gap=0,connected=False,repeat=False):
    gray=np.full((240,300),255,np.uint8)
    cells,ws=[],[]
    def row(y,items):
        for i,t in enumerate(items):
            cells.append([100*i,y,100*i+100,y+30])
            ws.append(token(t,100*i+10,y+10))
    row(0,['성명','고객번호','부서'])
    if repeat:row(90,['성명','고객번호','부서'])
    for i in range(4):
        row(30+i*30+(gap if i>=2 else 0),['사람'+str(i),str(1234567+i),'영업'])
    if connected:gray[90:90+gap,100]=0
    return [dict(page=1,words=ws,shape=gray.shape,blocks=[dict(cells=cells)],_gray=gray)]


class TestOwnership(unittest.TestCase):
    def test_two_cycles_or_reordering(self):
        a=rows('1234')
        self.assertEqual(len(inspect_group('id',a,rows('2143'))[0]),2)
        self.assertFalse(inspect_group('id',a,a[::-1])[0])
        events,_=inspect_group('id',a,rows('2314')[::-1])
        self.assertEqual(len(events[0]['owner_edges']),3)

    def test_no_cycle_or_ambiguous(self):
        for a,b in [(rows('1234'),rows('2567')),(rows('1234'),rows('12')),
                    (rows('1234','aacd'),rows('2134','aacd')),(rows('1231'),rows('2131'))]:
            self.assertFalse(inspect_group('id',a,b)[0])

    def test_one_open_slot(self):
        people=[dict(name=token('사람',0,y,p)) for p,y in [(1,0),(1,100),(2,50)]]
        words=[token('id',90,y,p) for p,y in [(1,20),(1,120),(2,70)]]
        words.extend([token('123456',90,40),token('543210',90,90,2),token('789123',90,10,2)])
        self.assertEqual(sequence(words,people,'id')[1]['direction'],'continuation')
        words.append(token('999999',90,25,2))
        self.assertNotIn('value',sequence(words,people,'id')[1])

    def test_fragment_requires_independent_support(self):
        original=[]
        ws=[]
        for y,name,number in zip([100,250,400],['이민호','박민지','최지훈'],['123456','234567','345678']):
            item=dict(name=token(name,60,y,2),role=token('id',60,y+20,2),
                      value=token(number,60,y+40,2),direction='below')
            original.append(item)
            ws.extend([token('성명',10,y,2),item['name'],item['role'],item['value']])
        head=[token(k,100+i*40,100,2) for i,k in enumerate(['구분','유형','지역'])]
        tail=[token(k,100+i*40,150,2) for i,k in enumerate(['연락처','사유','주소'])]
        new=[token(w['key'],w['box'][0],50) for w in ws[:2]+head]+ws[4:]
        orphan=token('234567',60,140,2)
        def check(extra):
            return complete_split(ws+head+tail,new+[orphan]+extra,original,original[1:])
        self.assertEqual(len(check([])),2)
        self.assertEqual(len(check(tail+[token('555555',62,141,2)])),2)
        self.assertEqual(check(tail)[0]['direction'],'split_registration')

    def test_parallel_roles(self):
        def pair(roles,values):
            return [w for i,(r,v) in enumerate(zip(roles,values))
                    for w in [token('변경'+r,i*200,10),token(v,i*200+50,10),token(v,i*200+100,10)]]
        vals=['가나다','라마바']
        old=pair('전후',vals)
        self.assertTrue(parallel_changes(old,pair('전후',vals[::-1]))[0])
        events,trace=parallel_changes(old,pair('후전',vals[::-1]))
        self.assertFalse(events)
        self.assertEqual(trace[0]['decision'],'preserved')

    def test_detachment(self):
        self.assertTrue(headless(table(),table(30))[0])
        for dst in [table(),table(30,connected=True),table(30,repeat=True)]:
            self.assertFalse(headless(table(),dst)[0])
