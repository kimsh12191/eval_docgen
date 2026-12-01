from pathlib import Path
import argparse
import base64
import subprocess
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright
from docx import Document
from docx.oxml.ns import qn
from docx.shared import Pt

parser = argparse.ArgumentParser(
    description="Export the Korean manuscript as PDF and Word."
)
parser.add_argument("output_dir", type=Path)
args = parser.parse_args()
root = Path(__file__).resolve().parent
dest = args.output_dir.resolve()
dest.mkdir(parents=True, exist_ok=True)
subprocess.run(
    [
        "pandoc",
        "manuscript.md",
        "--resource-path=.",
        "-o",
        str(dest / "document-metrics-ko.docx"),
    ],
    cwd=root,
    check=True,
)
doc = Document(dest / "document-metrics-ko.docx")
for style in doc.styles:
    if hasattr(style, "font"):
        style.font.name = "맑은 고딕"
        style._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), "맑은 고딕")
doc.save(dest / "document-metrics-ko.docx")
body = subprocess.check_output(
    ["pandoc", "-f", "markdown", "-t", "html5", "--mathml", "manuscript.md"], cwd=root
).decode()
soup = BeautifulSoup(body, "html.parser")
for im in soup.find_all("img"):
    im["src"] = (
        "data:image/png;base64,"
        + base64.b64encode((root / im["src"]).read_bytes()).decode()
    )
style = """@page{size:A4;margin:17mm 19mm 19mm}*{box-sizing:border-box}body{font-family:'Noto Serif CJK KR',serif;color:#17232c;font-size:10pt;line-height:1.66;word-break:keep-all;overflow-wrap:anywhere;margin:0}h1,h2,h3,th,figcaption{font-family:'Noto Sans CJK KR',sans-serif}h1{font-size:23pt;line-height:1.33;color:#163e48;letter-spacing:-.6pt;margin:0 0 9pt}h2{font-size:14pt;margin:17pt 0 5pt;color:#19444d}h3{font-size:11pt;margin:10pt 0 4pt}h1,h2,h3{break-after:avoid}p{margin:5pt 0 7pt}table{border-collapse:collapse;width:100%;margin:9pt 0;font-size:8.5pt;line-height:1.5}tr,figure{break-inside:avoid}td,th{padding:4pt 5pt;border-bottom:.5pt solid #c3cecf;vertical-align:top}th{background:#edf3f3;text-align:left;border-top:1.2pt solid #27636e}img{width:100%}figure{margin:9pt 0}figcaption{font-size:8pt;color:#4d6164}a{color:#155b6a}li{margin:3pt 0}strong{font-weight:700}"""
with sync_playwright() as pw:
    b = pw.chromium.launch(
        executable_path="/usr/bin/chromium",
        args=["--no-sandbox", "--disable-background-networking"],
    )
    p = b.new_page()
    p.set_content(
        '<html lang="ko"><meta charset="utf-8"><style>'
        + style
        + "</style>"
        + str(soup)
        + "</html>"
    )
    p.evaluate("document.fonts.ready")
    p.pdf(
        path=dest / "document-metrics-ko.pdf",
        format="A4",
        prefer_css_page_size=True,
        print_background=True,
        display_header_footer=True,
        header_template="<span></span>",
        footer_template='<div style="font-size:8px;color:#555;text-align:center;width:100%"><span class="pageNumber"></span> / <span class="totalPages"></span></div>',
    )
    b.close()
