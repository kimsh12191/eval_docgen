"""실험 A 3차 (설계서 10절): Ĝ (2차원 격자 GriTS_Top) vs HTML TEDS-S, Ŝ 비교.

    python metrics_v3.py          판정 출력, expA/results_v3.json 저장, 위치 설명 그림 expA/data/<form>/img/explain_merge1.png
"""
from __future__ import annotations

import glob
import json
import os
import sys

import numpy as np
from PIL import Image, ImageChops

sys.path.insert(0, os.path.dirname(__file__))
import grid2d  # noqa: E402
import structure  # noqa: E402
from metrics import DATA, FORMS, spearman  # noqa: E402
from teds import teds_s  # noqa: E402

TABLE_FORMS = ["withholding_receipt", "overseas_remittance_application", "pay_stub"]


def pages(form, stem):
    return sorted(glob.glob(f"{DATA}/{form}/img/{stem}_p*.png"), key=lambda p: int(p.rsplit("_p", 1)[1][:-4]))


def html(form, stem):
    if stem.startswith("gen_"):
        _, g, t = stem.split("_")
        return f"{DATA}/{form}/gen_{g}/{t}.html"
    return f"{DATA}/{form}/{stem}.html"


def s_hat_abstain(pa, pb):
    nb = sum(len(structure.bands(p)) for p in pa)
    if nb < 15:
        return None
    return structure.score(pa, pb)[0]


def main():
    rows = []
    for form in FORMS:
        stems = ["syn_copy", "syn_jitter", "syn_drop50"]
        if form in TABLE_FORMS:
            stems += ["syn_merge1", "syn_merge3", "syn_merge6"]
        stems += [f"gen_{g}_{t}" for g in ("opus", "sonnet") for t in ("t1", "t2", "t3")]
        pa = pages(form, "I")
        ha = open(html(form, "I"), encoding="utf-8").read()
        for s in stems:
            pb = pages(form, s)
            g, na, nb, _ = grid2d.score(pa, pb)
            gp = grid2d.score(pa, pb, sections=False)[0]
            sh = s_hat_abstain(pa, pb)
            t, ca, cb = teds_s(ha, open(html(form, s), encoding="utf-8").read())
            rows.append({"form": form, "stem": s, "G": g, "G_page": gp, "S": sh, "TEDS_S": t, "cells": [na, nb], "td": [ca, cb]})
            f = lambda v: "보류" if v is None else f"{v:.3f}"
            print(f"{form:32s} {s:16s} Ĝ {f(g)}  Ĝ_page {f(gp)}  Ŝ {f(sh)}  TEDS-S {f(t)}  격자칸 {na}/{nb}  td {ca}/{cb}")
    out = {}
    ref = [r for r in rows if r["TEDS_S"] is not None and r["G"] is not None]
    sp_g = spearman([r["G"] for r in ref], [r["TEDS_S"] for r in ref])
    both = [r for r in ref if r["S"] is not None]
    sp_g2 = spearman([r["G"] for r in both], [r["TEDS_S"] for r in both])
    sp_s = spearman([r["S"] for r in both], [r["TEDS_S"] for r in both])
    sp_gp = spearman([r["G_page"] for r in ref], [r["TEDS_S"] for r in ref])
    out["H-G1"] = {"n": len(ref), "spearman": sp_g, "pass": sp_g >= 0.6}
    out["H-G1'"] = {"n": len(both), "G": sp_g2, "S": sp_s, "pass": sp_g2 > sp_s}
    out["diag"] = {"G_page_spearman": sp_gp}
    print(f"\n== H-G1 기준 쌍 {len(ref)}개 Spearman(Ĝ, TEDS-S) {sp_g:.3f} | (진단) Ĝ_page {sp_gp:.3f}")
    print(f"== H-G1' 같은 쌍 {len(both)}개: Ĝ {sp_g2:.3f} vs Ŝ {sp_s:.3f}")
    inv = [r for r in rows if r["stem"] in ("syn_copy", "syn_jitter", "syn_drop50")]
    ab = sorted({r["form"] for r in inv if r["G"] is None})
    vals = [r["G"] for r in inv if r["G"] is not None]
    out["H-G2"] = {"min": min(vals), "abstained": ab, "pass": min(vals) >= 0.95}
    print(f"== H-G2 값 변화: 최소 Ĝ {min(vals):.3f}, 보류 서식 {ab}")
    ok = 0
    for form in TABLE_FORMS:
        v = [next(r["G"] for r in rows if r["form"] == form and r["stem"] == f"syn_merge{k}") for k in (1, 3, 6)]
        good = v[0] < 1 and v[0] > v[1] > v[2]
        ok += good
        print(f"== H-G3 {form:32s} 1회 {v[0]:.4f} 3회 {v[1]:.4f} 6회 {v[2]:.4f} → {good}")
    out["H-G3"] = {"forms_ok": ok, "pass": ok >= 2}
    # H-G4: 위치. 합친 칸은 렌더 차이(I vs merge1)로 자동 위치를 잡고, 빨간 칸과 겹치는지 + 그림 저장
    hits = 0
    for form in TABLE_FORMS:
        a, b = pages(form, "I")[0], pages(form, "syn_merge1")[0]
        diff = ImageChops.difference(Image.open(a).convert("L"), Image.open(b).convert("L")).point(lambda x: 255 if x > 60 else 0)
        box = diff.getbbox()
        expl = f"{DATA}/{form}/img/explain_merge1.png"
        grid2d.explain(a, b, expl)
        red = np.array(Image.open(expl).convert("RGB")).astype(int) - np.array(Image.open(a).convert("RGB")).astype(int)
        redmask = (red[..., 0] > 30) & (red[..., 1] < -30)
        hit = False
        if box:
            x0, y0, x1, y1 = box
            hit = bool(redmask[max(0, y0 - 20):y1 + 20, max(0, x0 - 20):x1 + 20].any())
        hits += hit
        print(f"== H-G4 {form:32s} 렌더 차이 위치 {box} → 빨간 칸과 겹침 {hit} (그림 {expl})")
    out["H-G4_auto"] = {"hits": hits, "pass_auto": hits >= 2}
    ok = n = 0
    for form in FORMS:
        for g in ("opus", "sonnet"):
            v = {t: next(r["G"] for r in rows if r["form"] == form and r["stem"] == f"gen_{g}_{t}") for t in ("t1", "t2", "t3")}
            if v["t1"] is None:
                continue
            n += 1; ok += v["t1"] > (v["t2"] + v["t3"]) / 2
    out["H-G5"] = {"ok": ok, "n": n, "pass": n > 0 and ok / n >= 0.75}
    print(f"== H-G5 t1 > 변형 평균: {ok}/{n}")
    print("\n== 판정 요약")
    for k, v in out.items():
        print(f"  {k:10s} {v}")
    json.dump({"verdicts": out, "rows": rows}, open(f"{DATA}/../results_v3.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o))


if __name__ == "__main__":
    main()
