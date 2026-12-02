import unittest
from m4_effective import effective_score
def scores(**items):
    return {'tables':{k:{'status':s,'score':v} for k,(s,v) in items.items()}}
class EffectiveTests(unittest.TestCase):
    def test_damage_is_zero_even_if_grid_matches(self):
        a=scores(t=('compared',1.),u=('compared',1.));b=scores(t=('compared',1.),u=('compared',.8))
        r=effective_score(a,b,{'t':'clipped boundary'},inventory_complete=True)
        self.assertEqual(r['topology']['score'],.5);self.assertEqual(r['geometry']['score'],.4)
        self.assertEqual(r['tables']['t']['raw_topology'],1);self.assertEqual(r['geometry']['upper'],.4)
    def test_unknown_is_not_confirmed_damage(self):
        a=scores(t=('unknown',None),u=('compared',1.));r=effective_score(a,a,{},inventory_complete=True)
        self.assertEqual(r['geometry']['score'],.5);self.assertEqual(r['geometry']['upper'],1)
        self.assertEqual(r['geometry']['coverage'],.5);self.assertEqual(r['tables']['t']['status'],'reader_unknown')
        self.assertEqual(r['confirmed_damage_count'],0)
    def test_missing_is_zero(self):
        a=scores(t=('missing',0.));r=effective_score(a,a,{},inventory_complete=True)
        self.assertEqual(r['geometry']['score'],0);self.assertEqual(r['geometry']['upper'],0)
    def test_partial_scope(self):
        a=scores(t=('compared',1.));self.assertEqual(effective_score(a,a,{},inventory_complete=False)['scope'],'declared_partial_scope')
    def test_unknown_geometry(self):
        a=scores(t=('compared',1.));b=scores(t=('unknown',None));r=effective_score(a,b,{},inventory_complete=True)
        self.assertEqual(r['topology']['score'],1);self.assertEqual(r['geometry']['score'],0)
        self.assertEqual(r['geometry']['upper'],1);self.assertEqual(r['tables']['t']['status'],'geometry_unknown')
    def test_invalid_evidence(self):
        a=scores(t=('compared',1.))
        for d in ({'x':'clip'},{'t':''}):
            with self.assertRaises(ValueError):effective_score(a,a,d,inventory_complete=True)
    def test_no_tables(self):
        self.assertIsNone(effective_score(scores(),scores(),{},inventory_complete=True)['geometry']['score'])
if __name__=='__main__':unittest.main()
