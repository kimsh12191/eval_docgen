import copy
import unittest
from metrics import score, diversity, validate

def fixture():
    return {"schema_version":1,"complete":{"fields":True,"tables":True,"regions":True},
      "unknown_ids":{"fields":[],"tables":[],"regions":[]},
      "fields":[{"id":i,"label":i,"region":r,"page":1,"bbox":b,"state":"filled","value":v,"required":True}
                for i,r,b,v in [("f1","r1",[.1,.1,.3,.15],"A"),("f2","r2",[.1,.4,.3,.45],"B")]],
      "regions":[{"id":r,"role":r,"kind":"form","page":1,"order":i,"bbox":b,"parent":None,"continues_from":None}
                 for i,r,b in [(1,"r1",[.05,.05,.9,.25]),(2,"r2",[.05,.35,.9,.55]),(3,"r3",[.05,.65,.9,.85])]],
      "tables":[{"id":"t","region":"r3","page":1,"bbox":[.05,.65,.9,.85],"cells":[
        {"id":"h","row":0,"col":0,"rowspan":1,"colspan":2,"headers":[]},
        {"id":"a","row":1,"col":0,"rowspan":1,"colspan":1,"headers":["h"]},
        {"id":"b","row":1,"col":1,"rowspan":1,"colspan":1,"headers":["h"]}]}]}

class Controls(unittest.TestCase):
    def test_identity(self):
        a=fixture();s=score(a,a)
        for k in ("field_preservation","relation_preservation","table_structure","document_structure"):self.assertEqual(s[k]["score"],1)
        self.assertEqual(diversity(a,a,a,"x","x")["score"],0)
    def test_missing_and_unknown(self):
        a=fixture();b=copy.deepcopy(a);b["fields"].pop()
        s=score(a,b);self.assertEqual(s["field_preservation"]["score"],.5);self.assertEqual(s["relation_preservation"]["score"],.5)
        b["complete"]["fields"]=False;s=score(a,b)
        self.assertIsNone(s["field_preservation"]["score"]);self.assertEqual(s["field_preservation"]["lower"],.5);self.assertEqual(s["field_preservation"]["upper"],1)
    def test_swap(self):
        a=fixture();b=copy.deepcopy(a);b["fields"][0]["value"],b["fields"][1]["value"]="B","A"
        s=score(a,b);self.assertEqual(s["field_preservation"]["score"],1);self.assertEqual(s["relation_preservation"]["score"],0)
        self.assertEqual(diversity(a,a,b,"x","x")["status"],"quality_gate_failed")
    def test_split(self):
        a=fixture();b=copy.deepcopy(a);b["tables"][0]["cells"][0]["colspan"]=1
        b["tables"][0]["cells"].append({"id":"extra:split","row":0,"col":1,"rowspan":1,"colspan":1,"headers":[]})
        s=score(a,b);self.assertLess(s["table_structure"]["score"],1);self.assertFalse(s["table_structure"]["tables"]["t"]["exact_match"])
    def test_reorder(self):
        a=fixture();b=copy.deepcopy(a)
        b["regions"][0]["order"],b["regions"][1]["order"]=2,1
        self.assertLess(score(a,b)["document_structure"]["score"],1)
        self.assertGreater(diversity(a,a,b,"x","x")["score"],0)
    def test_robustness(self):
        a=fixture();audit={"cases":[{"id":"normal","status":"pass","evidence":["image"]},{"id":"long","status":"fail"}]}
        self.assertEqual(score(a,a,audit)["robustness"]["score"],.5)
    def test_duplicate(self):
        a=fixture();a["fields"].append(copy.deepcopy(a["fields"][0]))
        with self.assertRaises(ValueError):validate(a)

if __name__=="__main__":unittest.main()
