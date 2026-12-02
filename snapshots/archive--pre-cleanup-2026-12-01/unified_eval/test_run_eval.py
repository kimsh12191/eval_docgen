import unittest
import tempfile
from pathlib import Path
from run_eval import static_html, baseline

class BrowserFreeTests(unittest.TestCase):
    def test_static_html(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"a.html";p.write_text('<script>throw Error("never execute")</script><table><tr><td data-field="name" colspan="2">x</td></tr></table>',encoding="utf-8")
            r=static_html(p)
            self.assertEqual(r["field_occurrences"],{"name":1})
            self.assertEqual(r["declared_spans"][0]["colspan"],"2")
    def test_baseline(self):
        d={"checks":[{"id":k,"status":"pass","observation":"visible","evidence":[]} for k in ("clipping","overlap","page_cutoff","glyphs")]}
        self.assertEqual(baseline(d,1)["score"],1)
        d["checks"][0]["status"]="unknown"
        self.assertIsNone(baseline(d,1)["score"])
        d["checks"][0]["status"]="fail"
        with self.assertRaises(ValueError):baseline(d,1)
        d["checks"][0]["evidence"]=[{"page":1,"bbox":[0.1,0.2,0.3,0.4],"detail":"clipped"}]
        self.assertEqual(baseline(d,1)["score"],.75)

if __name__=="__main__":unittest.main()
