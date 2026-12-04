import sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'skills/docgen-m2-local/scripts'),str(ROOT/'skills/docgen-m3-global/scripts')]
from m2_physical import compare_table,score_bundle
from m3_identity import compare_documents

def table(grid,x=None,y=None):
    return {'id':'t','grid':grid,'x_edges':x if x is not None else list(range(len(grid[0])+1)),
            'y_edges':y if y is not None else list(range(len(grid)+1))}
def doc(regions,complete=True):return {'complete':complete,'pages':[{'regions':regions}]}
def block(identity,bbox,kind='table'):return {'identity':identity,'bbox':bbox,'type':kind}
class PhysicalCellTests(unittest.TestCase):
    def test_rename_and_uniform_scale(self):
        a=table([['a','b'],['c','d']]);b=table([['x','y'],['z','w']],[10,20,30],[40,60,80])
        r=compare_table(a,b);self.assertEqual(r['structure_score'],1);self.assertEqual(r['geometry']['score'],1)
    def test_geometry_separate_from_topology(self):
        a=table([['a','b']],[0,1,2]);b=table([['u','v']],[0,1.5,2]);r=compare_table(a,b)
        self.assertEqual(r['structure_score'],1);self.assertAlmostEqual(r['geometry']['mean_edge_displacement'],.0625)
    def test_merge_split_symmetry_counts(self):
        a=table([['a','b'],['c','d']]);b=table([['u','u'],['v','w']])
        r=compare_table(a,b);s=compare_table(b,a)
        self.assertAlmostEqual(r['structure_score'],4/7);self.assertEqual(r['structure_score'],s['structure_score'])
        self.assertEqual(r['event_counts']['merge_units'],1);self.assertEqual(s['event_counts']['split_units'],1)
        self.assertEqual(r['affected_reference_cells'],2);self.assertEqual(r['affected_candidate_cells'],1)
        self.assertEqual(r['geometry']['score'],1);self.assertEqual(r['geometry']['matched_cells'],2)
    def test_refining_atomic_lattice_does_not_multiply_unedited_cells(self):
        a=table([['a','b'],['c','d']],[0,1,2]);b=table([['u','v','w'],['x','x','y']],[0,.5,1,2])
        r=compare_table(a,b);self.assertEqual(r['reference_cells'],4);self.assertEqual(r['candidate_cells'],5)
        self.assertEqual(r['event_counts']['split_units'],1);self.assertEqual(r['preserved_1to1_cells'],3)
        self.assertAlmostEqual(r['structure_score'],6/9);self.assertEqual(r['geometry']['score'],1)
    def test_all_changed_no_fake_geometry(self):
        r=compare_table(table([['a','b']]),table([['x','x']]))
        self.assertEqual(r['structure_score'],0);self.assertIsNone(r['geometry']['score'])
    def test_no_axes_or_incomplete_is_partial(self):
        a={'complete':True,'unknown_ids':[],'tables':[table([['a']])]};b={'complete':False,'unknown_ids':[],'tables':[table([['b']])]}
        self.assertIsNone(score_bundle(a,b)['structure_score']);del b['tables'][0]['x_edges'];b['complete']=True
        self.assertEqual(score_bundle(a,b)['status'],'partial')
    def test_invalid_grid(self):
        with self.assertRaises(ValueError):compare_table(table([['a','b'],['b','a']]),table([['c']]))
    def test_pair_reversal(self):
        a=table([['a','b'],['c','d']]);b=table([['u','v','w'],['x','x','y']],[0,.5,1,2])
        self.assertEqual(compare_table(a,b)['structure_score'],compare_table(b,a)['structure_score'])
    def test_threshold_tie_withholds_correspondence(self):
        a=table([['a','b']],[0,.5,1]);b=table([['x','y','z']],[0,.25,.75,1])
        r=compare_table(a,b)
        self.assertEqual(r['status'],'ambiguous');self.assertIsNone(r['structure_score'])
        self.assertIsNone(r['geometry']['score']);self.assertTrue(r['threshold_boundary_pairs'])
class RoleLayoutTests(unittest.TestCase):
    def test_swap_identity_detected_same_occupancy(self):
        a=doc([block('전유부분',[0,0,100,40]),block('공용부분',[0,40,100,80])])
        b=doc([block('공용부분',[0,0,100,40]),block('전유부분',[0,40,100,80])]);r=compare_documents(a,b)
        self.assertEqual(r['score'],0);self.assertEqual(r['occupancy_diagnostic']['score'],1)
    def test_value_irrelevant_and_identity_normalization(self):
        self.assertEqual(compare_documents(doc([block('전유 부분',[0,0,100,40])]),doc([block('전유부분',[0,0,100,40])]))['score'],1)
    def test_ambiguous_identity_withheld(self):
        a=doc([block(None,[0,0,100,20])]);self.assertIsNone(compare_documents(a,a)['score'])
        a=doc([block('same',[0,0,100,20]),block('same',[0,20,100,40])]);self.assertIsNone(compare_documents(a,a)['score'])
    def test_missing_and_extra_not_ignored(self):
        a=doc([block('a',[0,0,100,20]),block('b',[0,20,100,40])]);b=doc([block('a',[0,0,100,20])])
        self.assertEqual(compare_documents(a,b)['score'],.5);self.assertEqual(compare_documents(a,b)['score'],compare_documents(b,a)['score'])
    def test_page_and_inventory_policy(self):
        a=doc([block('a',[0,0,100,20])]);b=doc([block('a',[0,0,100,20])]);b['pages']*=2
        self.assertEqual(compare_documents(a,b)['score'],.5);a['complete']=False;self.assertIsNone(compare_documents(a,b)['score'])
    def test_blank_not_applicable(self):self.assertEqual(compare_documents(doc([]),doc([]))['status'],'not_applicable')
if __name__=='__main__':unittest.main()
