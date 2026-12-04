"""Desired-invariant probes. Expected failures on reviewed U2; not historical passing suite.
Run: python experiments/gpt_u2_followup/probes.py
"""
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]/"skills/docgen-eval/scripts"))
import metrics7 as M

def doc(items):
    return {"schema_version":1,"complete":{"fields":True,"tables":True,"regions":True},
            "unknown_ids":{"fields":[],"tables":[],"regions":[]},"tables":[],"regions":[],
            "fields":[{"id":k,"label":k,"region":"scope","page":1,
                       "bbox":[.1,.1+i*.1,.3,.15+i*.1],"required":True,
                       "value":v,"state":"empty" if v=="" else "filled"} for i,(k,v) in enumerate(items)]}

def manifest(items):
    return {"fields":[{"id":k,"value":v,"page":1,"bbox":[.1,.1,.3,.2]} for k,v in items]}

def boxes(items):
    return {"boxes":[{"id":k,"text":v} for k,v in items]}

class FalsePassProbes(unittest.TestCase):
    def test_decimal_and_sign(self):
        for expected, actual in [("12.34","1234"),("-100","100")]:
            with self.subTest(expected=expected):
                got={"state":"filled","value":actual}
                self.assertNotIn(M.classify_value(expected,got,[]),M.OK_REL)
                self.assertNotEqual(M.box_class(expected,actual),"ok")

    def test_near_not_correct(self):
        a,b=doc([("amount","10000")]),doc([("amount","10001")])
        self.assertNotEqual(M.relation(a,b)["score"],1)

    def test_missing_relation_not_perfect(self):
        a,b=doc([("a","A"),("b","B")]),doc([("a","A")])
        self.assertNotEqual(M.relation(a,b)["score"],1)

    def test_empty_hallucination(self):
        a,b=doc([("a","A"),("blank","")]),doc([("a","A"),("blank","B")])
        self.assertNotEqual(M.relation(a,b)["score"],1)

    def test_value_only_row_alignment_cannot_prove_identity(self):
        a=doc([("items.1.amount","100"),("items.2.amount","200")])
        b=doc([("items.1.amount","200"),("items.2.amount","100")])
        aligned,log=M.reconcile(a,b)
        self.assertNotEqual(M.relation(a,aligned)["score"],1)

    def test_composite_does_not_create_verified_field(self):
        a=doc([("department","A"),("title","B")])
        b=doc([("department","A / B")]);b["complete"]["fields"]=False
        aligned,log=M.reconcile(a,b)
        self.assertFalse(aligned["complete"]["fields"])
        self.assertNotEqual(M.field_preservation(a,aligned)["score"],1)

    def test_unread_annotation(self):
        m=manifest([("a","A"),("b","B")])
        self.assertNotEqual(M.annotation(m,boxes([("a","A")]))["score"],1)

    def test_unverified_semantics(self):
        m=manifest([("a","A")])
        self.assertNotEqual(M.annotation(m,boxes([("a","A")]),doc([]))["score"],1)

    def test_overlap_is_not_semantic_equivalence(self):
        m=manifest([("a","A")])
        self.assertNotEqual(M.annotation(m,boxes([("a","A")]),doc([("a","B")]))["score"],1)

    def test_robustness_missing_stress_id(self):
        c={"name":"long","baseline":(manifest([("a","A"),("b","B")]),boxes([("a","A"),("b","B")])),
           "stress":(manifest([("a","AAAA")]),boxes([("a","AAAA")]))}
        self.assertNotEqual(M.robustness([c])["score"],1)

    def test_robustness_unread_stress_box(self):
        c={"name":"long","baseline":(manifest([("a","A"),("b","B")]),boxes([("a","A"),("b","B")])),
           "stress":(manifest([("a","AAAA"),("b","BBBB")]),boxes([("a","AAAA")]))}
        self.assertNotEqual(M.robustness([c])["score"],1)

    def test_diversity_requires_annotation_gate(self):
        a=doc([("a","A"),("b","B"),("c","C")])
        m=manifest([("a","A"),("b","B"),("c","C")])
        self.assertIsNone(M.diversity(a,a,a,"x","x",m,m)["score"])

    def test_diversity_requires_manifests(self):
        a=doc([("a","A"),("b","B"),("c","C")])
        self.assertIsNone(M.diversity(a,a,a,"x","x")["score"])

    def test_diversity_rejects_altered_values(self):
        a=doc([("a","A"),("b","B"),("c","C")])
        b=doc([("a","A"),("b","B"),("c","Z")])
        ma=manifest([("a","A"),("b","B"),("c","C")])
        mb=manifest([("a","A"),("b","B"),("c","Z")])
        self.assertIsNone(M.diversity(a,a,b,"x","x",ma,mb,annot_a=1,annot_b=1)["score"])

if __name__=="__main__": unittest.main()
