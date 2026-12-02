"""Oracle controls for metrics7 (docs/metrics.md). Run: python -m unittest discover -s unified_eval -p 'test_*.py'"""
import copy
import unittest

import metrics7 as M


def doc(fields=(), regions=None, tables=()):
    regions = regions if regions is not None else [{"id": "R", "role": "R", "page": 1, "order": 1, "bbox": [.05, .05, .95, .95],
                                                    "kind": "form", "parent": None, "continues_from": None}]
    return {"schema_version": 1, "complete": {k: True for k in ("fields", "tables", "regions")},
            "unknown_ids": {k: [] for k in ("fields", "tables", "regions")},
            "fields": list(fields), "regions": regions, "tables": list(tables)}


def F(i, v, b=(.1, .1, .2, .12), r="R"):
    return {"id": i, "label": i, "region": r, "page": 1, "bbox": list(b), "state": "filled" if v else "empty", "value": v, "required": True}


def C(i, r, c, rs=1, cs=1, h=()):
    return {"id": i, "row": r, "col": c, "rowspan": rs, "colspan": cs, "headers": list(h)}


class Relation(unittest.TestCase):
    def test_swap_is_binding_format_is_not(self):
        ref = doc([F("a", "1,000,000"), F("b", "2024.01.05"), F("c", "김하나")])
        fmt = doc([F("a", "1000000"), F("b", "2024-01-05"), F("c", "김하나")])
        swap = doc([F("a", "2024.01.05"), F("b", "1,000,000"), F("c", "김하나")])
        self.assertEqual(M.relation(ref, fmt)["score"], 1.0)
        r = M.relation(ref, swap)
        self.assertEqual(sorted(r["binding_errors"]), ["a", "b"])

    def test_blank_form_not_applicable(self):
        self.assertEqual(M.relation(doc([F("a", ""), F("b", "")]), doc([F("a", ""), F("b", "")]))["status"], "not_applicable")

    def test_missing_counts_once(self):
        ref = doc([F(f"f{k}", f"v{k}") for k in range(10)])
        cand = copy.deepcopy(ref); cand["fields"] = cand["fields"][3:]
        self.assertAlmostEqual(M.field_preservation(ref, cand)["score"], 0.7)
        self.assertEqual(M.relation(ref, cand)["score"], 1.0)


class Reconcile(unittest.TestCase):
    def test_row_shift_realigned_but_cell_swap_kept(self):
        vals = [("기본급", "100"), ("식대", "20"), ("수당", "30")]
        ref = doc([F(f"calc.{k}.{s}", v) for k, row in enumerate(vals) for s, v in zip(("item", "amount"), row)])
        drop = doc([F(f"calc.{k}.{s}", v) for k, row in enumerate(vals[1:]) for s, v in zip(("item", "amount"), row)])
        cand, log = M.reconcile(ref, drop)
        self.assertEqual(M.relation(ref, cand)["binding_errors"], [])
        self.assertEqual(M.field_preservation(ref, cand)["missing"], ["calc.0.amount", "calc.0.item"])
        sw = copy.deepcopy(ref)
        sw["fields"][1]["value"], sw["fields"][5]["value"] = "30", "100"
        cand, _ = M.reconcile(ref, sw)
        self.assertEqual(sorted(M.relation(ref, cand)["binding_errors"]), ["calc.0.amount", "calc.2.amount"])

    def test_composite_slot_split(self):
        ref = doc([F("dept", "연구소"), F("pos", "연구원")])
        cand = doc([F("dept", "연구소 / 연구원")]); cand["complete"]["fields"] = False; cand["unknown_ids"]["fields"] = ["pos"]
        cand, log = M.reconcile(ref, cand)
        self.assertEqual(log["composite"], [["dept", "pos"]])
        self.assertEqual(M.field_preservation(ref, cand)["score"], 1.0)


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


class Diversity(unittest.TestCase):
    def layout(self, f=lambda x, y: (x, y)):
        fs = []
        for k in range(12):
            x, y = .1 + (k % 3) * .25, .1 + (k // 3) * .15
            (x0, y0), (x1, y1) = f(x, y), f(x + .1, y + .03)
            fs.append(F(f"f{k}", f"v{k}", (x0, y0, x1, y1), "R"))
        return doc(fs)

    def test_translation_and_scale_are_zero(self):
        a = self.layout()
        b = self.layout(lambda x, y: (.5 + (x - .5) * .9 + .02, .5 + (y - .5) * .9 + .03))
        self.assertLess(M.diversity(a, a, b, "i", "i")["score"], 1e-6)

    def test_annotation_gate(self):
        a = self.layout()
        man = {"fields": [{"id": f["id"], "value": f["value"], "page": 1, "bbox": f["bbox"]} for f in a["fields"]]}
        self.assertEqual(M.diversity(a, a, a, "i", "i", man, man, annot_a=1.0, annot_b=0.8)["status"], "annotation_gate_failed_b")


class Annotation(unittest.TestCase):
    def test_hidden_partial_mismatch(self):
        man = {"fields": [{"id": "a", "value": "12,345", "page": 1, "bbox": [.1, .1, .2, .12]},
                          {"id": "b", "value": "서울특별시 강서구", "page": 1, "bbox": [.1, .2, .4, .22]},
                          {"id": "c", "value": "김하나", "page": 1, "bbox": [.1, .3, .2, .32]}]}
        boxes = {"boxes": [{"id": "a", "text": ""}, {"id": "b", "text": "서울특별시 강"}, {"id": "c", "text": "박지훈"}]}
        r = M.annotation(man, boxes)
        self.assertEqual(r["failed"], {"a": "hidden", "b": "partial", "c": "mismatch"})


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


if __name__ == "__main__":
    unittest.main()
