import unittest

from fidelity_current import score
from score_template import compare_peer_layout, same_fill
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

    def test_same_input_layout_is_independent_of_value_exchange(self):
        page = {"box": [0, 0, 700, 990]}
        fields = [dict(id=str(i), state="filled", value=str(i), slot=True, page=0,
                       box=[100, 100*i, 120, 100*i+20]) for i in range(5)]
        source = {"pages": [page], "fields": fields}
        moved = [{**f, "box": [400-70*i, 80, 420-70*i, 100]} for i, f in enumerate(fields)]
        for layout in (fields, moved):
            with self.subTest(moved=layout is moved):
                changed = [dict(f) for f in layout]
                changed[0]["value"], changed[1]["value"] = changed[1]["value"], changed[0]["value"]
                baseline = compare_peer_layout(source, {**source, "fields": layout}, inputs=("same", "same"))
                result = compare_peer_layout(source, {**source, "fields": changed}, inputs=("same", "same"))
                self.assertEqual(result["score"], baseline["score"])
                self.assertEqual(result["anchor_coverage"], 1.0)
                self.assertEqual(result["output_field_value_agreement"], 0.6)
                self.assertEqual(result["score"] > 0.15, layout is moved)
        self.assertIsNone(compare_peer_layout(source, source, inputs=("a", "b"))["score"])
        self.assertIsNone(compare_peer_layout(source, source, inputs=("a", None))["score"])
        extra = [{**fields[-1], "id": str(i)} for i in range(5, 8)]
        result = compare_peer_layout(source, {**source, "fields": fields + extra}, inputs=("a", "a"))
        self.assertEqual(result["anchors"], 5)
        self.assertEqual(result["reason"], "insufficient_shared_anchors")

    def test_whole_page_translation_is_not_layout_change(self):
        from layout_v5 import layout_distance

        source = {k: (0, 0.1 * k, 0.1 * k) for k in range(5)}
        shifted = {k: (p, x + 0.2, y + 0.1) for k, (p, x, y) in source.items()}
        result = layout_distance(source, shifted, remove_translation=True)
        self.assertEqual(result["legacy_score"], 0.5)
        self.assertEqual(result["score"], 0.0)

    def test_structure_keeps_candidate_only_local_change(self):
        from layout_v5 import structure_summary

        grid = {"G": 0.999, "blocks": [{"different": 0}],
                "candidate_blocks": [{"different": 1, "page": 1}]}
        result = structure_summary(grid)
        self.assertTrue(result["local_change"])
        self.assertEqual(result["source_changed_grid_positions"], 0)
        self.assertEqual(result["candidate_changed_grid_positions"], 1)
        self.assertIsNone(structure_summary({"G": None, "blocks": []})["local_change"])
