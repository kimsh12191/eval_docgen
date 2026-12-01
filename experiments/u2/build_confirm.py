"""u2 confirmation set (docs/u2_confirm_design.md): new form (withholding receipt) + new row manipulations on pay."""
import copy, json, random, re, sys
from pathlib import Path
from bs4 import BeautifulSoup
sys.path.insert(0, str(Path(__file__).parent))
import build_controls as BC
BC.VALUES["wth"] = {"year": "2023", "payer.name": "(주)대한물류", "payer.ceo": "오세훈", "payer.biz_no": "214-81-66032",
  "payer.address": "서울특별시 강서구 공항대로 227", "earner.name": "윤하린", "earner.rrn": "950604-2******",
  "earner.address": "인천광역시 연수구 센트럴로 160", "work.company": "(주)대한물류", "work.biz_no": "214-81-66032",
  "work.period": "2023.01.01~2023.12.31", "work.salary": "41,600,000", "work.bonus": "3,200,000", "work.total": "44,800,000",
  "nontax.meal": "2,400,000", "nontax.total": "2,400,000", "tax.final_income": "1,284,370", "tax.final_local": "128,430",
  "tax.prepaid_income": "1,402,200", "tax.prepaid_local": "140,220", "tax.diff_income": "-117,830", "tax.diff_local": "-11,790",
  "tax.effective_rate": "2.87", "issue_date": "2024.02.28", "tax_office": "강서세무서장"}
BC.FORMS = {"wth": "withholding_receipt"}
info = BC.build("wth", "withholding_receipt")
for v in ("clip", "stress_I", "stress_clip", "addcol", "lightlines", "restyle", "gen_opus", "gen_sonnet"):
    for p in BC.OUT.joinpath("wth").glob(f"{v}.html"): p.unlink()
print("wth", [k for k in info if k not in ("clip", "stress_I", "stress_clip", "addcol", "lightlines", "restyle", "gen_opus", "gen_sonnet")])

# pay row manipulations
d = BC.OUT / "pay"; base = BeautifulSoup((d / "I.html").read_text(encoding="utf-8"), "html.parser")
rows = lambda s: [tr for tr in s.find_all("tr") if tr.select_one('[data-field^="calc_methods."]')]
s = copy.copy(base); r = rows(s)
new = BeautifulSoup('<tr><td class="c">&nbsp;</td><td>&nbsp;</td><td class="num">&nbsp;</td></tr>', "html.parser")
r[0].insert_before(new); (d / "rowinsert.html").write_text(str(s), encoding="utf-8")
s = copy.copy(base); r = rows(s); a, b = r[1], r[4]
a_html, b_html = str(a), str(b)
a.replace_with(BeautifulSoup(b_html, "html.parser")); r = rows(s); r[1].insert_after(BeautifulSoup(a_html, "html.parser")); rows(s)[5].decompose() if False else None
# simpler: rebuild order explicitly
s = copy.copy(base); r = rows(s); order = [0, 4, 2, 3, 1, 5, 6]; htmls = [str(x) for x in r]
for x, k in zip(r, order): x.replace_with(BeautifulSoup(htmls[k], "html.parser"))
(d / "rowswap.html").write_text(str(s), encoding="utf-8")
s = copy.copy(base)
e1, e3 = s.select_one('[data-field="calc_methods.1.amount"]'), s.select_one('[data-field="calc_methods.3.amount"]')
e1.string, e3.string = e3.get_text(), e1.get_text(); (d / "cellswap.html").write_text(str(s), encoding="utf-8")
v = json.load(open(d / "variants.json"))
v.update({"rowinsert": {"change": "blank calc row inserted before row 0"}, "rowswap": {"change": "calc rows 1 and 4 exchanged (tuples intact)", "order": order},
          "cellswap": {"swapped": [["calc_methods.1.amount", "calc_methods.3.amount"]]}})
json.dump(v, open(d / "variants.json", "w"), ensure_ascii=False, indent=1)
print("pay rowinsert rowswap cellswap")
