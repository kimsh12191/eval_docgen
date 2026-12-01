"""Build u2 control set (docs/u2_design.md §3). Output experiments/u2/forms/<form>/<variant>.html + truth_values.json
    python experiments/u2/build_controls.py
"""
import copy, json, random, re, sys
from pathlib import Path
from bs4 import BeautifulSoup
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).parent / "lib"))
from known_groups_v7 import CSS, add_css, reorder, slotdrop, add_col, kvsplit

OUT = Path(__file__).parent / "forms"
SRC = Path(__file__).parent / "sources"   # v7 source HTML, truth.json and generator templates (copied from expA/data)
FORMS = {"pay": "pay_stub", "ovs": "overseas_remittance_application", "emp": "employment_certificate"}

VALUES = {
 "pay": {"doc_title":"급여명세서","title_month":"2024년 5월분","company":"(주)한빛테크","pay_date":"2024.05.25",
  "employee.name":"김서연","employee.birth":"1991.08.14","employee.employee_no":"HB-20417","employee.department":"재무팀","employee.position":"대리",
  "payments.0.name":"기본급","payments.0.amount":"3,250,000","payments.1.name":"식대","payments.1.amount":"200,000","payments.2.name":"연장근로수당","payments.2.amount":"412,500",
  "deductions.0.name":"국민연금","deductions.0.amount":"155,250","deductions.1.name":"건강보험","deductions.1.amount":"122,320","deductions.2.name":"장기요양보험",
  "deductions.2.amount":"15,840","deductions.3.name":"고용보험","deductions.3.amount":"31,050","deductions.4.name":"소득세","deductions.4.amount":"184,630",
  "deductions.5.name":"지방소득세","deductions.5.amount":"18,460","deductions.6.name":"노동조합비","deductions.6.amount":"20,000",
  "pay_total":"3,862,500","deduction_total":"547,550","net_pay":"3,314,950","work.days":"21","work.hours":"176","work.overtime_hours":"12",
  "work.night_hours":"4","work.holiday_hours":"0","work.hourly_wage":"15,550","work.family":"3",
  "calc_methods.0.item":"기본급","calc_methods.0.method":"월 소정근로 209시간 기준","calc_methods.0.amount":"3,250,000",
  "calc_methods.1.item":"식대","calc_methods.1.method":"월 정액 지급","calc_methods.1.amount":"200,000",
  "calc_methods.2.item":"연장근로수당","calc_methods.2.method":"통상시급×1.5×12시간","calc_methods.2.amount":"412,500",
  "calc_methods.3.item":"국민연금","calc_methods.3.method":"기준소득월액×4.5%","calc_methods.3.amount":"155,250",
  "calc_methods.4.item":"건강보험","calc_methods.4.method":"보수월액×3.545%","calc_methods.4.amount":"122,320",
  "calc_methods.5.item":"고용보험","calc_methods.5.method":"보수월액×0.9%","calc_methods.5.amount":"31,050",
  "calc_methods.6.item":"소득세","calc_methods.6.method":"간이세액표 적용","calc_methods.6.amount":"184,630"},
 "ovs": {"bank.name":"하나은행","remitter.name":"박지훈","remitter.name_en":"PARK JIHOON","remitter.rrn":"880512-1******","remitter.phone":"010-4821-7735",
  "remitter.address":"서울특별시 마포구 월드컵북로 412, 803호","remitter.company":"지훈무역(214-08-55120)","beneficiary.name":"EMILY CARTER",
  "beneficiary.address":"1450 Pine Street, Seattle, WA 98101","beneficiary.country":"UNITED STATES","beneficiary.relationship":"거래처",
  "beneficiary.swift":"BOFAUS3N","beneficiary.bank_name":"BANK OF AMERICA","beneficiary.bank_address":"100 N Tryon St, Charlotte, NC",
  "beneficiary.account_no":"4831 0927 6612","remittance.currency":"USD","remittance.amount":"12,500.00","remittance.purpose_code":"20150",
  "remittance.message":"INVOICE 2024-0318","remittance.documents":"송장 사본","date":"2024.06.03","signature":"박지훈",
  "bank_use.ref_no":"FX24060300187","bank_use.branch":"여의도지점","bank_use.rate":"1,372.40","bank_use.krw_amount":"17,155,000",
  "bank_use.fee":"10,000","bank_use.cable_fee":"8,000","bank_use.total":"17,173,000","bank_use.clerk":"이수민","bank_use.manager":"정우성"},
 "emp": {"company.name":"(주)미래로보틱스","company.address":"경기도 성남시 분당구 판교로 256","company.phone":"031-8017-4400","company.biz_no":"129-86-30417",
  "doc_no":"인사-2024-0571","employee.name":"최유나","employee.rrn":"930217-2******","employee.address":"서울특별시 송파구 올림픽로 35길 12",
  "employment.department":"로봇제어연구소","employment.position":"선임연구원","employment.period":"2019.03.04 ~ 현재","employment.duty":"제어 소프트웨어 개발",
  "purpose":"금융기관 제출용","submit_to":"하나은행","issue_date":"2024.06.10","company.ceo":"한정민"},
}

def fmt_variant(v):
    if re.fullmatch(r"[\d,]+(\.\d+)?", v) and "," in v: return v.replace(",", "")
    if re.fullmatch(r"\d{4}\.\d{2}\.\d{2}", v): return v.replace(".", "-")
    if re.fullmatch(r"\d{2,3}-\d{3,4}-\d{4}", v): return v.replace("-", "")
    return v

def long_variant(v, k):
    if re.fullmatch(r"[\d,]+(\.\d+)?", v): return "9,876,543,210" + (".00" if "." in v else "")
    if re.fullmatch(r"\d{4}\.\d{2}\.\d{2}", v): return v + " 오후 11:59"
    if re.search("[A-Z]", v) and not re.search("[가-힣]", v): return (v + " " + v + " INTERNATIONAL")[:60]
    if len(v) <= 4: return v + "외 2인 공동"
    return v + " (" + v + ") 추가기재"

def fill(s, vals):
    for e in s.select("[data-field]"):
        k = e["data-field"]
        if k in vals: e.string = vals[k]

def vals_of(s):
    return {e["data-field"]: e.get_text().strip() for e in s.select("[data-field]")}

def split_cell(s):
    for c in s.find_all(["td", "th"]):
        cs = int(c.get("colspan", 1) or 1)
        if cs >= 2 and not c.select("[data-field]") and c.get_text(strip=True):
            c["colspan"] = str(cs - 1) if cs > 2 else None
            if c["colspan"] is None: del c["colspan"]
            new = s.new_tag(c.name); c.insert_after(new); return c.get_text(strip=True)
    for c in s.find_all(["td"]):
        cs = int(c.get("colspan", 1) or 1)
        if cs >= 2:
            c["colspan"] = str(cs - 1) if cs > 2 else None
            if c["colspan"] is None: del c["colspan"]
            c.insert_after(s.new_tag("td")); return "value cell"
    return None

def shiftscale(s):
    for page in s.select(".page"):
        wrap = s.new_tag("div", style="transform:translate(22px,30px) scale(0.94);transform-origin:0 0;")
        for c in list(page.children): wrap.append(c.extract())
        page.append(wrap)

def build(short, form):
    d = OUT / short; d.mkdir(parents=True, exist_ok=True)
    base = BeautifulSoup((SRC / short / "I.html").read_text(encoding="utf-8"), "html.parser")
    fill(base, VALUES[short])
    keys = list(vals_of(base))
    info = {}
    def save(name, s, **kw):
        (d / f"{name}.html").write_text(str(s), encoding="utf-8"); info[name] = kw
    c = lambda: copy.copy(base)
    save("I", c(), change="reference instance"); save("copy", c(), change="identical")
    for name in ("restyle", "lightlines", "clip"):
        save(name, add_css(c(), CSS[name]), change="css " + name)
    s = c(); v = vals_of(s); fill(s, {k: fmt_variant(x) for k, x in v.items()})
    save("format", s, changed=[k for k in v if fmt_variant(v[k]) != v[k]])
    # swap: pairs of same "shape" (digits vs text), 30% of fields
    rng = random.Random(7); v = vals_of(base)
    num = [k for k in keys if re.fullmatch(r"[\d,.\-~ ]+", v[k])]; txt = [k for k in keys if k not in num and v[k]]
    pairs = []
    for pool in (num, txt):
        p = pool[:]; rng.shuffle(p)
        while len(p) >= 2 and len(pairs) * 2 < 0.3 * len(keys):
            a, b = p.pop(), p.pop()
            if v[a] != v[b]: pairs.append((a, b))
    s = c(); nv = dict(v)
    for a, b in pairs: nv[a], nv[b] = v[b], v[a]
    fill(s, nv); save("swap", s, swapped=pairs)
    s, removed = slotdrop(c(), keys, 0.3); save("slotdrop", s, removed=removed)
    s = c(); rng = random.Random(11); hid = rng.sample([k for k in keys if v[k]], 4)
    for k in hid: s.select_one(f'[data-field="{k}"]')["style"] = "visibility:hidden"
    save("hide", s, hidden=hid)
    s = c(); rng = random.Random(13); cand = [k for k in keys if v[k]]; rng.shuffle(cand); mis = []
    while len(mis) < 3:
        a, b = cand.pop(), cand.pop()
        if v[a] != v[b]: mis.append((a, b))
    for a, b in mis:
        ea, eb = s.select_one(f'[data-field="{a}"]'), s.select_one(f'[data-field="{b}"]'); ea["data-field"], eb["data-field"] = b, a
    save("mislabel", s, swapped_annotations=mis)
    if s.find("table"):
        save("addcol", add_col(c()), change="empty column on largest table")
        s = c(); what = split_cell(s); save("split", s, split=what)
    s = reorder(c()); save("reorder", s, change="blocks after title reversed")
    s = c(); shiftscale(s); save("shiftscale", s, change="translate(22,30) scale .94")
    for g in ("gen_opus", "gen_sonnet"):
        p = SRC / short / f"{g}.html"
        if p.exists():
            s = BeautifulSoup(p.read_text(encoding="utf-8"), "html.parser")
            tr = {x["tracer"]: k for k, x in json.loads((SRC / short / "truth.json").read_text(encoding="utf-8"))["keys"].items()}
            for e in s.select("[data-field]"):
                t = e.get_text().strip()
                if t in tr: e["data-field"] = tr[t]; e.string = VALUES[short].get(tr[t], v.get(tr[t], ""))
            save(g, s, change="real generator template t1, same values", fields=len(vals_of(s)))
    lv = {k: long_variant(x, k) if x else x for k, x in v.items()}
    for tpl in ("I", "clip"):
        s = BeautifulSoup((d / f"{tpl}.html").read_text(encoding="utf-8"), "html.parser"); fill(s, lv)
        save(f"stress_{tpl}", s, change=f"long values on template {tpl}")
    (d / "variants.json").write_text(json.dumps(info, ensure_ascii=False, indent=1), encoding="utf-8")
    return info

if __name__ == "__main__":
    for short, form in FORMS.items():
        info = build(short, form); print(short, list(info))
