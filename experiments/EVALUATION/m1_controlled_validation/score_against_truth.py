"""Metric validation: does M1 find the defects we planted? (no model calls)

Not part of measuring M1. The pipeline measures source/generated pairs; this
script checks the measurement itself on a dataset whose manipulations are
known (ground_truth/expected.jsonl), e.g. pipelines/m1_semantic/datasets/controlled_v41.

    python experiments/EVALUATION/m1_controlled_validation/score_against_truth.py \
        --truth pipelines/m1_semantic/datasets/controlled_v41/ground_truth/expected.jsonl \
        work/v41_run1 [work/v41_run2 ...] --out work/v41_validation.json

Each run directory is a pipeline --out folder (<pair_id>/m1.json). With two or
more run directories (repeats), run-to-run consistency is added.
"""
from __future__ import annotations

import json
import statistics
from collections import Counter, defaultdict
from pathlib import Path

import argparse
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from pipelines.m1_semantic.normalize import row as normalize_row  # noqa: E402

COMPS = (("A", "A"), ("B", "B_schema"))  # (ground-truth key, m1.json component)


def _num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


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


def score(truth: dict, run_dirs: list[Path]) -> dict:
    per_run = [score_dir(Path(d), truth) for d in run_dirs]
    report = {"runs": [str(d) for d in run_dirs],
              "per_run": [{"summary": summarize(rows), "by_op": by_op(rows), "pairs": rows}
                          for rows in per_run]}
    if len(per_run) > 1:
        report["consistency"] = consistency(per_run)
    return report


def load_truth(path: Path) -> dict:
    rows = [json.loads(l) for l in Path(path).read_text(encoding="utf-8").splitlines() if l.strip()]
    return {r["pair_id"]: r for r in rows}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--truth", type=Path, required=True)
    ap.add_argument("runs", nargs="+", type=Path)
    ap.add_argument("--out", type=Path)
    a = ap.parse_args(argv)
    result = score(load_truth(a.truth), a.runs)
    if a.out:
        a.out.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    brief = {"runs": result["runs"], "summary": [r["summary"] for r in result["per_run"]],
             "by_op": [r["by_op"] for r in result["per_run"]]}
    if "consistency" in result:
        brief["consistency"] = result["consistency"]
    print(json.dumps(brief, ensure_ascii=False, indent=1))
    return result


if __name__ == "__main__":
    main()
