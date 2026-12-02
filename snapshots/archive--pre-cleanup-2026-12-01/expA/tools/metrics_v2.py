"""실험 A 2차 지표 (설계서 9절). 1차 metrics.py 의 정답·도구 함수를 재사용한다.

    python metrics_v2.py          모든 2차 가설 판정 출력, expA/results_v2.json 저장
"""
from __future__ import annotations

import glob
import json
import os
import re
import statistics as st
import sys
from itertools import combinations

sys.path.insert(0, os.path.dirname(__file__))
from metrics import DATA, FORMS, SPAN, TRACER, f_true_html, jacc, jload, label_norm, norm, spearman, truth  # noqa: E402
import structure  # noqa: E402

GENS = [(g, t) for g in ("opus", "sonnet") for t in ("t1", "t2", "t3")]
A4_OVER = {}   # 기본 렌더에서 A4 를 넘는 생성 서식 (1차 사후 발견, H-C3)


def read2(form, slot):
    p = f"{DATA}/{form}/reads_v2/{slot}.json"
    if not os.path.exists(p):
        return None
    return [i for i in jload(p) if isinstance(i, dict) and str(i.get("value", "")).strip()]


def filled(items):
    return [i for i in items if not i.get("printed")]


# ---------- F̂ v2 ----------
def field_texts(html_path):
    h = open(html_path, encoding="utf-8").read()
    return [norm(re.sub(r"<[^>]+>", "", s)) for s in SPAN.findall(h)]


def matches(v, texts):
    for t in texts:
        if not t:
            continue
        if v == t:
            return True
        if len(v) >= 3 and len(t) >= 3 and (v in t or t in v) and min(len(v), len(t)) / max(len(v), len(t)) >= 0.8:
            return True
    return False


def f_hat2(form, html_path):
    ref = {norm(i["value"]) for i in filled(read2(form, "I_a"))}
    texts = field_texts(html_path)
    return sum(matches(v, texts) for v in ref) / len(ref) if ref else None


# ---------- Ĉ_rel v2 ----------
def rel_set(i):
    return {label_norm(i.get(k)) for k in ("row_header", "col_header", "label") if label_norm(i.get(k))}


def same_rel(a, b):
    if not a or not b:
        return None
    small, big = (a, b) if len(a) <= len(b) else (b, a)
    return all(any(x == y or x in y or y in x for y in big) for x in small)


def pairs(ref, got):
    def index(items):
        d = {}
        for i in items:
            d.setdefault(norm(i["value"]), []).append(i)
        return {k: v[0] for k, v in d.items() if len(v) == 1}
    a, b = index(ref), index(got)
    return {k: (a[k], b[k]) for k in a.keys() & b.keys()}


def c_rel2(ref, got):
    ok = {}
    for v, (x, y) in pairs(filled(ref), filled(got)).items():
        s = same_rel(rel_set(x), rel_set(y))
        if s is not None:
            ok[v] = s
    return (sum(ok.values()) / len(ok) if ok else None), ok


# ---------- Ĉ_robust v2 ----------
def robust2(form, stem):
    r = jload(f"{DATA}/{form}/stress2/{stem}.json")
    fs = r["fields"]
    return (1 - sum(f["broken"] for f in fs) / len(fs)) if fs else None, fs, r["page_ratios"]


# ---------- D̂ v2 ----------
def rels(form, stem):
    return set(jload(f"{DATA}/{form}/measure2/{stem}.json")["relations"])


def d2(form, a, b):
    return 1 - jacc(rels(form, a), rels(form, b))


# ---------- Ŝ ----------
def pages(form, stem):
    return sorted(glob.glob(f"{DATA}/{form}/img/{stem}_p*.png"), key=lambda p: int(p.rsplit("_p", 1)[1][:-4]))


def s_hat(form, a, b):
    return structure.score(pages(form, a), pages(form, b))[0]


def main():
    out = {}
    line = lambda s="": print(s)
    # H-F3'
    js = []
    line("== H-F3' 판독기 v2 재현성 (printed:false 값 집합 Jaccard)")
    for form in FORMS:
        a = {norm(i["value"]) for i in filled(read2(form, "I_a"))}
        b = {norm(i["value"]) for i in filled(read2(form, "I_b"))}
        pr = sum(1 for i in read2(form, "I_a") if i.get("printed"))
        j = jacc(a, b); js.append(j)
        line(f"  {form:32s} 채운 값 {len(a)} / {len(b)}  Jaccard {j:.3f}  (printed 로 뺀 것 {pr})")
    out["H-F3'"] = {"median": st.median(js), "pass": st.median(js) >= 0.9}
    line(f"  중앙값 {st.median(js):.3f} → {'통과' if st.median(js) >= 0.9 else '실패'}")

    # F̂ v2 (합성 + 자연)
    rows = []
    for form in FORMS:
        syn = jload(f"{DATA}/{form}/syn.json")
        for p in (10, 30, 50):
            rows.append({"form": form, "gen": "syn", "kind": f"drop{p}", "F_true": syn[f"drop{p}"]["F_true"],
                         "F_hat2": f_hat2(form, f"{DATA}/{form}/syn_drop{p}.html")})
        for g, t in GENS:
            h = f"{DATA}/{form}/gen_{g}/{t}.html"
            rows.append({"form": form, "gen": g, "kind": t, "F_true": f_true_html(form, h), "F_hat2": f_hat2(form, h)})
    line("\n== H-F2' 삭제량 추종")
    ok_forms = 0
    for form in FORMS:
        r = [x for x in rows if x["form"] == form and x["gen"] == "syn"]
        fh = [x["F_hat2"] for x in r]
        mono = fh[0] < 1 and fh[0] > fh[1] > fh[2]
        err = max(abs(x["F_hat2"] - x["F_true"]) for x in r)
        ok_forms += mono and err <= 0.10
        line(f"  {form:32s} " + "  ".join(f"{x['kind']}: F̂2 {x['F_hat2']:.2f} / true {x['F_true']:.2f}" for x in r) + f"  감소 {mono} 최대오차 {err:.2f}")
    out["H-F2'"] = {"forms_ok": ok_forms, "pass": ok_forms >= 4}
    line(f"  통과 종 {ok_forms}/5")

    nat = [x for x in rows if x["gen"] != "syn"]
    x = [r["F_hat2"] for r in rows]; y = [r["F_true"] for r in rows]
    sp, mae = spearman(x, y), sum(abs(a - b) for a, b in zip(x, y)) / len(x)
    mae_nat = sum(abs(r["F_hat2"] - r["F_true"]) for r in nat) / len(nat)
    loss = [r for r in nat if r["form"] == "overseas_remittance_application" and r["gen"] == "sonnet"]
    caught = all(r["F_hat2"] < 1 for r in loss)
    line(f"\n== H-F1' 전체 {len(rows)}개 Spearman {sp:.3f} MAE {mae:.3f} | 자연 생성 {len(nat)}개 MAE {mae_nat:.3f} (Spearman {spearman([r['F_hat2'] for r in nat], [r['F_true'] for r in nat]):.3f})")
    line("  해외송금 sonnet (도장 값 누락): " + ", ".join(f"{r['kind']} F̂2 {r['F_hat2']:.2f} / true {r['F_true']:.2f}" for r in loss))
    bad = [r for r in nat if abs(r["F_hat2"] - r["F_true"]) > 0.05]
    line("  오차 > 0.05 인 자연 생성: " + (", ".join(f"{r['form']}/{r['gen']}/{r['kind']} {r['F_hat2']:.2f} vs {r['F_true']:.2f}" for r in bad) or "없음"))
    out["H-F1'"] = {"spearman": sp, "mae": mae, "mae_nat": mae_nat, "loss_caught": caught,
                    "pass": sp >= 0.7 and mae <= 0.10 and mae_nat <= 0.05 and caught}

    # H-C1'
    line("\n== H-C1' 값 교환 감지 (Ĉ_rel v2)")
    det = n_sw = fp = n_other = 0
    for form in FORMS:
        syn = jload(f"{DATA}/{form}/syn.json"); tr = truth(form)["keys"]
        swapped = {norm(tr[k]["tracer"]) for k in syn["swap"]["swapped"]}
        cr, ok = c_rel2(read2(form, "I_a"), read2(form, "swap"))
        sw = [v for v in ok if v in swapped]; ot = [v for v in ok if v not in swapped]
        d_ = sum(not ok[v] for v in sw); f_ = sum(not ok[v] for v in ot)
        det += d_; n_sw += len(sw); fp += f_; n_other += len(ot)
        line(f"  {form:32s} 바꾼 칸 판정 {len(sw)} 중 감지 {d_} | 안 바꾼 칸 {len(ot)} 중 오탐 {f_}")
    out["H-C1'"] = {"detect": det / n_sw, "fp": fp / n_other, "pass": det / n_sw >= 0.75 and fp / n_other <= 0.10}
    line(f"  감지 {det}/{n_sw} = {det/n_sw:.0%}, 오탐 {fp}/{n_other} = {fp/n_other:.1%}")

    # H-C1''
    line("\n== H-C1'' 자연 생성 서식의 Ĉ_rel v2")
    crs = {}
    for form in FORMS:
        for g, t in GENS:
            crs[(form, g, t)] = c_rel2(read2(form, "I_a"), read2(form, f"gen_{g}_{t}"))[0]
    var = [v for (f, g, t), v in crs.items() if t != "t1" and v is not None]
    out["H-C1''"] = {"median_variants": st.median(var), "pass": st.median(var) >= 0.9}
    line("  " + "  ".join(f"{f[:8]}/{g[0]}{t}:{v:.2f}" for (f, g, t), v in crs.items()))
    line(f"  변형 t2·t3 중앙값 {st.median(var):.3f}, 최저 {min(var):.2f}")

    # Ĉ_robust v2, H-C3
    line("\n== Ĉ_robust v2 / H-C3 종이 넘침")
    rob = {}
    over = []
    for form in FORMS:
        rI = robust2(form, "I")
        line(f"  {form:32s} 예시 템플릿 T* Ĉ_robust2 {rI[0]:.2f}")
        for g, t in GENS:
            stem = f"gen_{g}_{t}"
            r, fs, ratios = robust2(form, stem)
            rob[(form, g, t)] = r
            base = [__import__('PIL.Image', fromlist=['Image']).open(p).size for p in pages(form, stem)]
            if max(h / w for w, h in base) > 1.414 * 1.03:
                over.append((form, g, t, r))
    line("  기본 값에서 A4 넘는 서식: " + ", ".join(f"{f[:10]}/{g}/{t}={r:.2f}" for f, g, t, r in over))
    out["H-C3"] = {"n": len(over), "all_below_1": all(r < 1 for *_, r in over), "pass": all(r < 1 for *_, r in over)}
    line(f"  {len(over)}개 중 Ĉ_robust2 < 1: {sum(r < 1 for *_, r in over)}")
    line("  전체 자연 생성 Ĉ_robust2: " + "  ".join(f"{f[:8]}/{g[0]}{t}:{v:.2f}" for (f, g, t), v in rob.items()))

    # D̂ v2
    line("\n== H-D1' / H-X' D̂ v2 (인쇄 글자 이웃 관계)")
    xs = []
    for form in FORMS:
        row = {k: d2(form, "I", s) for k, s in [("copy", "syn_copy"), ("jitter", "syn_jitter"), ("drop10", "syn_drop10"), ("drop30", "syn_drop30"), ("drop50", "syn_drop50")]}
        xs.append(row["drop30"])
        line(f"  {form:32s} " + "  ".join(f"{k} {v:.3f}" for k, v in row.items()))
    vs = ["var_letter", "var_default", "var_record"]
    known = [d2("employment_certificate", a, b) for a, b in combinations(vs, 2)]
    cj = [d2(f, "I", "syn_copy") for f in FORMS]; jt = [d2(f, "I", "syn_jitter") for f in FORMS]
    out["H-D1'"] = {"copy_max": max(cj), "jitter_max": max(jt), "known_mean": sum(known) / 3,
                    "pass": max(cj) <= 0.05 and max(jt) <= 0.15 and sum(known) / 3 >= 0.30}
    out["H-X'"] = {"drop30": xs, "pass": all(v <= 0.15 for v in xs)}
    line(f"  재직증명서 알려진 변형 쌍별 {[round(v, 3) for v in known]} 평균 {sum(known)/3:.3f}")

    # 자연 생성 D̂ v2 (관문)
    line("\n== 자연 생성 서식 묶음 D̂ v2 (관문: F̂2 ≥ 0.9, Ĉ_robust2 ≥ 0.9)")
    frow = {(r["form"], r["gen"], r["kind"]): r["F_hat2"] for r in nat}
    for form in FORMS:
        for g in ("opus", "sonnet"):
            stems = [f"gen_{g}_{t}" for t in ("t1", "t2", "t3")]
            gate = [f"gen_{g}_{t}" for t in ("t1", "t2", "t3") if frow[(form, g, t)] >= 0.9 and (rob[(form, g, t)] or 0) >= 0.9]
            dall = sum(d2(form, a, b) for a, b in combinations(stems, 2)) / 3
            dg = (sum(d2(form, a, b) for a, b in combinations(gate, 2)) / len(list(combinations(gate, 2)))) if len(gate) >= 2 else None
            line(f"  {form:32s} {g:6s} 관문 통과 {len(gate)}/3  D̂2(관문) {'-' if dg is None else f'{dg:.3f}'}  D̂2(전체) {dall:.3f}")

    # Ŝ
    line("\n== H-S1 Ŝ 값 변화 무반응 (예시 대비)")
    s1 = []
    for form in FORMS:
        row = {k: s_hat(form, "I", s) for k, s in [("copy", "syn_copy"), ("jitter", "syn_jitter"), ("drop50", "syn_drop50")]}
        s1 += list(row.values())
        line(f"  {form:32s} " + "  ".join(f"{k} {v:.3f}" for k, v in row.items()))
    out["H-S1"] = {"min": min(s1), "pass": min(s1) >= 0.95}
    line("\n== H-S2 Ŝ 칸 합치기 반응")
    ok = 0
    for form in ["withholding_receipt", "overseas_remittance_application", "pay_stub"]:
        v = [s_hat(form, "I", f"syn_merge{k}") for k in (1, 3, 6)]
        good = v[0] < 1.0 and v[0] > v[1] > v[2]
        ok += good
        line(f"  {form:32s} 1회 {v[0]:.3f}  3회 {v[1]:.3f}  6회 {v[2]:.3f}  → {good}")
    out["H-S2"] = {"forms_ok": ok, "pass": ok >= 2}
    line("\n== H-S3 충실 서식 t1 vs 변형 (Ŝ, 예시 대비)")
    ok = n = 0
    for form in FORMS:
        for g in ("opus", "sonnet"):
            v = {t: s_hat(form, "I", f"gen_{g}_{t}") for t in ("t1", "t2", "t3")}
            better = v["t1"] > (v["t2"] + v["t3"]) / 2
            tag = "(정의 고를 때 본 서식)" if form == "withholding_receipt" else ""
            if form != "withholding_receipt":
                ok += better; n += 1
            line(f"  {form:32s} {g:6s} t1 {v['t1']:.3f}  t2 {v['t2']:.3f}  t3 {v['t3']:.3f}  → {better} {tag}")
    out["H-S3"] = {"ok": ok, "n": n, "pass": ok >= 6}
    line(f"  원천징수 제외 {ok}/{n}")

    line("\n== 판정 요약")
    for k, v in out.items():
        line(f"  {k:8s} {'통과' if v['pass'] else '실패'}  {({kk: (round(vv, 3) if isinstance(vv, float) else vv) for kk, vv in v.items() if kk != 'pass'})}")
    json.dump({"verdicts": out, "rows": rows, "c_rel": {"/".join(k): v for k, v in crs.items()},
               "c_robust": {"/".join(k): v for k, v in rob.items()}}, open(f"{DATA}/../results_v2.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
