"""v8 가변 표: 행이 늘어나는 카드 이용대금명세서(docgen 템플릿)와 열이 늘어나는 연도별 실적표.

    python expA/tools/variable_v8.py --docgen /home/user/kimsh12191/document_gen

정상 생성기와 일부러 넣은 버그를 같은 입력 데이터로 렌더해 expA/data_v8/<table>/<case>.html 과
manifest.json(입력 데이터에서 나오는 기대 추적값, 서식 규칙)을 만든다. 모든 값은 칸마다 다른 ASCII 추적값이라
최종 그림에서 OCR 로 "어느 건·어느 열의 값이 몇 번, 어디에" 보이는지 확인할 수 있다.
"""
from __future__ import annotations

import argparse
import copy
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data_v8"
ROW_COLS = "ABCDEFGH"   # date, merchant, amount, months, seq, principal, fee, after
ROW_KEYS = ["date", "merchant", "amount", "months", "seq", "principal", "fee", "after"]
ITEMS = ["매출액", "영업이익", "당기순이익", "자산총계", "부채총계", "자본총계"]


def paginate_js(docgen, header_repeat=True):
    """렌더 때 검사 스크립트 앞에서 실행할 쪽 나눔 (CSP 때문에 HTML 에 직접 넣지 않는다)."""
    js = (docgen / "docgen" / "paginate.js").read_text(encoding="utf-8")
    if not header_repeat:   # 버그: 다음 쪽에 표 머리글을 반복하지 않음
        js = js.replace("const headerRows = table => {", "const headerRows = table => { return [];", 1)
    return f"({js})();\n"


# ---------- 행: 카드 이용대금명세서 ----------
def card_data(n, sum_tokens=("T1", "T2", "T3")):
    d = {"company": "CO1", "statement_month": "SM1", "member": "MB1", "card_no": "CN1", "pay_date": "PD1",
         "pay_account": "PA1", "usage_period": "UP1",
         "summary": {k: f"S{i}" for i, k in enumerate(["total", "lump", "installment", "cash", "fee", "next_month", "limit"], 1)},
         "fee_rate": "FR1", "fee_per_100": [{"months": f"M{i}", "fee": f"F{i}"} for i in range(1, 4)],
         "rows": [{k: f"R{i:02d}{c}" for k, c in zip(ROW_KEYS, ROW_COLS)} for i in range(1, n + 1)],
         "sum": dict(zip(("amount", "principal", "fee"), sum_tokens))}
    return d


def render_card(docgen, data):
    sys.path.insert(0, str(docgen))
    from docgen.entities import make_profile
    from docgen.registry import load_all
    from docgen.render import render
    spec = copy.copy(load_all()["card_statement"])
    spec.generate = lambda p, rng: copy.deepcopy(data)
    html, _, _ = render(spec, make_profile(0), 0, sample_mark=False)
    return html


CONFIRM_SUM = ("T91A", "T92A", "T93A")   # 확인 세트: 굵은 2글자 T1-T3 이 OCR 에서 숫자로 읽혀 4글자로


def card_cases(docgen, n_fit, confirm=False, set2=False):
    cases = {}
    if set2:   # v8.1 둘째 확인 세트
        for n in (n_fit, 28, 47):
            cases[f"ok_n{n}"] = ("ok", n)
        cases["dupmid_n28"] = ("dupmid15", 28)
        cases["skip_n47"] = ("skip20", 47)
        cases["nopage_n28"] = ("nopage", 28)
        cases["nohead_n47"] = ("nohead", 47)
    elif not confirm:
        for n in (n_fit - 1, n_fit, n_fit + 1, 30, 40):
            cases[f"ok_n{n}"] = ("ok", n)
        cases["dup_n30"] = ("dup", 30)          # 마지막 건 대신 그 앞 건을 한 번 더 (둘째 쪽)
        cases["nopage_n30"] = ("nopage", 30)    # 쪽 나눔 없음 → 넘친 행이 잘림
        cases["nohead_n40"] = ("nohead", 40)                    # 다음 쪽에 머리글 반복 안 함
    else:   # v8 확인 세트 (수정 후, 새 건수·새 버그 위치)
        for n in (n_fit, 35, 55):
            cases[f"ok_n{n}"] = ("ok", n)
        cases["dupmid_n35"] = ("dupmid", 35)    # 10번째 건 자리에 9번째 건이 한 번 더 (첫 쪽 중간)
        cases["skip_n35"] = ("skip", 35)        # 31번째 건이 통째로 빠짐 (중복 없음)
        cases["nopage_n35"] = ("nopage", 35)
        cases["nohead_n55"] = ("nohead", 55)
    out = {}
    for name, (bug, n) in cases.items():
        data = card_data(n, CONFIRM_SUM) if (confirm or set2) else card_data(n)
        shown = copy.deepcopy(data)
        if bug == "dup":
            shown["rows"][-1] = {k: v for k, v in shown["rows"][-2].items()}
        if bug == "dupmid":
            shown["rows"][9] = {k: v for k, v in shown["rows"][8].items()}
        if bug == "skip":
            del shown["rows"][30]
        if bug == "dupmid15":
            shown["rows"][14] = {k: v for k, v in shown["rows"][13].items()}
        if bug == "skip20":
            del shown["rows"][19]
        html = render_card(docgen, shown)
        expected = [v for r in data["rows"] for v in r.values()] + list(data["sum"].values())
        out[name] = {"html": html, "bug": bug, "n": n, "expected_tokens": expected,
                     "paginate": bug != "nopage", "header_repeat": bug != "nohead"}
    return out


# ---------- 열: 연도별 실적표 ----------
def yearly_html(head, k, bug=None):
    years = [f"YR{j}" for j in range(1, k + 1)]
    parent = k if bug != "wrongparent" else k - 1
    hdr1 = (f'<tr><th rowspan="2">구 분</th><th colspan="{parent}">연도별 실적 (단위: 백만원)</th>'
            f'<th rowspan="2">비 고</th>' + ('<th rowspan="2" class="c">' + years[-1] + '</th>' if bug == "wrongparent" else "") + "</tr>")
    shown_years = years if bug != "wrongparent" else years[:-1]
    if bug == "swaphead":   # 버그: 두 연도 머리글이 뒤바뀜 (값은 제자리)
        shown_years = years[:]
        shown_years[1], shown_years[2] = shown_years[2], shown_years[1]
    hdr2 = "<tr>" + "".join(f'<th class="c">{y}</th>' for y in shown_years) + "</tr>"
    body = []
    for i, item in enumerate(ITEMS, 1):
        vals = [f"I{i}Y{j}" for j in range(1, k + 1)]
        if bug == "shift":   # 버그: 값이 한 칸 오른쪽으로 밀림 (첫 연도 빈칸, 마지막 연도 값 유실)
            vals = [""] + vals[:-1]
        cells = "".join(f'<td class="num"><span class="fv" data-field="y.{i}.{j}">{v}</span></td>'
                        for j, v in enumerate(vals, 1))
        if bug == "wrongparent":   # 마지막 연도 값은 비고 뒤 칸에
            cells = "".join(f'<td class="num"><span class="fv" data-field="y.{i}.{j}">{v}</span></td>'
                            for j, v in enumerate(vals[:-1], 1))
            note = f'<td class="c"><span class="fv" data-field="note.{i}">NB{i}</span></td>'
            last = f'<td class="num"><span class="fv" data-field="y.{i}.{k}">{vals[-1]}</span></td>'
            body.append(f"<tr><th>{item}</th>{cells}{note}{last}</tr>")
            continue
        body.append(f'<tr><th>{item}</th>{cells}<td class="c"><span class="fv" data-field="note.{i}">NB{i}</span></td></tr>')
    clip = bug == "clipright"
    colgroup = ('<colgroup><col style="width:120px">' + "".join('<col style="width:150px">' for _ in years)
                + '<col style="width:90px"></colgroup>') if clip else ""
    table = (f'<div style="{"overflow:hidden;width:100%" if clip else ""}"><table class="yr" style="{"table-layout:fixed;width:960px;max-width:none" if clip else ""}">'
             f"{colgroup}{hdr1}{hdr2}{''.join(body)}</table></div>")
    page = f"""<div class="page a4">
<h1 class="title">주요 재무실적 확인서</h1>
<table class="kv"><tr><th>회 사 명</th><td><span class="fv" data-field="company">CO1</span></td><th>사업자번호</th><td><span class="fv" data-field="biz_no">BN1</span></td></tr></table>
<h3 class="sec">연도별 주요 재무실적</h3>
{table}
<p class="note">※ 위 실적은 외부감사를 받은 재무제표를 기준으로 작성하였습니다.</p>
<div class="right mt">발급일 <span class="fv" data-field="issue_date">ID1</span></div>
</div>"""
    return f"<!doctype html><html lang=\"ko\">{head}<body>{page}</body></html>"


def yearly_cases(head, docgen, confirm=False, set2=False):
    cases = {"ok_k2": (2, None), "ok_k3": (3, None), "ok_k5": (5, None),
             "shift_k3": (3, "shift"), "wrongparent_k3": (3, "wrongparent"), "clipright_k5": (5, "clipright")}
    if set2:
        cases = {"ok_k2": (2, None), "ok_k3": (3, None), "shift_k5": (5, "shift"), "wrongparent_k5": (5, "wrongparent"),
                 "swaphead_k3": (3, "swaphead"), "clipright_k6": (6, "clipright")}
    elif confirm:
        cases = {"ok_k2": (2, None), "ok_k4": (4, None), "shift_k4": (4, "shift"), "wrongparent_k4": (4, "wrongparent"),
                 "swaphead_k4": (4, "swaphead"), "clipright_k6": (6, "clipright")}
    out = {}
    for name, (k, bug) in cases.items():
        html = yearly_html(head, k, bug)
        expected = [f"I{i}Y{j}" for i in range(1, len(ITEMS) + 1) for j in range(1, k + 1)] + \
                   [f"YR{j}" for j in range(1, k + 1)] + [f"NB{i}" for i in range(1, len(ITEMS) + 1)]
        out[name] = {"html": html, "bug": bug or "ok", "k": k, "expected_tokens": expected,
                     "paginate": True, "header_repeat": True}
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--docgen", type=Path, required=True)
    ap.add_argument("--n-fit", type=int, default=None, help="첫 쪽에 들어가는 최대 행 수 (없으면 기본 렌더 행 수)")
    ap.add_argument("--calib", action="store_true", help="OCR 보정용 렌더만 (calib/: 카드 15건, 연도 4개)")
    ap.add_argument("--confirm", action="store_true", help="v8 확인 세트 (card_c/, yearly_c/)")
    ap.add_argument("--confirm2", action="store_true", help="v8.1 둘째 확인 세트 (card_c2/, yearly_c2/)")
    a = ap.parse_args()
    if a.calib:
        d = OUT / "calib"
        d.mkdir(parents=True, exist_ok=True)
        head = re.search(r"<head>.*?</head>", render_card(a.docgen, card_data(1)), re.S)[0]
        (d / "card_n15.html").write_text(render_card(a.docgen, card_data(15)), encoding="utf-8")
        (d / "yearly_k4.html").write_text(yearly_html(head, 4), encoding="utf-8")
        man = {"cases": {"card_n15": {"paginate": True, "header_repeat": True,
                                      "expected_tokens": [v for r in card_data(15)["rows"] for v in r.values()] + ["T1", "T2", "T3"]},
                         "yearly_k4": {"paginate": True, "header_repeat": True,
                                       "expected_tokens": [f"I{i}Y{j}" for i in range(1, 7) for j in range(1, 5)]
                                       + [f"YR{j}" for j in range(1, 5)] + [f"NB{i}" for i in range(1, 7)]}}}
        (d / "manifest.json").write_text(json.dumps(man, indent=1), encoding="utf-8")
        return
    n_fit = a.n_fit or 12
    card = card_cases(a.docgen, n_fit, a.confirm, a.confirm2)
    head = re.search(r"<head>.*?</head>", render_card(a.docgen, card_data(1)), re.S)[0]
    yearly = yearly_cases(head, a.docgen, a.confirm, a.confirm2)
    spec = {
        "card": {"reference": f"ok_n{n_fit}", "region": "rows", "rows": "repeat (입력 건수만큼)", "cols": "고정 8열",
                 "item_id": "R<건 번호 2자리><열 문자 A-H>", "sum_row": "마지막 건 아래 한 번 (T1-T3)",
                 "page": "다음 쪽 연속 허용, 머리글 반복 필수", "basis": "docgen 서식 정의(lists rows, paginate.js 머리글 반복)"},
        "yearly": {"reference": "ok_k2", "region": "years", "rows": "고정 6항목", "cols": "연도 열 repeat, 상위 머리글 '연도별 실적' 아래",
                   "item_id": "I<항목><Y 연도>", "page": "가로 확장은 쪽 너비 안에서, 잘림 금지",
                   "basis": "이 실험에서 정한 서식 규칙 (공식 근거 없음, 기록용)"},
    }
    sfx = "_c2" if a.confirm2 else ("_c" if a.confirm else "")
    for name, cases in (("card", card), ("yearly", yearly)):
        d = OUT / (name + sfx)
        d.mkdir(parents=True, exist_ok=True)
        man = {"spec": spec[name], "cases": {}}
        for case, v in cases.items():
            (d / f"{case}.html").write_text(v.pop("html"), encoding="utf-8")
            man["cases"][case] = v
        (d / "manifest.json").write_text(json.dumps(man, ensure_ascii=False, indent=1), encoding="utf-8")
        print(name, list(cases))


if __name__ == "__main__":
    main()
