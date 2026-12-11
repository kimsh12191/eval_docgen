"""Render fixtures derived from the repository's synthetic HTML forms."""
from pathlib import Path
from copy import deepcopy
from html import escape
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parent
DATA = ROOT.parent
M1 = DATA / "m1_controlled_v41"
M2 = DATA / "m2_controlled"
U2 = DATA / "paired/u2"
# Section selectors retain the source tables, colspans, rowspans and repeated labels.
FORMS = {
    "emp": ("재직증명서", "비격자 키·값", ["증명 대상", "재직 사항", "용도 및 제출처"], [0, 1, 2], "employee.name", "윤가람", "성명", "이름"),
    "ovs": ("외화송금신청서", "이중언어·송수취인", ["신청인(송금인)", "수취인", "수취은행"], [0, 1, 2], "remitter.phone", "010-0000-5721", "성명", "이름"),
    "pay": ("급여명세서", "다단 지급·공제", ["근로자 정보", "급여 세부 내역", "근태 내역"], [0, 1, 2], "employee.name", "윤가람", "성　명", "이　름"),
    "F01": ("근저당권설정계약서", "병합셀·중복 역할 라벨", ["계약 당사자", "담보물건 명세", "담보 조건"], [1, 3, 2], "mortgagor.name", "윤가람", "성　명", "이　름"),
    "F02": ("집합건축물대장 전유부", "다중 페이지·반복 명세", ["전유부분", "공용부분", "건물 식별 정보"], [2, 3, 0], "exclusive.0.area", "102.75", "용도", "쓰임"),
    "F04": ("가족관계증명서", "가족 단위 반복 행", ["본인", "가족사항"], [1, 2]),
    "F05": ("건강보험 자격득실확인서", "기간·빈 행", ["가입자", "자격득실 내역"], [0, 1]),
    "F14": ("부가가치세 과세표준증명", "기간·금액·다단 머리글", [], []),
}
PRIMARY = list(FORMS)[:5]
RECORD = ["F02", "F04", "F05", "pay", "F14"]
CSS = """
*{box-sizing:border-box}html,body{margin:0;background:white;color:#18222c;font:15px 'Malgun Gothic',sans-serif}
main{position:relative;background:white;width:1000px;height:1590px;overflow:hidden}
h1{position:absolute;left:56px;top:22px;margin:0;font-size:30px;letter-spacing:2px}
article{position:absolute;width:888px}h2{background:#e8edf0;border-top:2px solid #344852;padding:7px 10px;margin:0;font-size:18px}
table{width:100%;border-collapse:collapse;table-layout:fixed}
td,th{border:1px solid #626d74;padding:5px 6px;height:34px;overflow-wrap:anywhere}th{background:#f5f6f6}
dt{font-weight:bold;text-align:center}dl{display:grid;grid-template-columns:190px 1fr;row-gap:8px}
.en{display:block;font-size:11px}.c{text-align:center}.right{text-align:right}
footer{position:absolute;bottom:24px;right:56px;font-size:12px}section.letter-part h2{display:none}
"""
def origin(f):
    if f in ("emp", "pay", "ovs"):
        return U2 / f / "I.html"
    if f == "F14":
        return M2 / "review/html/F14L.html"
    return M1 / f"review/html/{f}.html"

def soup(text):
    return BeautifulSoup(text, "html.parser")

def original_layout(f):
    doc = soup(origin(f).read_text(encoding="utf-8"))
    nodes = doc.select("section.letter-part" if f=="emp" else "table")
    for i,index in enumerate(FORMS[f][3]):
        nodes[index]["id"] = f"r{i}"
    # Capture all content if fallback font metrics extend the original paper.
    style = doc.new_tag("style")
    style.string = ".page.a4{height:auto;min-height:1123px}.page.a4_landscape{height:auto;min-height:794px}"
    doc.head.append(style)
    return doc

def baseline(f):
    raw = origin(f).read_text(encoding="utf-8")
    # The VAT specimen already has spare printed rows in a fixed-coordinate grid.
    if f == "F14":
        doc = soup(raw)
        doc.select_one('[data-field="official.rrn"]').string = "900210-1******"
        return doc
    title, _, names, indices = FORMS[f][:4]
    nodes = soup(raw).select("section.letter-part" if f == "emp" else "table")
    doc = soup(f'<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>{title}</title><style>{CSS}</style></head><body></body></html>')
    pages = 2 if f == "F02" else 1
    for p in range(pages):
        main = doc.new_tag("main")
        doc.body.append(main)
        main.append(soup(f'<h1>{title}</h1><footer>{p+1} / {pages}</footer>'))
    blocks = [(name, nodes[i]) for name, i in zip(names, indices)]
    if f == "F02":
        blocks.append(("공동주택가격", nodes[5]))
    for i, (name, node) in enumerate(blocks):
        block = doc.new_tag("article", id=f"r{i}")
        top = [110, 700, 1180, 110][i]
        block["style"] = f"left:56px;top:{top}px"
        if f == "ovs":
            # Parallel sender/recipient columns, with free space below each.
            block["style"] = f"width:550px;left:{[40,640,640][i]}px;top:{[110,610,1020][i]}px"
            doc.main["style"] = "width:1230px;height:1460px"
        doc.select("main")[int(i == 3)].append(block)
        block.append(soup(f"<h2>{escape(name)}</h2>"))
        block.append(node)
    for t in doc.select('[data-field="self.rrn"]'):
        t.string = "900210-1******"
    return doc

# Target row and a new, valid row. One column is deliberately given an incompatible value.
RECORDS = {
    "F02": ("#r3", 2, ["2026.01.01","375,000,000"], 1, "2026.01.01", "공동주택가격(원)에 날짜"),
    "F04": ("#r1", 1, ["자녀","윤가람","2016년 03월 12일","160312-4******","여","密陽"], 2, "여", "출생연월일에 성별"),
    "F05": ("#r1", 2, ["4","직장가입자","가람상사","2020.04.09","2020.05.07"], 3, "직장가입자", "자격취득일에 가입자 구분"),
    "pay": ("#r1", 3, ["통신비","0"], 1, "식대", "지급 금액(원)에 항목명"),
}

def mutate_record(doc, f, new):
    if f == "F14":
        # The second row consists of printed spans. Use the two spare rows beneath six records.
        row = [x for x in doc.select(".printed") if "top:545.5040px" in x.get("style", "")]
        assert len(row) == 6
        if new:
            for cell, value in zip(row, ["2022.01.01","2022.06.30","160,000,000원","140,000,000원","20,000,000원","8,000,000원"]):
                cell = deepcopy(cell)
                cell["style"] = cell["style"].replace("545.5040px","748.9610px")
                cell.string = value
                doc.select_one(".page").append(cell)
            row = [x for x in doc.select(".printed") if "748.9610px" in x.get("style","")]
        old = row[2].text
        row[2].string = row[0].text
        return "매출과세표준", f"매출 합계에 과세기간 시작일 {row[0].text} 기입 (정상 금액 {old})", 1
    selector, idx, values, bad, value, rule = RECORDS[f]
    section = doc.select_one(selector)
    rows = section.select("tr")
    cells = rows[idx].select("td")
    if new:
        if f == "F05":
            cells = rows[4].select("td")
        elif f == "pay":
            cells = rows[9].select("td")[:2]
        else:
            cells = section.select_one("tr.reserve").select("td")
        for cell, v in zip(cells, values):
            cell.string = v
    prev = cells[bad].get_text(strip=True)
    cells[bad].string = value
    return section.h2.text, f"{rule} 기입 ({prev} → {value})", 2 if f == "F02" else 1

def reserve(doc, f):
    if f not in ("F04","F02"):
        return
    selector, idx, values, *_ = RECORDS[f]
    row = doc.select_one(selector).select("tr")[idx]
    blank = soup('<tr class="reserve">' + '<td></td>' * len(values) + '</tr>').tr
    if f == "F02":
        row.parent.select("tr")[-1].insert_before(blank)
    else:
        row.parent.append(blank)



