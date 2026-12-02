"""Exploratory page-boundary and column-shift control on a synthetic ledger."""

import io, json
from PIL import Image
from playwright.sync_api import sync_playwright
from external import ocr
from fidelity_current import score


def ledger(n, k, change):
    expected = [
        (f"{i + 1}행 {2024 + j}년", str(2400 + 20 * i + j))
        for i in range(n)
        for j in range(k)
    ]
    pages = []
    for start in range(0, n, 12):
        headers = (
            "<tr><th>거래</th>"
            + "".join(f"<th>{2024 + j}년</th>" for j in range(k))
            + "</tr>"
        )
        body = ""
        for i in range(start, min(start + 12, n)):
            ix = i - 1 if change == "duplicate" and i == 12 else i
            values = [str(2400 + 20 * ix + j) for j in range(k)]
            if change == "column_swap":
                values[:2] = reversed(values[:2])
            body += (
                f"<tr><th>{ix + 1}</th>"
                + "".join(
                    f'<td data-row="{ix}" data-col="{j}">{v}</td>'
                    for j, v in enumerate(values)
                )
                + "</tr>"
            )
        pages.append("<section><table>" + headers + body + "</table></section>")
    return (
        "<style>section{height:620px}td,th{padding:4px 12px;border:1px solid #aaa}td{font:20px monospace}table{border-collapse:collapse}</style>"
        + "".join(pages),
        expected,
    )


def doc(pairs):
    return {
        "complete": True,
        "fields": [
            dict(
                section="",
                headers=[],
                label=k,
                value=v,
                state="filled" if v else "unreadable",
            )
            for k, v in pairs
        ],
    }


out = []
with sync_playwright() as p:
    b = p.chromium.launch(
        executable_path="/usr/bin/chromium",
        args=["--no-sandbox", "--disable-background-networking"],
    )
    pg = b.new_page(viewport={"width": 800, "height": 1500})
    for n, k, change in [
        (11, 2, "ok"),
        (12, 2, "ok"),
        (13, 2, "ok"),
        (13, 3, "ok"),
        (13, 3, "duplicate"),
        (13, 3, "column_swap"),
    ]:
        body, expected = ledger(n, k, change)
        pg.set_content(body)
        im = Image.open(io.BytesIO(pg.screenshot())).convert("RGB")
        cells = pg.locator("td").evaluate_all(
            """xs=>xs.map(x=>{const r=x.getBoundingClientRect();return [+x.dataset.row,+x.dataset.col,r.left,r.top,r.right,r.bottom]})"""
        )
        vals = ocr(
            [
                im.crop(tuple(round(x) for x in r[2:])).crop(
                    (2, 2, round(r[4] - r[2]) - 2, round(r[5] - r[3]) - 2)
                )
                for r in cells
            ]
        )
        cand = doc([(f"{r[0] + 1}행 {2024 + r[1]}년", v) for r, v in zip(cells, vals)])
        z = score(doc(expected), cand)
        out.append(
            dict(
                n=n,
                k=k,
                change=change,
                pages=pg.locator("section").count(),
                fp=z["confirmed_field_fraction"],
                relation=z["relation_counts"],
            )
        )
    b.close()
print(json.dumps(out, indent=1))
