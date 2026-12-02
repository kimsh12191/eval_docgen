import unittest

from fidelity import score


def field(label, value="", *, section="", headers=(), state=None, field_id=""):
    return dict(label=label, value=value, section=section, headers=list(headers),
                state=state or ("filled" if value else "empty"), field_id=field_id)


def doc(*fields, complete=True):
    return {"complete": complete, "fields": fields}


class FidelityTest(unittest.TestCase):
    def test_missing_field_vs_missing_value(self):
        ref = doc(field("담당자", "Q030"), field("결재권자", "Q031"))
        got = doc(field("담당자"))
        result = score(ref, got)
        self.assertEqual(result["field_preservation"]["score"], 0.5)
        self.assertEqual(result["relation_preservation_on_judged_matches"]["score"], 0)
        self.assertEqual(result["field_counts"], {"missing": 1, "preserved": 1})
        self.assertEqual(result["details"][0]["relation"], "missing_value")

    def test_swap_values_vs_reordering_fields(self):
        ref = doc(field("담당자", "Q030"), field("결재권자", "Q031"))
        swap = score(ref, doc(field("결재권자", "Q030"), field("담당자", "Q031")))
        self.assertEqual(swap["field_preservation"]["score"], 1)
        self.assertEqual(swap["relation_counts"], {"wrong_value": 2})
        moved = score(ref, doc(*reversed(ref["fields"])))
        self.assertEqual(moved["relation_counts"], {"correct": 2})

    def test_transpose_and_repeated_values(self):
        ref = doc(field("금액", "100", headers=("3월", "급여")),
                  field("금액", "100", headers=("4월", "급여")))
        got = doc(field("금액", "900", headers=("급여", "4월")),
                  field("금액", "100", headers=("급여", "3월")))
        result = score(ref, got)
        self.assertEqual(result["field_preservation"]["score"], 1)
        self.assertEqual(result["relation_counts"], {"correct": 1, "wrong_value": 1})
        self.assertEqual(result["details"][1]["candidate"], 0)

    def test_raw_identical_values_cannot_disambiguate_fields(self):
        ref = doc(field("금액", "100"), field("금액", "200"))
        result = score(ref, doc(field("금액", "100")))
        self.assertEqual(result["field_counts"], {"ambiguous": 2})
        self.assertIsNone(result["field_preservation"]["score"])

    def test_empty_vs_unreadable(self):
        ref = doc(field("비고"), field("계좌", state="unreadable"), field("담당자", "Q030"))
        got = doc(field("비고", "임의의 값"), field("계좌"), field("담당자", "Q030"))
        result = score(ref, got)
        self.assertEqual(result["relation_counts"],
                         {"correct": 1, "unexpected_value": 1, "unreadable": 1})
        self.assertEqual(result["relation_judgment_coverage"]["score"], 2/3)

    def test_partial_read_never_proves_absence(self):
        ref = doc(field("담당자", "Q030"), field("결재권자", "Q031"))
        result = score(ref, doc(field("담당자", "Q030"), complete=False))
        self.assertEqual(result["field_counts"], {"preserved": 1, "unconfirmed": 1})
        self.assertIsNone(result["field_preservation"]["score"])
        self.assertEqual(result["confirmed_field_fraction"]["score"], 0.5)

    def test_shared_id_allows_label_variant_but_distinct_ids_do_not_match(self):
        ref = doc(field("담당자", "Q030", field_id="bank.clerk"))
        renamed = doc(field("Clerk", "Q030", field_id="bank.clerk"))
        other = doc(field("담당자", "Q030", field_id="applicant.clerk"))
        self.assertEqual(score(ref, renamed)["relation_counts"], {"correct": 1})
        self.assertEqual(score(ref, other)["field_counts"], {"missing": 1})

    def test_value_comparison_preserves_significant_spaces_and_punctuation(self):
        ref = doc(field("구분", "AB C"), field("금액", "12.30"))
        got = doc(field("구분", "A BC"), field("금액", "1230"))
        self.assertEqual(score(ref, got)["relation_counts"], {"wrong_value": 2})


if __name__ == "__main__":
    unittest.main()
