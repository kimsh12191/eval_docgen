"""v8 가변 표 지표 V1–V5 (docs/expA_v8_design.md B2). 입력은 최종 쪽 그림(2배)과 렌더 검사 결과뿐.

    python expA/tools/variable_metrics_v8.py --calib        # OCR 보정 확인 (calib/ 만)
    python expA/tools/variable_metrics_v8.py --output expA/results_v8_variable.json
"""
from __future__ import annotations

import argparse
import json
import re
import statistics
from collections import Counter, defaultdict
from pathlib import Path

import cv2
import numpy as np
import pytesseract
from PIL import Image

import grid2d
import structure
from evaluate_v5 import robust
from layout_v5 import anchors, layout_distance
from variable_v8 import OUT

PAT = {"card": re.compile(r"^(R\d\d[A-H]|T[1-3]|T9[1-3]A)$"), "yearly": re.compile(r"^(I\dY\d|YR\d|NB\d)$")}
DIGIT_FIX = str.maketrans({"O": "0", "o": "0", "D": "0", "Q": "0", "I": "1", "l": "1", "|": "1", "i": "1",
                           "Z": "2", "S": "5", "B": "8", "G": "6"})


WHITELIST = {"card": "RT0123456789ABCDEFGH", "yearly": "IYRNB0123456789"}
PASSES = [(2, 11), (2, 6), (3, 11), (3, 6), (1, 11)]   # (확대 배율, tesseract psm) — 보정용 렌더에서 정함


def fix(word, kind):
    """추적값 꼴에 맞춰 글자 보정 (보정용 렌더에서만 정함)."""
    w = word.strip()
    if kind == "yearly" and re.fullmatch(r"1\dY\d", w):
        w = "I" + w[1:]
    return w if PAT[kind].match(w) else None


def clean(png, up):
    """표 괘선을 지운 흑백 그림 (괘선이 글자 인식을 방해함)."""
    g = cv2.imread(str(png), cv2.IMREAD_GRAYSCALE)
    g = cv2.resize(g, None, fx=up, fy=up, interpolation=cv2.INTER_CUBIC)
    b = (g < 170).astype(np.uint8) * 255
    for k in ((60 * up, 1), (1, 60 * up)):
        b = cv2.subtract(b, cv2.morphologyEx(b, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, k)))
    return Image.fromarray(255 - b)


def ocr(png, kind):
    """여러 번 읽고 자리마다 다수결 (v8.1). 글자 높이가 중앙값의 1.6배를 넘는 것은 버림 (한글 머리글 오인식).
    [(token, x0, y0, x1, y1)] 1배 좌표."""
    raw = []
    for up, psm in PASSES:
        s = 2 * up
        d = pytesseract.image_to_data(clean(png, up), config=f"--psm {psm} -c tessedit_char_whitelist={WHITELIST[kind]}",
                                      output_type=pytesseract.Output.DICT)
        for t, x, y, w, h in zip(d["text"], d["left"], d["top"], d["width"], d["height"]):
            tok = fix(t, kind)
            if tok:
                raw.append((tok, x / s, y / s, (x + w) / s, (y + h) / s))
    if not raw:
        return []
    hmed = statistics.median(r[4] - r[2] for r in raw)
    raw = [r for r in raw if r[4] - r[2] <= 1.6 * hmed]
    clusters = []
    for r in raw:
        cx, cy = (r[1] + r[3]) / 2, (r[2] + r[4]) / 2
        for c in clusters:
            if abs(c["cx"] - cx) < 12 and abs(c["cy"] - cy) < 6:
                c["votes"].append(r); break
        else:
            clusters.append({"cx": cx, "cy": cy, "votes": [r]})
    out = []
    for c in clusters:
        best = Counter(v[0] for v in c["votes"]).most_common(1)[0][0]
        out.append(next(v for v in c["votes"] if v[0] == best))
    return out


def pages(table, case, scale):
    img = OUT / table / "img"
    if scale == 1:   # v8.1: 구조도 OCR 과 같은 렌더(2배)에서 — 1배·2배 렌더는 행 높이 반올림이 달라 쪽 끝에서 13px 어긋남
        out = []
        for p in pages(table, case, 2):
            q = p.with_name(p.name.replace("_x2_", "_x2d_"))
            if not q.exists():
                im = Image.open(p)
                im.resize((im.width // 2, im.height // 2), Image.LANCZOS).save(q)
            out.append(q)
        return out
    return sorted(img.glob(f"{case}_x{scale}_p*.png"), key=lambda p: int(p.stem.rsplit("_p", 1)[1]))


def read_tokens(table, case, kind):
    return [(pi, *w) for pi, p in enumerate(pages(table, case, 2), 1) for w in ocr(p, kind)]


# ---------- V1 / V2 ----------
def v1(expected, toks):
    c = Counter(t[1] for t in toks)
    once = [e for e in expected if c[e] == 1]
    return {"score": len(once) / len(expected), "n": len(once), "d": len(expected),
            "missing": [e for e in expected if c[e] == 0], "duplicated": [e for e in expected if c[e] > 1],
            "unexpected": sorted(set(c) - set(expected))}


def v2_card(toks):
    c = Counter(t[1] for t in toks)
    once = [t for t in toks if c[t[1]] == 1 and t[1].startswith("R")]
    rows, cols = defaultdict(list), defaultdict(list)
    for pg, tok, x0, y0, x1, y1 in once:
        rows[(pg, tok[:3])].append((y0 + y1) / 2)
        cols[(pg, tok[3])].append((x0 + x1) / 2)   # 쪽마다 (이어진 표는 열 너비가 다시 정해진다)
    row_y = {k: statistics.median(v) for k, v in rows.items()}
    col_x = {k: statistics.median(v) for k, v in cols.items()}
    ok = bad = 0
    detail = []
    for pg, tok, x0, y0, x1, y1 in once:
        good_row = abs((y0 + y1) / 2 - row_y[(pg, tok[:3])]) <= 6
        cx = col_x[(pg, tok[3])]
        good_col = x0 - 4 <= cx <= x1 + 4 or abs((x0 + x1) / 2 - cx) <= 25
        # 같은 행 띠 안에서 다른 건 번호가 섞이면 소속 오류
        if good_row and good_col:
            ok += 1
        else:
            bad += 1; detail.append(tok)
    return {"score": ok / (ok + bad) if ok + bad else None, "n": ok, "d": ok + bad, "misplaced": detail}


def v2_yearly(toks):
    c = Counter(t[1] for t in toks)
    heads = {t[1]: ((t[2] + t[4]) / 2) for t in toks if t[1].startswith("YR") and c[t[1]] == 1}
    vals = [t for t in toks if t[1].startswith("I") and c[t[1]] == 1]
    rows = defaultdict(list)
    for t in vals:
        rows[t[1][:2]].append((t[3] + t[5]) / 2)
    row_y = {k: statistics.median(v) for k, v in rows.items()}
    ok = bad = 0
    detail = []
    for pg, tok, x0, y0, x1, y1 in vals:
        if not heads:
            bad += 1; detail.append(tok); continue
        near = min(heads, key=lambda h: abs(heads[h] - (x0 + x1) / 2))
        good = near == "YR" + tok[3] and abs((y0 + y1) / 2 - row_y[tok[:2]]) <= 6
        ok += good; bad += not good
        if not good:
            detail.append(f"{tok}@{near}")
    return {"score": ok / (ok + bad) if ok + bad else None, "n": ok, "d": ok + bad, "misplaced": detail}


# ---------- V3 ----------
def v3(render):
    clipped = [f["id"] for f in render["normal"]["fields"] if f["state"] == "unreadable"]
    over = [i for i, p in enumerate(render["normal"]["pages"], 1) if p["page_overflow"]]
    return {"pass": not clipped and not over, "pages": len(render["normal"]["pages"]),
            "normal_overflow_pages": over, "normal_clipped_fields": clipped,
            "legacy_robust_page_gate": robust(render)["page_gate_pass"]}


# ---------- V5 ----------
def sections(png):
    """[(y0, y1, cells)] 구역(전폭 가로선 사이) 목록. cells = 격자 병합 후 칸 수 (가장 많은 행 기준)."""
    out = []
    for ys, xs, boxes in grid2d.grids(str(png)):
        R, C = boxes.shape[:2]
        for r in range(R):   # 행마다 병합 칸 수
            starts = sum(1 for c in range(C) if boxes[r, c, 0] == 0)
            out.append((ys[r], ys[r + 1], starts))
    return out


def row_cells_at(secs, y):
    for y0, y1, n in secs:
        if y0 - 2 <= y <= y1 + 2:
            return n, (y0, y1)
    near = min(secs, key=lambda s: abs((s[0] + s[1]) / 2 - y), default=None)   # 쪽 끝 행: 가장 가까운 행 띠
    if near and abs((near[0] + near[1]) / 2 - y) <= 15:
        return near[2], (near[0], near[1])
    return None, None


def v5_card(case, toks, ref):
    checks = {}
    pg_secs = {i: sections(p) for i, p in enumerate(pages(DIR["card"], case, 1), 1)}
    # (a) 반복 행 칸 수
    rowsy = defaultdict(list)
    for pg, tok, x0, y0, x1, y1 in toks:
        if tok.startswith("R"):
            rowsy[(pg, tok[:3])].append((y0 + y1) / 2)
    counts = [row_cells_at(pg_secs[pg], statistics.median(v))[0] for (pg, _), v in rowsy.items()]
    checks["repeat_row_cells"] = bool(counts) and all(c == ref["row_cells"] for c in counts)
    # (b) 둘째 쪽부터: 첫 반복 행 바로 위 행 = 기준 머리글 칸 구성
    ok = True
    for pg in sorted({k[0] for k in rowsy}):
        if pg == 1:
            continue
        first = min(statistics.median(v) for (p, _), v in rowsy.items() if p == pg)
        _, band = row_cells_at(pg_secs[pg], first)
        above = [s for s in pg_secs[pg] if band and abs(s[1] - band[0]) <= 3]
        ok &= bool(above) and above[0][2] == ref["header_cells"]
    checks["continuation_header"] = ok
    # (c) 합계: T1-T3 각각 한 번, 마지막 건 아래 (같은 쪽이면 y 가 더 큼)
    c = Counter(t[1] for t in toks)
    sums = [x for x in ("T1", "T2", "T3", "T91A", "T92A", "T93A") if x in expected_sum(case)]
    ts = [t for t in toks if t[1] in sums]
    rs = [t for t in toks if t[1].startswith("R")]
    if sums and all(c[x] == 1 for x in sums) and rs:
        last = max(rs, key=lambda t: (t[0], t[3]))
        checks["sum_row_after_last"] = all((t[0], t[3]) > (last[0], last[3]) for t in ts)
    else:
        checks["sum_row_after_last"] = False
    return {"score": sum(checks.values()) / len(checks), "checks": checks}


_EXPECTED = {}
DIR = {"card": "card", "yearly": "yearly"}   # 측정 세트의 폴더 (main: card/yearly, confirm: card_c/yearly_c)


def expected_sum(case):
    return _EXPECTED.get(case, ())


def card_reference(toks):
    secs = sections(pages(DIR["card"], "ok_n22", 1)[0])
    ys = [((t[3] + t[5]) / 2) for t in toks if t[1].startswith("R01")]
    n, band = row_cells_at(secs, statistics.median(ys))
    head = [s for s in secs if abs(s[1] - band[0]) <= 3]
    return {"row_cells": n, "header_cells": head[0][2] if head else None}


def v5_yearly(case, toks, k, ref):
    checks = {}
    secs = sections(pages(DIR["yearly"], case, 1)[0])
    c = Counter(t[1] for t in toks)
    rowsy = defaultdict(list)
    for pg, tok, x0, y0, x1, y1 in toks:
        if tok.startswith("I"):
            rowsy[tok[:2]].append((y0 + y1) / 2)
    counts = [row_cells_at(secs, statistics.median(v))[0] for v in rowsy.values()]
    checks["body_row_cells"] = bool(counts) and all(n == ref["row_cells"] + (k - 2) for n in counts)
    # (b) 상위 병합 칸: 연도 머리글 바로 위 띠에서 YR1 을 덮는 칸의 가로 범위에 모든 YR 이 있고 N 은 없다
    yrs = [t for t in toks if t[1].startswith("YR") and c[t[1]] == 1]
    ns = [t for t in toks if t[1].startswith("NB")]
    ok = len(yrs) == k
    if ok:
        png = pages(DIR["yearly"], case, 1)[0]
        span = parent_span(png, yrs)
        ok = span is not None and all(span[0] <= (t[2] + t[4]) / 2 <= span[1] for t in yrs) and \
            not any(span[0] <= (t[2] + t[4]) / 2 <= span[1] for t in ns)
    checks["years_under_parent"] = ok
    return {"score": sum(checks.values()) / len(checks), "checks": checks}


def parent_span(png, yrs):
    """연도 머리글 위 행에서 YR1 중심을 덮는 병합 칸의 x 범위 (그림의 괘선으로)."""
    y = min((t[3] + t[5]) / 2 for t in yrs)
    x = (min(yrs, key=lambda t: t[1])[2] + min(yrs, key=lambda t: t[1])[4]) / 2
    for ys, xs, boxes in grid2d.grids(str(png)):
        for r in range(len(ys) - 1):
            if ys[r] <= y <= ys[r + 1] and r > 0:
                rr = r - 1
                for cidx in range(len(xs) - 1):
                    if xs[cidx] <= x <= xs[cidx + 1]:
                        b = boxes[rr, cidx]
                        return xs[int(cidx + b[0])], xs[int(cidx + b[2])]
    return None


def yearly_reference(toks):
    secs = sections(pages(DIR["yearly"], "ok_k2", 1)[0])
    ys = [((t[3] + t[5]) / 2) for t in toks if t[1].startswith("I1")]
    return {"row_cells": row_cells_at(secs, statistics.median(ys))[0]}


# ---------- V4 / V5 비교용 ----------
def diversity(r, a, b):
    sa, sb = r[a]["normal"], r[b]["normal"]
    ident = lambda s: {f["id"]: f["id"] for f in s["fields"]}
    legacy = layout_distance(anchors(sa, ident(sa)), anchors(sb, ident(sb)))
    va = {f["id"]: f["value"] for f in sa["fields"]}
    vb = {f["id"]: f["value"] for f in sb["fields"]}
    same_ids = set(va) == set(vb)
    return {"legacy": legacy.get("score"), "guarded": legacy.get("score") if same_ids and va == vb else None,
            "reason": None if same_ids and va == vb else "different input (row/column count): report counts instead",
            "ids": [len(va), len(vb)]}


def old_G(table, ref, case):
    return grid2d.score([str(p) for p in pages(table, ref, 1)], [str(p) for p in pages(table, case, 1)])[0]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--calib", action="store_true")
    ap.add_argument("--output", type=Path)
    ap.add_argument("--set", choices=["main", "confirm", "confirm2"], default="main")
    a = ap.parse_args()
    sfx = {"main": "", "confirm": "_c", "confirm2": "_c2"}[a.set]
    DIR.update(card="card" + sfx, yearly="yearly" + sfx)
    structure.LINES = "v8"
    if a.calib:
        man = json.loads((OUT / "calib" / "manifest.json").read_text())["cases"]
        for case, kind in (("card_n15", "card"), ("yearly_k4", "yearly")):
            toks = read_tokens("calib", case, kind)
            r = v1(man[case]["expected_tokens"], toks)
            print(case, f"V1 {r['score']:.3f}", "missing", r["missing"][:20], "dup", r["duplicated"], "unexpected", r["unexpected"])
            print("  V2", (v2_card if kind == "card" else v2_yearly)(toks))
        return
    out = {}
    for table, kind in ((DIR["card"], "card"), (DIR["yearly"], "yearly")):
        man = json.loads((OUT / table / "manifest.json").read_text())
        render = json.loads((OUT / table / "render.json").read_text())
        toks_all = {case: read_tokens(table, case, kind) for case in man["cases"]}
        refname = man["spec"]["reference"]
        for case, c in man["cases"].items():
            _EXPECTED[case] = c["expected_tokens"]
        ref = card_reference(toks_all[refname]) if kind == "card" else yearly_reference(toks_all[refname])
        rows = {}
        for case, c in man["cases"].items():
            _EXPECTED[case] = c["expected_tokens"]
            toks = toks_all[case]
            rows[case] = {"bug": c["bug"], "V1": v1(c["expected_tokens"], toks),
                          "V2": v2_card(toks) if kind == "card" else v2_yearly(toks),
                          "V3": v3(render[case]),
                          "V5": v5_card(case, toks, ref) if kind == "card" else v5_yearly(case, toks, c["k"], ref),
                          "old_G": old_G(table, refname, case)}
        out[table] = {"reference": refname, "reference_structure": ref, "cases": rows}
        for case, v in rows.items():
            print(f"{table:6s} {case:16s} V1 {v['V1']['score']:.3f} V2 {v['V2']['score'] if v['V2']['score'] is None else round(v['V2']['score'], 3)} "
                  f"V3 {v['V3']['pass']} V5 {v['V5']['score']:.2f} {v['V5']['checks']} oldG {v['old_G'] if v['old_G'] is None else round(v['old_G'], 3)}"
                  f" | miss {len(v['V1']['missing'])} dup {len(v['V1']['duplicated'])}")
    if a.set != "main":
        if a.output:
            a.output.write_text(json.dumps(out, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
        return
    rc = json.loads((OUT / "card" / "render.json").read_text())
    ry = json.loads((OUT / "yearly" / "render.json").read_text())
    out["V4"] = {"card ok_n22 vs ok_n40": diversity(rc, "ok_n22", "ok_n40"),
                 "yearly ok_k2 vs ok_k3": diversity(ry, "ok_k2", "ok_k3")}
    print("V4", out["V4"])
    if a.output:
        a.output.write_text(json.dumps(out, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
