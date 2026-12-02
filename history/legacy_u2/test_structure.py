"""Historical U2 M4/M6 controls; these are not current structure metrics."""
import unittest
import legacy_u2_metrics as M

def doc(fields=(), regions=None, tables=()):
    regions = regions if regions is not None else [{"id": "R", "role": "R", "page": 1, "order": 1, "bbox": [.05, .05, .95, .95],
                                                    "kind": "form", "parent": None, "continues_from": None}]
    return {"schema_version": 1, "complete": {k: True for k in ("fields", "tables", "regions")},
            "unknown_ids": {k: [] for k in ("fields", "tables", "regions")},
            "fields": list(fields), "regions": regions, "tables": list(tables)}

def C(i, r, c, rs=1, cs=1, h=()):
    return {"id": i, "row": r, "col": c, "rowspan": rs, "colspan": cs, "headers": list(h)}

class Tables(unittest.TestCase):
    def test_column_insert_is_local(self):
        def grid(extra):
            off = 1 if extra else 0
            cells = [C(f"h{c}", 0, c + off) for c in range(4)] + [C(f"r{r}c{c}", r, c + off, h=(f"h{c}",)) for r in range(1, 4) for c in range(4)]
            if extra:
                cells += [C("x:h", 0, 0)] + [C(f"x:{r}", r, 0, h=("x:h",)) for r in range(1, 4)]
            return doc(tables=[{"id": "t", "region": "R", "page": 1, "bbox": [.1, .1, .9, .9], "cells": cells}])
        t = M.table_structure(grid(False), grid(True))
        self.assertGreater(t["score"], 0.85)
        self.assertEqual(t["edits"], 4)

class DocumentStructure(unittest.TestCase):
    def regions(self, order):
        ys = [(.02 + .16 * k, .16 + .16 * k) for k in range(6)]
        return [{"id": i, "role": i, "page": 1, "order": k + 1, "bbox": [.07, ys[k][0], .93, ys[k][1]], "kind": "form",
                 "parent": None, "continues_from": None} for k, i in enumerate(order)]

    def test_larger_reorder_scores_lower(self):
        ref = doc(regions=self.regions("abcdef"))
        near = M.document_structure(ref, doc(regions=self.regions("abdcef")))["score"]
        far = M.document_structure(ref, doc(regions=self.regions("fabcde")))["score"]
        self.assertLess(far, near)
