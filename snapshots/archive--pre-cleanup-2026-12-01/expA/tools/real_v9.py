"""v9 실물 서식 예시 그림 만들기 (docs/expA_v9_design.md).

    python expA/tools/real_v9.py --docgen /home/user/kimsh12191/document_gen --chromium <chrome>

- 하나은행: docgen 이 원본 PDF 를 배경으로 깔고 값을 채운 렌더 (실물 서식 + 실제 같은 값). 첫 쪽만.
- 정부: 공식 PDF 첫 쪽 그대로 (빈 서식).
출력 expA/data_v9/<form>/example_x1.png (폭 794), example_x2.png (폭 1588), meta.json
"""
from __future__ import annotations

import argparse
import base64
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data_v9"
HANA = {"hana_remittance": "hf199", "hana_safebox": "hf025", "hana_pension": "hf178"}
GOV = {"gov_withholding": "gov_withholding", "gov_building": "gov_building_general", "gov_tax_cert": "gov_national_tax"}


def hana_html(docgen, form_id):
    sys.path.insert(0, str(docgen))
    from docgen.entities import make_profile
    from docgen.realform import serve
    from docgen.registry import load_all
    from docgen.render import render
    html, fields, data = render(load_all()[form_id], make_profile(3), 3, sample_mark=False)

    def inline(m):
        hit = serve(m[0])
        if hit is None:
            return m[0]
        return f"data:{hit[1]};base64,{base64.b64encode(hit[0]).decode()}"
    html = re.sub(r"https://docgen\.local/[^'\")\s]+", inline, html)
    # 첫 쪽만 남긴다
    html = re.sub(r"(<(div|section) class=\"page[^\"]*\"[^>]*>)", r"\1", html)
    values = [{"key": f["key"], "label": f.get("label"), "value": f.get("value")} for f in fields
              if f.get("value") not in (None, "") and not f.get("group_only")]
    return html, values


def shot(exe, html_text, out_png, scale):
    with tempfile.TemporaryDirectory(dir=Path.cwd()) as d:
        p = Path(d) / "x.html"
        css = "<style>.page ~ .page{display:none !important} body{margin:0}</style>"
        p.write_text(html_text.replace("</head>", css + "</head>", 1), encoding="utf-8")
        png = Path(d) / "s.png"
        subprocess.run([str(exe), "--headless", "--no-sandbox", "--disable-gpu", "--hide-scrollbars",
                        "--no-proxy-server", f"--force-device-scale-factor={scale}", f"--user-data-dir={Path(d) / 'u'}",
                        "--window-size=794,1123", f"--screenshot={png}", p.resolve().as_uri()],
                       capture_output=True, timeout=90, check=True)
        Image.open(png).convert("RGB").save(out_png)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--docgen", type=Path, required=True)
    ap.add_argument("--chromium", type=Path, required=True)
    a = ap.parse_args()
    for name, fid in HANA.items():
        d = OUT / name
        d.mkdir(parents=True, exist_ok=True)
        html, values = hana_html(a.docgen, fid)
        for s in (1, 2):
            shot(a.chromium, html, d / f"example_x{s}.png", s)
        (d / "meta.json").write_text(json.dumps({"source": f"docgen {fid} (하나은행 원본 PDF 배경 + 채운 값)", "kind": "hana_filled",
                                                 "filled_values": values}, ensure_ascii=False, indent=1), encoding="utf-8")
        print(name, len(values))
    for name, fid in GOV.items():
        d = OUT / name
        d.mkdir(parents=True, exist_ok=True)
        pdf = a.docgen / "docgen" / "forms" / "official_sources" / f"{fid}.pdf"
        for s, w in ((1, 794), (2, 1588)):
            with tempfile.TemporaryDirectory() as t:
                subprocess.run(["pdftoppm", "-f", "1", "-l", "1", "-png", "-scale-to-x", str(w), "-scale-to-y", "-1",
                                str(pdf), f"{t}/p"], check=True)
                Image.open(next(Path(t).glob("p*.png"))).convert("RGB").save(d / f"example_x{s}.png")
        (d / "meta.json").write_text(json.dumps({"source": f"공식 PDF {pdf.name} 첫 쪽 (빈 서식)", "kind": "gov_blank"},
                                                ensure_ascii=False, indent=1), encoding="utf-8")
        print(name, "blank")


if __name__ == "__main__":
    main()
