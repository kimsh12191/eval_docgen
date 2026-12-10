import unittest
from m6_layout import compare_documents

def r(k='table',b=None):return {'type':k,'bbox':b or [10,10,90,50]}
def d(*regions,complete=True):return {'complete':complete,'pages':[{'regions':list(regions)}]}
def s(a,b):return compare_documents(a,b)['score']
class LayoutTests(unittest.TestCase):
 def test_identity(self):self.assertEqual(s(d(r()),d(r())),1)
 def test_split(self):self.assertEqual(s(d(r()),d(r(b=[10,10,90,30]),r(b=[10,30,90,50]))),1)
 def test_overlap_union(self):self.assertEqual(s(d(r()),d(r(),r(b=[20,20,40,40]))),1)
 def test_translation(self):self.assertAlmostEqual(s(d(r()),d(r(b=[10,20,90,60]))),.6)
 def test_resize(self):self.assertEqual(s(d(r()),d(r(b=[10,10,50,50]))),.5)
 def test_deleted(self):self.assertEqual(s(d(r()),d()),0)
 def test_type(self):self.assertEqual(s(d(r()),d(r('text'))),0)
 def test_symmetry(self):self.assertEqual(s(d(r(),r('heading')),d(r(b=[20,20,90,50]))),s(d(r(b=[20,20,90,50])),d(r(),r('heading'))))
 def test_missing_page(self):
  a=d(r());b=d(r());b['pages'].append({'regions':[]});self.assertEqual(s(a,b),.5)
 def test_partial(self):self.assertIsNone(s(d(r()),d(r(),complete=False)))
 def test_blank(self):self.assertIsNone(s(d(),d()))
 def test_invalid(self):
  for b in ([0,0,101,20],[0,0,0,20],[0,0,float('nan'),20]):
   with self.assertRaises(ValueError):s(d(r()),d(r(b=b)))
 def test_internal_metadata_ignored(self):
  a=r();b={**a,'grid':[['x','y']]};self.assertEqual(s(d(a),d(b)),1)
if __name__=='__main__':unittest.main()
