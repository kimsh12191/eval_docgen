"""Pixel measurements shared by M1 modules.

Ink is measured against the patch median, so dark text on white and light text on a
shaded band count alike. Callers pass their own threshold: modules calibrated their
rules with different values (45 for cell content, 40 for changed print runs).
"""
import numpy as np
import cv2 as cv
from astra_eval.core.vision import crop


def ink_mask(im, threshold=45):
    """Boolean mask of pixels farther than threshold from the patch median."""
    if not im.size:
        return np.zeros_like(im, dtype=bool)
    return np.abs(im.astype('int16') - int(np.median(im))) > threshold


def ink_count(im, threshold):
    """Number of ink pixels in a patch; 0 for an empty patch."""
    return int(np.count_nonzero(ink_mask(im, threshold)))


def stamp(page, box):
    """Normalised glyph picture of a text box: 96x24, inter-glyph whitespace removed."""
    patch = crop(page['_gray'], box)
    im = cv.absdiff(patch, int(np.median(patch)))
    x, y, w, h = cv.boundingRect((im > 48).astype('uint8'))
    if w < 4 or h < 4:
        return None
    body = im[y:y + h, x:x + w]
    # Drop whitespace between spread-out glyphs before comparing shapes.
    body = body[:, body.max(axis=0) > 45]
    return cv.resize(body, (96, 24), interpolation=cv.INTER_AREA)


def stamp_similarity(x, y):
    """Peak normalised cross-correlation of two stamps (0 if either is missing)."""
    if x is None or y is None:
        return 0
    padded = cv.copyMakeBorder(x, 2, 2, 4, 4, cv.BORDER_CONSTANT, value=0)
    return round(float(cv.matchTemplate(padded, y, cv.TM_CCOEFF_NORMED).max()), 3)
