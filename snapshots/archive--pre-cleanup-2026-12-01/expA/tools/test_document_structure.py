import unittest
from copy import deepcopy

from document_structure import score_document_structure


def region(rid, role, order, y, **extra):
    return dict(
        id=rid, role=role, page=1, order=order, box=[0.1, y, 0.9, y + 0.1], **extra
    )


def doc(*regions, complete=True):
    return dict(complete=complete, regions=list(regions))


class DocumentStructure(unittest.TestCase):
    def test_matches_semantic_roles_and_not_local_ids(self):
        ref = doc(region("a", "신청인", 1, 0.15), region("b", "거래내역", 2, 0.5))
        same = doc(region("X", "신청인", 1, 0.20), region("Y", "거래내역", 2, 0.55))
        z = score_document_structure(ref, same)
        self.assertEqual(z["status"], "compared")
        self.assertEqual(z["relation_agreement"]["score"], 1)

    def test_swapped_regions(self):
        a = region("a", "신청인", 1, 0.15)
        b = region("b", "거래내역", 2, 0.5)
        z = score_document_structure(
            doc(a, b),
            doc(region("x", "거래내역", 1, 0.15), region("y", "신청인", 2, 0.5)),
        )
        self.assertEqual(z["region_preservation"]["score"], 1)
        self.assertEqual(z["relations"]["vertical"]["score"], 0)
        self.assertEqual(z["relations"]["reading_order"]["score"], 0)

    def test_group_and_continuation(self):
        info = region("a", "정보", 1, 0.1)
        first = region("r", "거래", 2, 0.5, parent="a", occurrence="처음")
        second = {
            **region("s", "거래", 1, 0.2, continues_from="r", occurrence="계속"),
            "page": 2,
        }
        original = doc(info, first, second)
        candidate = deepcopy(original)
        candidate["regions"][1].pop("parent")
        candidate["regions"][2].pop("continues_from")
        self.assertEqual(
            score_document_structure(original, candidate)["relations"]["continuation"][
                "score"
            ],
            0,
        )
        self.assertEqual(
            score_document_structure(original, candidate)["relations"]["group"][
                "score"
            ],
            0,
        )

    def test_ambiguous_roles_abstain(self):
        a = doc(region("a", "내역", 1, 0.2), region("b", "내역", 2, 0.5))
        z = score_document_structure(a, a)
        self.assertEqual(z["status"], "insufficient_matches")
        self.assertEqual(z["region_preservation"]["score"], 0)
        self.assertIsNone(z["relation_agreement"]["score"])

    def test_malformed_hierarchy_and_page_are_rejected(self):
        a = doc(region("a", "신청인", 1, 0.2, parent="a"))
        with self.assertRaises(ValueError):
            score_document_structure(a, a)
        b = doc(region("b", "거래내역", 1, 0.2, continues_from="b"))
        with self.assertRaises(ValueError):
            score_document_structure(b, b)
