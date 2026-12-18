"""Shared pixel and text helpers keep the exact behaviour the M1 rules were tuned with."""
import unittest
import numpy as np
from astra_eval.core.pixels import ink_mask, ink_count, stamp, stamp_similarity
from astra_eval.core.matching import similarity, sequence_ratio


class PixelTests(unittest.TestCase):
    def test_ink_is_measured_against_the_median(self):
        patch = np.full((10, 10), 200, np.uint8)
        patch[2:4, 2:7] = 150          # 50 below the median
        patch[6, 2:5] = 160            # 40 below the median
        self.assertEqual(ink_count(patch, 45), 10)
        self.assertEqual(ink_count(patch, 39), 13)
        self.assertEqual(int(ink_mask(patch).sum()), 10)
        # A light glyph on a dark band counts the same way.
        self.assertEqual(ink_count(255 - patch, 45), 10)

    def test_empty_patch_has_no_ink(self):
        empty = np.zeros((0, 5), np.uint8)
        self.assertEqual(ink_count(empty, 45), 0)
        self.assertEqual(ink_mask(empty).shape, (0, 5))

    def test_stamp_similarity(self):
        page = {'_gray': np.full((40, 80), 255, np.uint8)}
        page['_gray'][10:30, 10:60] = 0
        page['_gray'][15:25, 20:50] = 255
        picture = stamp(page, [0, 0, 80, 40])
        self.assertEqual(picture.shape, (24, 96))
        self.assertEqual(stamp_similarity(picture, picture), 1.0)
        self.assertEqual(stamp_similarity(None, picture), 0)
        self.assertIsNone(stamp({'_gray': np.full((20, 20), 255, np.uint8)}, [0, 0, 20, 20]))

    def test_text_ratios(self):
        self.assertEqual(similarity('', 'a'), 0)
        self.assertEqual(sequence_ratio('', 'a'), 0)
        # similarity reports equality as int 1; sequence_ratio stays a float.
        # Reports serialise these differently, so callers keep their own choice.
        self.assertIs(type(similarity('성명', '성명')), int)
        self.assertIs(type(sequence_ratio('성명', '성명')), float)
        self.assertAlmostEqual(similarity('주소', '주소지'), sequence_ratio('주소', '주소지'))


if __name__ == '__main__':
    unittest.main()
