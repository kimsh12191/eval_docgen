"""v9 실물 서식: 생성 서식 렌더, 조작본 만들기, 지표 계산과 판정 (docs/expA_v9_design.md).

    python expA/tools/eval_v9.py render --chromium <chrome>      # data_v9/<form>/gen_<g>.html → 렌더·그림
    python expA/tools/eval_v9.py variants                        # opus 서식에서 조작본 (slotdrop30·swap·clip·lightlines)
    python expA/tools/eval_v9.py score --reads <dir> --judges <dir> --output expA/results_v9.json
"""
from __future__ import annotations

import argparse
import json
import random
import subprocess
import tempfile
from itertools import combinations
from pathlib import Path

from bs4 import BeautifulSoup
from PIL import Image

import grid2d
import structure
from evaluate_v5 import robust
from evaluate_v7 import labelled
from fidelity_v8 import score as fid
from known_groups_v7 import CSS, add_css, slotdrop
from metrics import spearman
from render_audit_v5 import SCREEN, browser_script, instrument, run

ROOT = Path(__file__).resolve().parents[1]
D9 = ROOT / "data_v9"
FORMS = ["hana_remittance", "hana_safebox", "hana_pension", "gov_withholding", "gov_building", "gov_tax_cert"]
GENS = ["opus", "sonnet", "haiku"]
structure.LINES = "v8"


def shot(exe, html: Path, size, scale):
    with tempfile.TemporaryDirectory(dir=Path.cwd()) as d:
        png = Path(d) / "s.png"
        subprocess.run([str(exe), "--headless", "--no-sandbox", "--disable-gpu", "--hide-scrollbars", "--no-proxy-server",
                        "--host-resolver-rules=MAP * ~NOTFOUND", f"--force-device-scale-factor={scale}",
                        f"--user-data-dir={Path(d) / 'u'}", f"--window-size={size[0]},{size[1]}", f"--screenshot={png}",
                        html.resolve().as_uri()], capture_output=True, timeout=90, check=True)
        return Image.open(png).convert("RGB")


def render_one(exe, html: Path, js):
    res = run(exe, html, js)
    boxes = [tuple(round(c) for c in p["box"]) for p in res["normal"]["pages"]]
    size = SCREEN[0], max(SCREEN[1], max(b[3] for b in boxes) + 20)
    for s in (1, 2):
        im = shot(exe, html, size, s)
        b = boxes[0]
        im.crop(tuple(c * s for c in b)).save(html.with_name(f"{html.stem}_x{s}.png"))
    return res


def cmd_render(a):
    js = browser_script()
    out = {}
    for f in FORMS:
        for h in sorted((D9 / f).glob("*.html")):
            try:
                out.setdefault(f, {})[h.stem] = render_one(a.chromium, h, js)
                print(f, h.stem, "pages", len(out[f][h.stem]["normal"]["pages"]))
            except Exception as e:   # 생성물이 깨진 경우도 기록
                out.setdefault(f, {})[h.stem] = {"error": str(e)[:300]}
                print(f, h.stem, "ERROR", str(e)[:120])
    for f, v in out.items():
        (D9 / f / "render.json").write_text(json.dumps(v, ensure_ascii=False) + "\n", encoding="utf-8")


def swap_values(html, k=2, seed=9):
    """채워진 값 칸 k 쌍의 값을 맞바꿈."""
    s = BeautifulSoup(html, "html.parser")
    filled = [e for e in s.select("[data-field]") if e.get_text(strip=True)]
    rng = random.Random(seed)
    picks = rng.sample(filled, 2 * k)
    swapped = []
    for x, y in zip(picks[::2], picks[1::2]):
        tx, ty = x.get_text(), y.get_text()
        x.string, y.string = ty, tx
        swapped.append([x["data-field"], tx, y["data-field"], ty])
    return str(s), swapped


def cmd_variants(a):
    for f in FORMS:
        src = D9 / f / "gen_opus.html"
        html = src.read_text(encoding="utf-8")
        soup = BeautifulSoup(html, "html.parser")
        keys = sorted({e["data-field"] for e in soup.select("[data-field]")})
        man = {}
        s2, removed = slotdrop(BeautifulSoup(html, "html.parser"), keys)
        (D9 / f / "var_slotdrop30.html").write_text(str(s2), encoding="utf-8")
        man["slotdrop30"] = {"removed": removed, "F_true": 1 - len(removed) / len(keys)}
        (D9 / f / "var_clip.html").write_text(str(add_css(BeautifulSoup(html, "html.parser"), CSS["clip"])), encoding="utf-8")
        (D9 / f / "var_lightlines.html").write_text(str(add_css(BeautifulSoup(html, "html.parser"), CSS["lightlines"])), encoding="utf-8")
        if f.startswith("hana"):
            s3, sw = swap_values(html)
            (D9 / f / "var_swap.html").write_text(s3, encoding="utf-8")
            man["swap"] = {"swapped": sw}
        (D9 / f / "variants.json").write_text(json.dumps(man, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f, {k: (len(v.get("removed", [])) if "removed" in v else len(v.get("swapped", []))) for k, v in man.items()})


def load(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def G(f, stem):
    a = str(D9 / f / "example_x1.png")
    b = D9 / f / f"{stem}_x1.png"
    return grid2d.score([a], [str(b)])[0] if b.exists() else None


def cmd_score(a):
    key = load(a.reads / "key.json")
    reads = {(v["form"], v["variant"]): labelled(load(a.reads / f"{d}.json")) for d, v in key.items()
             if (a.reads / f"{d}.json").exists()}
    rows = {}
    for f in FORMS:
        r = load(D9 / f / "render.json")
        ref = reads[(f, "example_a")]
        for stem in [f"gen_{g}" for g in GENS] + ["var_slotdrop30", "var_swap", "var_clip", "var_lightlines"]:
            if stem not in r:
                continue
            row = {"G": G(f, stem)}
            if "error" in r[stem]:
                row["render_error"] = r[stem]["error"]
            else:
                rb = robust(r[stem])
                row.update(field_robustness=rb["field_robustness"]["score"], page_gate=rb["page_gate_pass"])
            if (f, stem) in reads:
                z = fid(ref, reads[(f, stem)], f)
                row.update(FP=z["confirmed_field_fraction"]["score"], RP=z["relation_preservation_on_judged_matches"]["score"],
                           ref_fields=len(ref["fields"]), missing=z["missing"][:40], relation_counts=z["relation_counts"])
            rows[(f, stem)] = row
        if (f, "example_b") in reads:
            z = fid(ref, reads[(f, "example_b")], f)
            rows[(f, "example_b")] = {"FP": z["confirmed_field_fraction"]["score"], "RP": z["relation_preservation_on_judged_matches"]["score"]}
    # 판정자
    J = {}
    for f in FORMS:
        p = a.judges / f"{f}.json"
        if not p.exists():
            continue
        j = load(p)
        jk = load(a.judges / f"{f}_key.json")   # {"A": "opus", ...}
        n = j.get("example_fields") or 1
        for lab, g in jk.items():
            t = j["templates"][lab]
            filled = sum(1 for x in reads[(f, "example_a")]["fields"] if x["state"] == "filled") or None
            J[(f, f"gen_{g}")] = {"judge_fp": 1 - len(t.get("missing_fields", [])) / n,
                                  "judge_rp": (1 - len(t.get("wrong_values", [])) / filled) if f.startswith("hana") and filled else None,
                                  "judge_structure": t.get("structure_score"), "judge_rank": t.get("rank"),
                                  "judge_defects": t.get("render_defects")}
    V = {}
    gen_keys = [(f, f"gen_{g}") for f in FORMS for g in GENS if (f, f"gen_{g}") in rows and (f, f"gen_{g}") in J]
    xs = [(rows[k].get("FP"), J[k]["judge_fp"]) for k in gen_keys if rows[k].get("FP") is not None]
    V["R-H1"] = {"n": len(xs), "spearman": spearman(*zip(*xs)) if len(xs) > 2 else None}
    V["R-H1"]["pass"] = V["R-H1"]["spearman"] is not None and V["R-H1"]["spearman"] >= .6
    xs = [(rows[k].get("RP"), J[k]["judge_rp"]) for k in gen_keys if k[0].startswith("hana") and rows[k].get("RP") is not None and J[k]["judge_rp"] is not None]
    V["R-H2"] = {"n": len(xs), "spearman": spearman(*zip(*xs)) if len(xs) > 2 else None}
    V["R-H2"]["pass"] = V["R-H2"]["spearman"] is not None and V["R-H2"]["spearman"] >= .5
    xs = [(rows[k]["G"], J[k]["judge_structure"]) for k in gen_keys if rows[k]["G"] is not None and J[k]["judge_structure"] is not None]
    V["R-H3"] = {"n": len(xs), "spearman": spearman(*zip(*xs)) if len(xs) > 2 else None}
    V["R-H3"]["pass"] = V["R-H3"]["spearman"] is not None and V["R-H3"]["spearman"] >= .6

    def composite(k):
        v = [rows[k].get(m) for m in ("FP", "RP", "G")]
        v = [x for x in v if x is not None]
        return sum(v) / len(v) if v else None
    agree = total = 0
    detail = []
    for f in FORMS:
        for g1, g2 in combinations(GENS, 2):
            k1, k2 = (f, f"gen_{g1}"), (f, f"gen_{g2}")
            if k1 not in J or k2 not in J or composite(k1) is None or composite(k2) is None:
                continue
            m = composite(k1) > composite(k2)
            j = J[k1]["judge_rank"] < J[k2]["judge_rank"]
            total += 1; agree += m == j
            detail.append({"form": f, "pair": [g1, g2], "metric": [round(composite(k1), 3), round(composite(k2), 3)],
                           "judge_rank": [J[k1]["judge_rank"], J[k2]["judge_rank"]], "agree": m == j})
    V["R-H4"] = {"agree": agree, "pairs": total, "pass": total > 0 and agree / total >= .7, "detail": detail}
    kg = {}
    for f in FORMS:
        o = rows.get((f, "gen_opus"), {})
        sd, sw = rows.get((f, "var_slotdrop30"), {}), rows.get((f, "var_swap"), {})
        cl, ll = rows.get((f, "var_clip"), {}), rows.get((f, "var_lightlines"), {})
        kg[f] = {"slotdrop_FP": [o.get("FP"), sd.get("FP")], "swap_RP": [o.get("RP"), sw.get("RP")] if sw else None,
                 "clip_robust": [o.get("field_robustness"), cl.get("field_robustness")], "lightlines_G": [o.get("G"), ll.get("G")]}
    ok = lambda p, cond: p and None not in p and cond(*p)
    V["R-H5"] = {"detail": kg,
                 "slotdrop": sum(bool(ok(v["slotdrop_FP"], lambda a, b: b < a)) for v in kg.values()),
                 "swap": sum(bool(ok(v["swap_RP"], lambda a, b: b < a)) for v in kg.values() if v["swap_RP"]),
                 "clip": sum(bool(ok(v["clip_robust"], lambda a, b: b < a)) for v in kg.values()),
                 "lightlines": sum(bool(ok(v["lightlines_G"], lambda a, b: abs(a - b) <= .05)) for v in kg.values())}
    V["R-H5"]["pass"] = V["R-H5"]["slotdrop"] == 6 and V["R-H5"]["swap"] == 3 and V["R-H5"]["clip"] == 6 and V["R-H5"]["lightlines"] == 6
    V["R-H6"] = {f: rows.get((f, "example_b"), {}).get("FP") for f in FORMS}
    V["R-H6"]["pass"] = all(v is not None and v >= .9 for k, v in V["R-H6"].items() if k != "pass")
    for k, v in V.items():
        print(k, "PASS" if v.get("pass") else "FAIL", {i: j for i, j in v.items() if i not in ("detail", "pass")})
    table = [{"form": f, "case": s, **rows[(f, s)], **J.get((f, s), {})} for f, s in rows]
    for t in table:
        if t["case"].startswith("gen_"):
            print(f"{t['form']:16s} {t['case']:11s} FP {t.get('FP')} RP {t.get('RP')} G {t.get('G')} rob {t.get('field_robustness')} "
                  f"| judge fp {t.get('judge_fp')} rp {t.get('judge_rp')} st {t.get('judge_structure')} rank {t.get('judge_rank')}")
    a.output.write_text(json.dumps({"verdicts": V, "rows": table}, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("render"); r.add_argument("--chromium", type=Path, required=True)
    sub.add_parser("variants")
    s = sub.add_parser("score"); s.add_argument("--reads", type=Path, required=True); s.add_argument("--judges", type=Path, required=True)
    s.add_argument("--output", type=Path, required=True)
    a = ap.parse_args()
    {"render": cmd_render, "variants": cmd_variants, "score": cmd_score}[a.cmd](a)


if __name__ == "__main__":
    main()
