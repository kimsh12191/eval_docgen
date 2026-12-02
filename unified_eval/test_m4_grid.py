import unittest
from m4_grid import compare_grids, relspans, score_documents, span_reward


def doc(tables=(), unknown=(), complete=True):
    return {'complete':complete,'unknown_ids':list(unknown),'tables':[{'id':i,'grid':g} for i,g in tables]}


class M4GridTests(unittest.TestCase):
    def test_rename_invariance(self):
        self.assertEqual(compare_grids([['A','A'],['B','C']],[['x','x'],['y','z']])['score'],1)

    def test_delete_row(self):
        a=[[f'{i}:{j}' for j in range(3)] for i in range(4)]
        b=a[:1]+a[2:]
        self.assertAlmostEqual(compare_grids(a,b)['score'],18/21)

    def test_delete_column(self):
        a=[['a','b','c'],['d','e','f']]
        b=[['a','c'],['d','f']]
        self.assertAlmostEqual(compare_grids(a,b)['score'],.8)

    def test_split(self):
        a=[['a','a','a'],['b','c','d'],['e','f','g']]
        b=[['x','y','z'],['b','c','d'],['e','f','g']]
        s=compare_grids(a,b)
        self.assertAlmostEqual(s['score'],7/9)
        self.assertEqual(s['nonperfect_aligned_slots'],3)
        self.assertEqual(compare_grids(b,a)['score'],s['score'])

    def test_vertical_span(self):
        self.assertAlmostEqual(compare_grids([['x','a'],['x','b']],[['x','a'],['y','b']])['score'],.75)

    def test_enclosing_rectangle_reward(self):
        self.assertEqual(span_reward((0,0,2,1),(0,0,1,2)),.25)

    def test_invalid_grid(self):
        for g in ([],[[]],[['a'],['a','b']],[['a','a'],['a','b']],[['a','b','a']],[[None]]):
            with self.subTest(g=g), self.assertRaises(ValueError): relspans(g)

    def test_missing_extra(self):
        a=doc([('A',[['a']]),('B',[['b']])]);b=doc([('A',[['x']]),('C',[['c']])])
        s=score_documents(a,b)
        self.assertAlmostEqual(s['score'],1/3)
        self.assertEqual(s['tables']['B']['status'],'missing')
        self.assertEqual(s['tables']['C']['status'],'extra')

    def test_unknown(self):
        a=doc([('A',[['a']]),('B',[['b']])]);b=doc([('A',[['x']])],['B'])
        s=score_documents(a,b)
        self.assertIsNone(s['score']); self.assertEqual((s['lower'],s['upper']),(.5,1.0))

    def test_incomplete(self):
        s=score_documents(doc([('A',[['a']])]),doc(complete=False))
        self.assertIsNone(s['score']); self.assertIsNone(s['lower'])

    def test_no_tables(self):
        self.assertEqual(score_documents(doc(),doc())['status'],'not_applicable')

    def test_duplicate_ids(self):
        with self.assertRaises(ValueError): score_documents(doc([('A',[['a']]),('A',[['b']])]),doc())

    def test_table_order_invariant(self):
        a=doc([('A',[['a']]),('B',[['b','c']])]);b=doc([('B',[['x','y']]),('A',[['z']])])
        self.assertEqual(score_documents(a,b)['score'],1)

    def test_bounds(self):
        for a,b in [([['a','a'],['b','c']],[['x','y'],['x','z']]),([['a']],[['x','y']])]:
            s=compare_grids(a,b)
            self.assertTrue(0 <= s['score'] <= s['upper_bound'] <= 1+1e-12)

if __name__=='__main__': unittest.main()
