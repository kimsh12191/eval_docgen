"""Cell-level edits on the printed account and VAT tables (PDF point coordinates)."""
from bisect import bisect_right
from copy import copy
import re

ACCOUNT = "미지급계좌_목록"
# The original PDF prints vertical lines just inside the horizontal strokes.
ACCOUNT_LINES = [(484.923, 507.3), (507.601, 529.978), (530.278, 552.655)]
VAT_X = [58.049, 122.094, 189.018, 263.858, 349.852, 435.966, 536.232]
VAT_Y = [367.398, 397.845, 428.411, 458.858, 489.425, 519.991, 550.438, 580.885, 611.331]
VAT_COLUMNS = ["부터", "까지", "계", "과세분", "면세분", "납부할 세액"]
LINE = re.compile(r"M([\d.]+) ([\d.]+)L([\d.]+) ([\d.]+)")


def account_edits(kind, rows):
    fields = {
        "split": ("상속인 확인",),
        "merge": ("상품명", "계좌번호"),
        "move": ("계좌번호", "상품명"),
    }
    return [{"kind": kind, "row": row, "columns": fields[kind]} for row in rows]


def resize_edits(axis, adjustments):
    edges = VAT_X if axis == "column" else VAT_Y
    # The outer frame stays fixed. Its last track absorbs the net change.
    deltas = dict(adjustments)
    deltas[len(edges)-1] = -sum(deltas.values())
    edits = []
    for index, delta in deltas.items():
        original = edges[index] - edges[index-1]
        if delta:
            edits.append({"kind": axis+"_resize", "index": index,
                          "name": VAT_COLUMNS[index-1] if axis=="column" else f"명세 {index}행",
                          "role": "selected" if index in dict(adjustments) else "compensation",
                          "before_pt": round(original,3), "after_pt": round(original+delta,3),
                          "delta_pt": delta})
    return edits


def apply_account(doc, page, edit, shift):
    row = edit["row"]
    kind = edit["kind"]
    top, bottom = ACCOUNT_LINES[row-1]
    x = 431.575 if kind == "split" else 150.945
    edge = page.svg.find("path", d=f"M{x} {bottom}L{x} {top}")
    assert edge is not None, (row, kind)
    if kind == "merge":
        edge.decompose()
    elif kind == "split":
        # Split the handwriting and seal areas where the printed prompt leaves a gap.
        separator = copy(edge)
        separator["d"] = f"M499 {bottom}L499 {top}"
        page.svg.append(separator)
    elif kind == "move":
        # Reorder two differently sized physical cells within this one detail row.
        product_width = 150.945 - 68.74
        account_width = 267.874 - 150.945
        new_edge = 68.74 + account_width
        edge["d"] = f"M{new_edge:.3f} {bottom}L{new_edge:.3f} {top}"
        for name, dx in [("상품명",account_width),("계좌번호",-product_width)]:
            field = page.select_one(f'[data-field="{ACCOUNT}.{row-1}.{name}"]')
            assert field is not None
            shift(field.find_parent(class_="ov"), dx, 0)
    else:
        raise ValueError(kind)


def add_tax_periods(doc, page):
    # Same completed specimen on both sides of each resize comparison.
    periods = [
        ("2025.01.01","2025.06.30",236880000,200000000,36880000,14700000),
        ("2024.07.01","2024.12.31",218900000,190000000,28900000,12600000),
        ("2024.01.01","2024.06.30",210700000,185000000,25700000,11900000),
        ("2023.07.01","2023.12.31",198100000,173000000,25100000,10300000),
        ("2023.01.01","2023.06.30",184500000,161000000,23500000,9800000),
        ("2022.07.01","2022.12.31",169200000,149000000,20200000,8400000),
    ]
    for row, values in enumerate(periods):
        for col, value in enumerate(values):
            if row==0 and col<3:
                continue
            left = VAT_X[col]+4
            top = (VAT_Y[row]+VAT_Y[row+1])/2-4
            tag = doc.new_tag("span",attrs={"class":"printed",
                "style":f"left:{left/.75:.4f}px;top:{top/.75:.4f}px;font-size:10.667px;color:#14284b"})
            tag.string = f"{value:,}원" if isinstance(value,int) else value
            page.append(tag)


def resize_tax(page, edits, coordinate, shift):
    old_x, old_y = VAT_X, VAT_Y
    def changed(edges, kind):
        deltas = {e["index"]:e["delta_pt"] for e in edits if e["kind"]==kind}
        result = [edges[0]]
        for n in range(1,len(edges)):
            result.append(edges[n]+sum(deltas.get(i,0) for i in range(1,n+1)))
        assert result[-1]==edges[-1] and all(b-a>15 for a,b in zip(result,result[1:]))
        return result

    new_x = changed(old_x,"column_resize")
    new_y = changed(old_y,"row_resize")

    def snap(value, old, new):
        # Horizontal strokes overhang vertical centers by a fraction of a point.
        idx = min(range(len(old)),key=lambda i:abs(old[i]-value))
        return value+new[idx]-old[idx] if abs(old[idx]-value)<1 else value

    for path in page.svg.select("path"):
        line = LINE.fullmatch(path["d"])
        if not line:
            continue
        x,y,x2,y2 = map(float,line.groups())
        if 304.7<=min(y,y2) and max(y,y2)<=old_y[-1]+.01:
            path["d"] = (f"M{snap(x,old_x,new_x):.3f} {snap(y,old_y,new_y):.3f}"
                         f"L{snap(x2,old_x,new_x):.3f} {snap(y2,old_y,new_y):.3f}")

    for tag in page.select(".printed,.entry"):
        x,y = coordinate(tag,"left"),coordinate(tag,"top")
        if not old_x[0]<=x<old_x[-1] or not 304.7<=y<old_y[-1]:
            continue
        col = bisect_right(old_x,x)-1
        dx = new_x[col]-old_x[col]
        if y<old_y[0]:
            # Recenter each printed header in its original span.
            span = (col,col+1)
            if y<334.075 and col<5:
                span = (0,2) if col<2 else (2,5)
            lo,hi=span
            dx=(new_x[lo]+new_x[hi]-old_x[lo]-old_x[hi])/2
            dy=0
        else:
            row=bisect_right(old_y,y)-1
            dy=(new_y[row]+new_y[row+1]-old_y[row]-old_y[row+1])/2
        shift(tag,dx,dy)
