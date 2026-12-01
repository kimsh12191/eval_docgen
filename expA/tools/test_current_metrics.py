import unittest

from fidelity_current import score
from score_template import same_fill
from test_fidelity_v8 import doc, f


class CurrentMetrics(unittest.TestCase):
    def test_swap_across_repeated_rows(self):
        a = doc(f("매수비율", "30"), f("매수비율", "70"))
        b = doc(f("매수비율", "70"), f("매수비율", "30"))
        r = score(a, b)
        self.assertEqual(r["confirmed_field_fraction"]["score"], 1)
        self.assertEqual(r["relation_counts"], {"wrong_value": 2})

    def test_reordering_identified_roles(self):
        a = f("전화", "111", section="대리인")
        b = f("전화", "222", section="임차인")
        self.assertEqual(score(doc(a,b),doc(b,a))["relation_counts"], {"correct": 2})

    def test_bilingual_match_requires_compatible_gloss(self):
        for name, expected in [("은행명", 1), ("은행명(Branch)", 0)]:
            self.assertEqual(score(doc(f("은행명(Bank)")),doc(f(name)))["confirmed_field_fraction"]["score"], expected)

    def test_fill_mismatch_blocks_diversity(self):
        fields = [dict(id=str(i), state="filled", value=str(i)) for i in range(100)]
        changed = [*fields[:-1], dict(fields[-1], value="changed")]
        self.assertFalse(same_fill({"fields":fields}, {"fields":changed})[0])
