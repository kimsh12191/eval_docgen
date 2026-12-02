import os
from pathlib import Path
import tempfile
import unittest

from evaluate_v5 import PILOT, robust
from fidelity_v5 import fidelity
from layout_v5 import anchors, layout_distance
from render_audit_v5 import browser_script, run


def f(label, value="", *, section="", headers=(), state=None):
    return dict(label=label, section=section, headers=list(headers), value=value,
                state=state or ("filled" if value else "empty"))


def doc(*fields):
    return {"complete":True,"fields":fields}


class RevisedChecks(unittest.TestCase):
    def test_aliases_do_not_allow_wrong_section_or_value(self):
        r = doc(f("성명 Name","AAA",section="1 신청인(송금인) Applicant"),
                f("주소 Address","X",section="2 수취인 Beneficiary"))
        g = doc(f("성명","BBB",section="① 신청인(송금인) Applicant"),
                f("주소","X",section="① 신청인(송금인) Applicant"))
        z = fidelity(r,g,PILOT)
        self.assertEqual(z["field_counts"], {"missing":1,"preserved":1})
        self.assertEqual(z["relation_counts"], {"not_matched":1,"wrong_value":1})

    def test_header_can_identify_slot_but_does_not_use_value(self):
        r = doc(f("송금수수료","10"),f("전신료","20"))
        g = doc(f("","20",headers=["송금수수료"]),f("","10",headers=["전신료"]))
        self.assertEqual(fidelity(r,g,PILOT)["relation_counts"],{"wrong_value":2})

    def test_confirmed_units_only_and_empty_is_not_filled(self):
        r = doc(f("실효세율(%)","10%"),f("주민번호","100%"),f("비고"))
        g = doc(f("실효세율(%)","10"),f("주민번호","100"),f("비고","내용"))
        z = fidelity(r,g)
        self.assertEqual(z["unit_notation_accepted"],[0])
        self.assertEqual(z["relation_counts"],{"correct":1,"wrong_value":1,"unexpected_value":1})

    def test_diversity_relabel_and_reflow(self):
        slots = [{"id":str(i),"page":0,"slot":True,"box":[100,100*i,120,100*i+20]}
                 for i in range(4)]
        pages=[{"box":[0,0,640,900]}]
        ids={str(i):f"semantic-{i}" for i in range(4)}
        old=anchors({"pages":pages,"fields":slots},ids)
        labels=[{**s,"id":"alias-"+s["id"],"value":"different caption"} for s in slots]
        renamed=anchors({"pages":pages,"fields":labels},{"alias-"+k:v for k,v in ids.items()})
        self.assertEqual(layout_distance(old,renamed)["score"],0)
        moved=[{**s,"box":[400-100*i,0,420-100*i,20]} for i,s in enumerate(slots)]
        new=anchors({"pages":pages,"fields":moved},ids)
        self.assertGreater(layout_distance(old,new)["score"],0.5)

    @unittest.skipUnless(os.environ.get("DOCGEN_TEST_CHROMIUM"), "set DOCGEN_TEST_CHROMIUM")
    def test_browser_hidden_value_and_non_field_overflow(self):
        text = """<!doctype html><html><head><meta charset="utf-8"></head><body>
        <main class="page" style="width:400px">
        <table><tr><th>담당자</th><td data-field="clerk"><span style="visibility:hidden">Q030</span></td></tr>
        <tr><th>결재권자</th><td data-field="manager">Q031</td></tr></table>
        <p style="margin-top:650px">This printed note is outside the page.</p>
        </main></body></html>"""
        with tempfile.TemporaryDirectory(dir=Path.cwd()) as temp:
            p=Path(temp)/"hidden_value.html"
            p.write_text(text,encoding="utf-8")
            r=run(Path(os.environ["DOCGEN_TEST_CHROMIUM"]),p,browser_script())
        by_id={v["id"]:v for v in r["normal"]["fields"]}
        self.assertTrue(by_id["clerk"]["slot"])
        self.assertEqual(by_id["clerk"]["state"],"empty")
        self.assertEqual(by_id["manager"]["value"],"Q031")
        self.assertFalse(robust(r)["page_gate_pass"])
        self.assertTrue(robust(r)["normal_overflow_pages"])


if __name__ == "__main__":
    unittest.main()
