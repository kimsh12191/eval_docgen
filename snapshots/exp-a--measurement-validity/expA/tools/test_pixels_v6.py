import unittest

from audit_aliases_v6 import named_aliases
from validate_pixels_v6 import combine, trace


class PixelValidationTests(unittest.TestCase):
    def test_trace_does_not_turn_letter_oh_into_zero(self):
        self.assertEqual(trace("Q 0 0 1 / Q002년"), {"Q001", "Q002"})
        self.assertEqual(trace("QOO1 Q0123"), set())

    def test_disagreeing_recognizers_abstain(self):
        self.assertEqual(combine([("correct", ["Q013"]), ("different", ["Q014"])]),
                         ("ambiguous", ["Q013", "Q014"]))
        self.assertEqual(combine([("unreadable", []), ("correct", ["Q013"])]),
                         ("correct", ["Q013"]))

    def test_semantic_aliases_context(self):
        expected = named_aliases("pay_stub", "opus_t1",
                                 ["calculation.row3.amount", "deductions.item1.name"])
        self.assertEqual(expected["calculation.row3.amount"], "calc_methods.2.amount")
        self.assertEqual(expected["deductions.item1.name"], "deductions.0.name")
        self.assertNotIn("beneficiary_bank.branch_address",
                         named_aliases("hana_official_199", "opus_t1", []))


if __name__ == "__main__":
    unittest.main()
