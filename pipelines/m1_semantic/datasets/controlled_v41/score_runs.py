"""Score M1 run outputs against the controlled ground truth.

    python score_runs.py work/m1_v41/vllm_run1 [work/m1_v41/vllm_run2 ...] [--out score.json]

Each run directory holds <pair_id>/m1.json (written by run_pairs.py, or any
m1.json with the same keys, e.g. a skill run). Pairs without m1.json are
reported as not run. With two or more run directories, run-to-run
consistency is reported as well. The model is never called.
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

DATA = Path(__file__).resolve().parent
sys.path.insert(0, str(DATA.parents[1]))
from normalize import row as normalize_row  # noqa: E402

COMPS = (("A", "A"), ("B", "B_schema"))  # (ground-truth key, m1.json component)


def _num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def load_truth():
    lines = (DATA / "ground_truth" / "expected.jsonl").read_text(encoding="utf-8").splitlines()
    return {r["pair_id"]: r for r in map(json.loads, lines)}


def expected_status(e):
    if e["A"] is None or e["B"] is None:
        return "unknown"
    defects = e["A"]["edit_ops"] + e["B"]["edit_ops"] + (e["instance"].get("invalid") or 0)
    if defects:
        return "fail"
    return "unknown" if e["instance"].get("status") == "unknown" else "pass"


def score_pair(truth, m1):
    e = truth["expected"]
    out = {"pair_id": truth["pair_id"], "op": e["op"], "label": e["label"],
           "expected_status": expected_status(e)}
    if m1 is None:
        out["ran"] = False
        return out
    r = normalize_row(m1)
    out.update(ran=True, observed_status=r["status"])
    for gt_key, comp in COMPS:
        exp, obs = e[gt_key], r[comp]
        c = {"observed_null": not _num(obs.get("score"))}
        fp, fn = obs.get("fp"), obs.get("fn")
        c["observed"] = {"fp": fp, "fn": fn}
        if exp is None or not (_num(fp) and _num(fn)):
            c["detection"] = None  # truth unknown (clip) or output lacks counts
        else:
            want, got = exp["edit_ops"], fp + fn
            c["expected"] = {"fp": exp["fp"], "fn": exp["fn"]}
            c["detection"] = ("hit" if want and got else "miss" if want else
                              "false_alarm" if got else "correct_reject")
            c["exact_count"] = (fp == exp["fp"] and fn == exp["fn"])
            c["edit_ops_diff"] = got - want
        out[comp] = c
    exp_inv = e["instance"].get("invalid")
    obs_inv = r["B_instance"].get("invalid")
    out["B_instance"] = {"expected_invalid": exp_inv, "observed_invalid": obs_inv,
                         "observed_unknown": r["B_instance"].get("unknown")}
    return out


def summarize(rows):
    ran = [r for r in rows if r["ran"]]
    s = {"pairs": len(rows), "ran": len(ran)}
    s["status_confusion"] = {f"{k[0]}->{k[1]}": v for k, v in sorted(
        Counter((r["expected_status"], r["observed_status"]) for r in ran).items())}
    s["status_agreement"] = (sum(r["expected_status"] == r["observed_status"] for r in ran) / len(ran)
                             if ran else None)
    for _, comp in COMPS:
        cs = [r[comp] for r in ran if r[comp]["detection"]]
        d = Counter(c["detection"] for c in cs)
        pos, neg = d["hit"] + d["miss"], d["false_alarm"] + d["correct_reject"]
        s[comp] = {
            "scored": len(cs), "detection": dict(d),
            "sensitivity": d["hit"] / pos if pos else None,       # defect pairs flagged
            "false_alarm_rate": d["false_alarm"] / neg if neg else None,  # clean pairs flagged
            "exact_count_rate": sum(c["exact_count"] for c in cs) / len(cs) if cs else None,
            "median_abs_edit_ops_diff": statistics.median(abs(c["edit_ops_diff"]) for c in cs) if cs else None,
            "null_rate": sum(r[comp]["observed_null"] for r in ran) / len(ran) if ran else None,
        }
    return s


def by_op(rows):
    groups = defaultdict(list)
    for r in rows:
        groups[r["op"]].append(r)
    table = {}
    for op, rs in sorted(groups.items()):
        ran = [r for r in rs if r["ran"]]
        table[op] = {"pairs": len(rs), "ran": len(ran),
                     "status_agreement": (sum(r["expected_status"] == r["observed_status"] for r in ran)
                                          / len(ran)) if ran else None,
                     "expected_status": Counter(r["expected_status"] for r in rs).most_common(1)[0][0]}
    return table


def consistency(per_run):
    """Across runs: share of pairs with identical status, and edit_ops spread per component."""
    pair_ids = set.intersection(*({r["pair_id"] for r in rows if r["ran"]} for rows in per_run))
    index = [{r["pair_id"]: r for r in rows} for rows in per_run]
    same_status = sum(len({ix[p]["observed_status"] for ix in index}) == 1 for p in pair_ids)
    out = {"pairs_in_all_runs": len(pair_ids),
           "identical_status_rate": same_status / len(pair_ids) if pair_ids else None}
    for _, comp in COMPS:
        spreads = []
        for p in pair_ids:
            vals = [ix[p][comp]["observed"]["fp"] + ix[p][comp]["observed"]["fn"] for ix in index
                    if _num(ix[p][comp]["observed"]["fp"]) and _num(ix[p][comp]["observed"]["fn"])]
            if len(vals) == len(index):
                spreads.append(max(vals) - min(vals))
        out[comp] = {"pairs": len(spreads),
                     "identical_edit_ops_rate": sum(s == 0 for s in spreads) / len(spreads) if spreads else None,
                     "max_spread": max(spreads) if spreads else None}
    return out


def score_dir(run_dir, truth):
    rows = []
    for pid, t in sorted(truth.items()):
        p = run_dir / pid / "m1.json"
        rows.append(score_pair(t, json.loads(p.read_text(encoding="utf-8")) if p.is_file() else None))
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("runs", nargs="+", type=Path, help="run directories (one per repeat)")
    ap.add_argument("--out", type=Path, help="write full report JSON here")
    a = ap.parse_args(argv)
    truth = load_truth()
    per_run = [score_dir(d, truth) for d in a.runs]
    report = {"runs": [str(d) for d in a.runs],
              "per_run": [{"summary": summarize(rows), "by_op": by_op(rows), "pairs": rows}
                          for rows in per_run]}
    if len(per_run) > 1:
        report["consistency"] = consistency(per_run)
    if a.out:
        a.out.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    brief = {"runs": report["runs"], "summary": [r["summary"] for r in report["per_run"]]}
    if "consistency" in report:
        brief["consistency"] = report["consistency"]
    print(json.dumps(brief, ensure_ascii=False, indent=1))
    return report


if __name__ == "__main__":
    main()
