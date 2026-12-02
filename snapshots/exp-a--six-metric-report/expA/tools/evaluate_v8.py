"""v8 A부: 짝짓기 v8 + 새 판독(v5 지시문), 선 검출 v8 로 v7 가설을 다시 판정 (docs/expA_v8_design.md A1·A2).

    python expA/tools/evaluate_v8.py --reads expA/reads_v8 --key expA/reads_v8/key.json --output expA/results_v8.json
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import evaluate_v7 as E
import structure
from fidelity_v8 import score as score_v8


def v8(reference, candidate, form=""):
    r = score_v8(reference, candidate, form)
    counts = {}
    for d in r["details"]:
        k = "preserved" if d["candidate"] is not None else "missing"
        counts[k] = counts.get(k, 0) + 1
    r["field_counts"] = counts
    return r


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--reads", type=Path, required=True)
    p.add_argument("--key", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    E.fidelity = v8                 # 짝짓기 v8
    structure.LINES = "v8"          # 선 검출 v8
    F = E.fidelity_part(a.reads, E.load(a.key))
    R, D, T = E.robust_part(), E.diversity_part(), E.table_part()
    V = E.verdicts(F, R, D, T)
    g = lambda f, n: T[f][n]["G"]
    V["T-H5"] = {**{f"{f}/{n}": g(f, n) for f in E.TABLE_FORMS for n in ("lightlines2", "watermark2")},
                 "pass": all(g(f, n) is not None and g(f, n) >= .95 for f in E.TABLE_FORMS for n in ("lightlines2", "watermark2"))}
    keep = [k for k in V if k.startswith(("F-", "T-"))]
    for k in keep:
        x = V[k]
        print(f"{k:22s} {'PASS' if x.get('pass') else ('-' if 'pass' not in x else 'FAIL')}  "
              + json.dumps({i: j for i, j in x.items() if i not in ('pass', 'per_case')}, ensure_ascii=False, default=str)[:700])
    a.output.write_text(json.dumps({"verdicts": {k: V[k] for k in keep}, "fidelity": F, "table": T},
                                   ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
