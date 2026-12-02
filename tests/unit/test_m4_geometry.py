import unittest
from m4_geometry import compare_geometry, normalize_edges, score_geometry
from m4_grid import compare_grids

def t(grid,x,y):return {'id':'t','grid':grid,'x_edges':x,'y_edges':y}
def d(*tables,complete=True):return {'complete':complete,'unknown_ids':[],'tables':list(tables)}
class GeometryTests(unittest.TestCase):
    def test_identity(self):
        a=t([['a','b']],[0,1,2],[0,1]);self.assertEqual(compare_geometry(a,a)['score'],1)
    def test_translation_scale(self):
        a=t([['a','b']],[0,1,2],[0,1]);b=t([['x','y']],[20,40,60],[30,50]);self.assertEqual(compare_geometry(a,b)['score'],1)
    def test_width(self):
        a=t([['a','b']],[0,1,2],[0,1]);b=t([['a','b']],[0,1,4],[0,1]);self.assertAlmostEqual(compare_geometry(a,b)['score'],(0.5+2/3)/2);self.assertEqual(compare_grids(a['grid'],b['grid'])['score'],1)
    def test_height(self):
        a=t([['a'],['b']],[0,1],[0,1,2]);b=t([['a'],['b']],[0,1],[0,1,4]);self.assertAlmostEqual(compare_geometry(a,b)['score'],(0.5+2/3)/2)
    def test_severity(self):
        a=t([['a','b']],[0,50,100],[0,100]);scores=[compare_geometry(a,t([['x','y']],[0,k,100],[0,100]))['score'] for k in (50,45,35,20)];self.assertTrue(all(x>y for x,y in zip(scores,scores[1:])))
    def test_merge(self):
        a=t([['a','a']],[0,1,2],[0,1]);b=t([['b','c']],[0,1,2],[0,1]);self.assertAlmostEqual(compare_geometry(a,b)['score'],.5)
    def test_invalid(self):
        for e in ([0,0,1],[0,2,1],[0,1],[0,float('nan'),1]):
            with self.subTest(e=e),self.assertRaises(ValueError):normalize_edges(e,2)
    def test_unknown(self):
        a=t([['a']],[0,1],[0,1]);b={'id':'t','grid':[['b']]};r=score_geometry(d(a),d(b));self.assertIsNone(r['score']);self.assertEqual((r['lower'],r['upper']),(0,1))
    def test_missing(self):
        a=t([['a']],[0,1],[0,1]);self.assertEqual(score_geometry(d(a),d())['score'],0)
    def test_incomplete(self):
        a=t([['a']],[0,1],[0,1]);self.assertIsNone(score_geometry(d(a),d(a,complete=False))['score'])
    def test_single_cell_aspect_ignored(self):
        a=t([['a']],[0,1],[0,10]);b=t([['a']],[0,10],[0,1]);self.assertEqual(compare_geometry(a,b)['score'],1)
if __name__=='__main__':unittest.main()
