import unittest

from fidelity_v8 import score


def f(label, value="", headers=(), section="", state=None):
    return {"label": label, "section": section, "headers": list(headers), "value": value,
            "state": state or ("filled" if value else "empty")}


def doc(*x):
    return {"complete": True, "fields": list(x)}


class V8(unittest.TestCase):
    def test_section_names_are_ignored(self):
        r = doc(f("성명", "A", section="헤더"))
        g = doc(f("성명", "A", section="거주 구분 정보"))
        self.assertEqual(score(r, g)["field_preservation"]["score"], 1.0)

    def test_repeated_rows_compared_as_pool(self):
        r = doc(f("임금 항목", "X", ["지급"]), f("임금 항목", "Y", ["지급"]), f("임금 항목", "Z", ["지급"]))
        g = doc(f("임금 항목", "X", ["지급", "1행"]), f("임금 항목", "Z", ["지급", "3행"]))
        z = score(r, g)
        self.assertAlmostEqual(z["field_preservation"]["score"], 2 / 3)
        self.assertEqual(z["relation_counts"], {"correct": 2})
        self.assertEqual(z["missing"], ["임금 항목"])

    def test_unique_fields_detect_swap(self):
        r = doc(f("성명", "A"), f("주소", "B"))
        g = doc(f("성명", "B"), f("주소", "A"))
        self.assertEqual(score(r, g)["relation_counts"], {"wrong_value": 2})

    def test_values_not_used_for_matching(self):
        r = doc(f("성명", "A"))
        g = doc(f("이름", "A"))
        self.assertEqual(score(r, g)["field_preservation"]["score"], 0.0)


if __name__ == "__main__":
    unittest.main()
