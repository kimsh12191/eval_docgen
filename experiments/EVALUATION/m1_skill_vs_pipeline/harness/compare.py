"""Judge H1-H4 exactly as PREREGISTRATION.md section 5 states.

    python compare.py [--reps 1,2,3]   -> results/rows.json, results/judgement.json
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3] / "pipelines" / "m1_semantic"))
from normalize import MISSING, row  # noqa: E402

EXP = HERE.parent
COMPS = ("A", "B_schema", "B_instance")
PAIRS = ["P1", "P1r", "P2", "P3", "P4", "P5", "P6", "P7", "P8"]


def _num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def edit_ops(c, comp):
    if _num(c.get("edit_ops")):
        return c["edit_ops"]
    if comp == "B_instance":
        return c["invalid"] if _num(c.get("invalid")) else None
    if _num(c.get("fp")) and _num(c.get("fn")):
        return c["fp"] + c["fn"]
    return None


def load_rows(reps):
    runs = json.loads((EXP / "runs/manifest.json").read_text())["runs"]
    out = []
    for r in runs:
        if r["rep"] not in reps:
            continue
        ws = Path(r["workspace"])
        p = ws / ("out/m1.json" if r["method"] == "S" else "m1.json")
        if not p.exists():
            out.append({**r, "row": None, "error": "no m1.json"})
            continue
        try:
            out.append({**r, "row": row(json.loads(p.read_text(encoding="utf-8")))})
        except Exception as e:  # noqa: BLE001
            out.append({**r, "row": None, "error": repr(e)})
    return out


def modal(vals):
    c = Counter(vals).most_common()
    if not c or (len(c) > 1 and c[0][1] == c[1][1]) or c[0][1] < 2:
        return None
    return c[0][0]


def h4_ok(pair, rw):
    A, BS, BI = rw["A"], rw["B_schema"], rw["B_instance"]
    g = lambda c, k: c.get(k) if _num(c.get(k)) else 0  # noqa: E731
    if pair == "P1":
        return g(A, "fp") >= 1
    if pair in ("P1r", "P3"):
        return g(A, "fn") >= 1
    if pair in ("P2", "P4"):
        return edit_ops(A, "A") == 0 and edit_ops(BS, "B_schema") == 0 and rw["status"] == "pass"
    if pair == "P5":
        return edit_ops(A, "A") == 0 and g(BS, "fn") >= 1 and g(BS, "fp") >= 1
    if pair == "P6":
        return g(BI, "invalid") >= 1
    if pair == "P7":
        return g(BI, "invalid") >= 1 or g(BI, "unknown") >= 1
    if pair == "P8":
        return g(A, "fn") >= 1 or A.get("score") is None
    raise ValueError(pair)


def judge(rows):
    by = defaultdict(list)
    for r in rows:
        if r["row"] is not None:
            by[(r["pair"], r["method"])].append(r["row"])
    res = {"n_runs_ok": sum(r["row"] is not None for r in rows),
           "n_runs_failed": [(r["pair"], r["method"], r["rep"], r.get("error"))
                             for r in rows if r["row"] is None]}
    # H1
    h1 = {}
    for p in PAIRS:
        ms = {m: modal([x["status"] for x in by[(p, m)]]) for m in "SP"}
        h1[p] = {**ms, "agree": ms["S"] is not None and ms["S"] == ms["P"]}
    n_agree = sum(v["agree"] for v in h1.values())
    res["H1"] = {"per_pair": h1, "agree": n_agree,
                 "verdict": "no_difference" if n_agree >= 8 else
                 ("falsified" if 9 - n_agree >= 2 else "inconclusive")}
    # H2 + H3
    cells, h3 = [], []
    for p in PAIRS:
        for c in COMPS:
            info = {"pair": p, "comp": c}
            for m in "SP":
                rs = by[(p, m)]
                eo = [edit_ops(x[c], c) for x in rs]
                nonnull = [e for x, e in zip(rs, eo) if _num(x[c].get("score")) and e is not None]
                info[m] = {"edit_ops": eo, "n_null": sum(not _num(x[c].get("score")) for x in rs),
                           "nonnull_edit_ops": nonnull,
                           "median": statistics.median(nonnull) if nonnull else None,
                           "range": (max(e for e in eo if e is not None) - min(e for e in eo if e is not None))
                           if any(e is not None for e in eo) else None}
            info["eligible"] = len(info["S"]["nonnull_edit_ops"]) >= 2 and len(info["P"]["nonnull_edit_ops"]) >= 2
            info["null_ok"] = abs(info["S"]["n_null"] - info["P"]["n_null"]) <= 1
            if info["eligible"]:
                info["edit_ok"] = abs(info["S"]["median"] - info["P"]["median"]) <= 1
                info["exceeds"] = not (info["edit_ok"] and info["null_ok"])
            cells.append(info)
            if info["S"]["range"] is not None and info["P"]["range"] is not None:
                h3.append(info["P"]["range"] <= info["S"]["range"])
    elig = [c for c in cells if c["eligible"]]
    exc = [c for c in elig if c["exceeds"]]
    res["H2"] = {"cells": cells, "eligible": len(elig), "exceeding": len(exc),
                 "null_mismatch_all_cells": sum(not c["null_ok"] for c in cells),
                 "verdict": ("not_evaluable" if not elig else
                             "falsified" if len(exc) / len(elig) > 0.2 else "no_difference")}
    res["H3"] = {"cells_compared": len(h3), "P_le_S": sum(h3),
                 "verdict": ("supported" if h3 and sum(h3) > len(h3) / 2 else "falsified")}
    # H4
    h4 = {}
    for m in "SP":
        per = {}
        for p in PAIRS:
            oks = [h4_ok(p, x) for x in by[(p, m)]]
            per[p] = {"runs": oks, "majority": sum(oks) >= 2}
        n = sum(v["majority"] for v in per.values())
        h4[m] = {"per_pair": per, "correct": n, "verdict": "reproduces" if n >= 7 else "falsified"}
    res["H4"] = h4
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", default="1,2,3")
    a = ap.parse_args()
    reps = {int(x) for x in a.reps.split(",")}
    rows = load_rows(reps)
    out = EXP / "results"
    out.mkdir(exist_ok=True)
    (out / "rows.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1, default=str))
    j = judge(rows)
    (out / "judgement.json").write_text(json.dumps(j, ensure_ascii=False, indent=1, default=str))
    print(json.dumps({k: (v.get("verdict") if isinstance(v, dict) and "verdict" in v else
                          {m: v[m]["verdict"] for m in v} if k == "H4" else v)
                      for k, v in j.items() if k != "n_runs_failed"}, ensure_ascii=False))


if __name__ == "__main__":
    main()
