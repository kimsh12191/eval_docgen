"""실험 A 지표 계산 (설계서 2·3·6절). 판독 결과·측정 결과를 읽어 지표와 정답을 낸다.

    python metrics.py layout          H-D1, H-X (판독기 불필요)
    python metrics.py robust          Ĉ_robust (스트레스 결과)
    python metrics.py all > results   전부
"""
from __future__ import annotations

import difflib
import glob
import json
import os
import re
import sys
from itertools import combinations

DATA = os.path.join(os.path.dirname(__file__), "..", "data")
FORMS = ["withholding_receipt", "employment_certificate", "overseas_remittance_application", "pay_stub", "hana_official_199"]
TRACER = re.compile(r"Q\d{3}")
SPAN = re.compile(r'<span[^>]*data-field="[^"]*"[^>]*>(.*?)</span>', re.S)


def jload(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


# ---------- 다양성: 배치 거리 ----------
def grid(form, stem):
    return jload(f"{DATA}/{form}/measure/{stem}.json")["grid"]


def dist(a, b):
    inter = sum(x and y for x, y in zip(a, b))
    union = sum(x or y for x, y in zip(a, b))
    return 1 - inter / union if union else 0.0


def mean_pairwise(grids):
    ps = list(combinations(grids, 2))
    return sum(dist(a, b) for a, b in ps) / len(ps) if ps else None


# ---------- 판독 결과 ----------
def norm(v) -> str:
    return re.sub(r"\s+", "", str(v)).lower()


def read(form, slot):
    p = f"{DATA}/{form}/reads/{slot}.json"
    if not os.path.exists(p):
        return None
    items = jload(p)
    return [i for i in items if isinstance(i, dict) and str(i.get("value", "")).strip()]


def values(items):
    return {norm(i["value"]) for i in items}


def f_hat(ref, got, only_tracer=False):
    """F̂ = 예시(ref)에서 읽은 값 중 got 에서도 읽힌 비율. only_tracer: F̂_Q (진단)."""
    a, b = values(ref), values(got)
    if only_tracer:
        a = {t for v in a for t in TRACER.findall(v.upper())}
        b = {t for v in b for t in TRACER.findall(v.upper())}
    return len(a & b) / len(a) if a else None


def label_norm(s) -> str:
    s = re.sub(r"[\s()\[\]·.,:/>_\-]", "", str(s or ""))
    return re.sub(r"[①-⑳㉑-㉟❶-❿]", "", s)


STRICT = False   # 사후 탐색: True 면 글자 유사도(0.6) 없이 완전 일치·포함 관계만


def same_label(x, y) -> bool:
    a, b = label_norm(x), label_norm(y)
    if not a or not b:
        return False
    if a in b or b in a:
        return True
    return (not STRICT) and difflib.SequenceMatcher(None, a, b).ratio() >= 0.6


def pairs_by_value(ref, got):
    """같은 값으로 짝지음. 한쪽에서라도 값이 두 번 이상 나오면 짝짓지 않음 (모호)."""
    def index(items):
        d = {}
        for i in items:
            d.setdefault(norm(i["value"]), []).append(i)
        return {k: v[0] for k, v in d.items() if len(v) == 1}
    a, b = index(ref), index(got)
    return {k: (a[k], b[k]) for k in a.keys() & b.keys()}


def c_rel(ref, got):
    ps = pairs_by_value(ref, got)
    if not ps:
        return None, {}
    ok = {k: same_label(x.get("label"), y.get("label")) for k, (x, y) in ps.items()}
    return sum(ok.values()) / len(ok), ok


# ---------- 정답 ----------
def truth(form):
    return jload(f"{DATA}/{form}/truth.json")


def f_true_html(form, html_path):
    """T 의 HTML data-field 글자에 그대로 들어 있는 추적값 비율."""
    tr = {v["tracer"] for v in truth(form)["keys"].values()}
    h = open(html_path, encoding="utf-8").read()
    found = {t for s in SPAN.findall(h) for t in TRACER.findall(re.sub(r"<[^>]+>", "", s))}
    return len(tr & found) / len(tr)


def robust(stress_path):
    fs = jload(stress_path)["fields"]
    return (1 - sum(f["broken"] for f in fs) / len(fs)) if fs else None, fs


def cmd_layout():
    print("== H-D1 / H-X: 배치 거리 (1 - IoU)")
    for form in FORMS:
        I = grid(form, "I")
        row = {k: dist(I, grid(form, s)) for k, s in [("copy", "syn_copy"), ("jitter", "syn_jitter"), ("drop10", "syn_drop10"), ("drop30", "syn_drop30"), ("drop50", "syn_drop50"), ("swap", "syn_swap")]}
        print(f"{form:32s} " + "  ".join(f"{k} {v:.3f}" for k, v in row.items()))
    vs = [grid("employment_certificate", f"var_{v}") for v in ("letter", "default", "record")]
    print("재직증명서 알려진 변형 3종 쌍별 거리:", [round(dist(a, b), 3) for a, b in combinations(vs, 2)], "평균", round(mean_pairwise(vs), 3))


def cmd_robust():
    print("== Ĉ_robust (T* = I.html)")
    for form in FORMS:
        r, fs = robust(f"{DATA}/{form}/stress/I.json")
        why = {}
        for f in fs:
            for w in f["why"]:
                why[w] = why.get(w, 0) + 1
        print(f"{form:32s} Ĉ_robust {r:.3f}  (값 칸 {len(fs)}, 깨짐 {sum(f['broken'] for f in fs)}, 사유 {why})")


def jacc(a, b):
    return len(a & b) / len(a | b) if a | b else 1.0


def cmd_synthetic(out=None):
    rows = []
    print("== H-F3: 예시 두 번 읽기 값 집합 Jaccard")
    js = []
    for form in FORMS:
        a, b = read(form, "I_a"), read(form, "I_b")
        j = jacc(values(a), values(b)); js.append(j)
        print(f"{form:32s} I_a {len(a):3d}  I_b {len(b):3d}  Jaccard {j:.3f}")
    js.sort(); print(f"중앙값 {js[len(js)//2]:.3f}")
    print("\n== H-F2: 삭제량에 따른 F̂ (기준 판독 I_a)")
    for form in FORMS:
        syn = jload(f"{DATA}/{form}/syn.json")
        ref = read(form, "I_a")
        line = []
        for p in (10, 30, 50):
            got = read(form, f"drop{p}")
            fh, fq, ft = f_hat(ref, got), f_hat(ref, got, True), syn[f"drop{p}"]["F_true"]
            line.append((p, fh, fq, ft))
            rows.append({"form": form, "kind": f"drop{p}", "gen": "syn", "F_hat": fh, "F_hat_Q": fq, "F_true": ft})
        mono = all(line[i][1] > line[i + 1][1] for i in range(2)) and line[0][1] < 1.0 + 1e-9
        err = max(abs(fh - ft) for _, fh, _, ft in line)
        print(f"{form:32s} " + "  ".join(f"d{p}: F̂ {fh:.2f} (Q {fq:.2f}) true {ft:.2f}" for p, fh, fq, ft in line) + f"  | 감소 {mono}  최대오차 {err:.2f}")
    print("\n== H-C1: 값 교환 감지 (Ĉ_rel 라벨 불일치)")
    for form in FORMS:
        syn = jload(f"{DATA}/{form}/syn.json"); tr = truth(form)["keys"]
        swapped = {norm(tr[k]["tracer"]) for k in syn["swap"]["swapped"]}
        cr, ok = c_rel(read(form, "I_a"), read(form, "swap"))
        sw_pair = [v for v in ok if v in swapped]
        other = [v for v in ok if v not in swapped]
        det = sum(not ok[v] for v in sw_pair); fp = sum(not ok[v] for v in other)
        print(f"{form:32s} 바꾼 칸 {len(swapped)} 중 짝지음 {len(sw_pair)}, 오류 판정 {det}  | 안 바꾼 칸 {len(other)} 중 오류 판정 {fp} ({fp/max(1,len(other)):.0%})  Ĉ_rel {cr:.2f}")
    return rows


def natural_rows():
    rows = []
    for form in FORMS:
        ref = read(form, "I_a")
        for gen in ("opus", "sonnet"):
            for t in ("t1", "t2", "t3"):
                h = f"{DATA}/{form}/gen_{gen}/{t}.html"
                got = read(form, f"gen_{gen}_{t}")
                r = {"form": form, "gen": gen, "kind": t, "F_true": f_true_html(form, h),
                     "C_robust": robust(f"{DATA}/{form}/stress/gen_{gen}_{t}.json")[0]}
                if got is not None:
                    r["F_hat"], r["F_hat_Q"] = f_hat(ref, got), f_hat(ref, got, True)
                    r["C_rel"] = c_rel(ref, got)[0]
                rows.append(r)
    return rows


def spearman(x, y):
    def rank(v):
        o = sorted(range(len(v)), key=lambda i: v[i]); r = [0.0] * len(v); i = 0
        while i < len(o):
            j = i
            while j + 1 < len(o) and v[o[j + 1]] == v[o[i]]:
                j += 1
            for k in range(i, j + 1):
                r[o[k]] = (i + j) / 2
            i = j + 1
        return r
    rx, ry = rank(x), rank(y); n = len(x)
    mx, my = sum(rx) / n, sum(ry) / n
    cov = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    vx = sum((a - mx) ** 2 for a in rx) ** .5; vy = sum((b - my) ** 2 for b in ry) ** .5
    return cov / (vx * vy) if vx and vy else float("nan")


def cmd_all():
    syn = cmd_synthetic()
    nat = natural_rows()
    print("\n== 자연 생성 서식 (opus / sonnet × t1 충실, t2·t3 변형)")
    print(f"{'form':32s} gen    t   F_true  F̂     F̂_Q   Ĉ_rel  Ĉ_robust")
    for r in nat:
        f = lambda k: f"{r[k]:.2f}" if r.get(k) is not None else "  - "
        print(f"{r['form']:32s} {r['gen']:6s} {r['kind']}  {f('F_true')}   {f('F_hat')}  {f('F_hat_Q')}  {f('C_rel')}   {f('C_robust')}")
    allr = [r for r in syn + nat if r.get("F_hat") is not None]
    x = [r["F_hat"] for r in allr]; y = [r["F_true"] for r in allr]
    mae = sum(abs(a - b) for a, b in zip(x, y)) / len(x)
    print(f"\n== H-F1: 전체 {len(allr)}개 서식  Spearman(F̂, F_true) {spearman(x, y):.3f}  MAE {mae:.3f}")
    xq = [r["F_hat_Q"] for r in allr]
    print(f"   (진단) F̂_Q: Spearman {spearman(xq, y):.3f}  MAE {sum(abs(a-b) for a,b in zip(xq,y))/len(xq):.3f}")
    natr = [r for r in nat if r.get("F_hat") is not None]
    if natr:
        print(f"   자연 생성만 {len(natr)}개: Spearman {spearman([r['F_hat'] for r in natr], [r['F_true'] for r in natr]):.3f}  MAE {sum(abs(r['F_hat']-r['F_true']) for r in natr)/len(natr):.3f}")
        for g in ("opus", "sonnet"):
            e = [abs(r["F_hat"] - r["F_true"]) for r in natr if r["gen"] == g]
            print(f"   (진단: 같은 모델 편향) 생성기 {g}: |F̂−F_true| 평균 {sum(e)/len(e):.3f} (n={len(e)})")
    print("\n== 다양성 D̂ (서식 묶음별, 관문 F̂ ≥ 0.9 · Ĉ_robust ≥ 0.9)")
    for form in FORMS:
        for g in ("opus", "sonnet"):
            rs = [r for r in nat if r["form"] == form and r["gen"] == g]
            grids_all = [grid(form, f"gen_{g}_{r['kind']}") for r in rs]
            passed = [grid(form, f"gen_{g}_{r['kind']}") for r in rs if (r.get("F_hat") or 0) >= 0.9 and (r.get("C_robust") or 0) >= 0.9]
            d_all, d_gate = mean_pairwise(grids_all), mean_pairwise(passed)
            print(f"{form:32s} {g:6s} D̂(관문 통과 {len(passed)}/3) {d_gate if d_gate is None else round(d_gate,3)}   D̂(전체) {round(d_all,3)}")
    json.dump({"synthetic": syn, "natural": nat}, open(f"{DATA}/../results.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    if "--strict" in sys.argv:
        STRICT = True
    {"layout": cmd_layout, "robust": cmd_robust, "synthetic": cmd_synthetic, "all": cmd_all}[sys.argv[1]]()
