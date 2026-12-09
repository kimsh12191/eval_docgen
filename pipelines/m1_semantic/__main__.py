"""M1 pipeline command line.

One pair and a whole dataset go through the same code (a single pair is a
dataset of size 1):

  run    python -m pipelines.m1_semantic run --src a.png --cand b.png --out work/one
         python -m pipelines.m1_semantic run --dataset <dir> [--subset smoke | --ids P0001,P0002] --out work/run1
  check  python -m pipelines.m1_semantic check --dataset <dir>
  score  python -m pipelines.m1_semantic score --dataset <dir> work/run1 [work/run2 ...] [--report work/report.md]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .dataset import Dataset
from .report import render
from .runner import run_dataset
from .scoring import score

BACKENDS = ("subagent_relay", "anthropic_api", "openai_compatible")


def _dataset(a) -> Dataset:
    if a.dataset:
        ds = Dataset.load(a.dataset)
        ids = [i for i in (a.ids or "").split(",") if i] if getattr(a, "ids", None) else None
        return ds.select(ids=ids, subset=getattr(a, "subset", None))
    if getattr(a, "src", None) and getattr(a, "cand", None):
        return Dataset.single(a.src, a.cand, a.pair_id)
    raise SystemExit("give --dataset DIR, or --src and --cand")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m pipelines.m1_semantic", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    r = sub.add_parser("run", help="run the pipeline (one pair or a dataset)")
    r.add_argument("--dataset", type=Path)
    r.add_argument("--subset", help="name of a file in <dataset>/subsets/ (without .txt)")
    r.add_argument("--ids", help="comma-separated pair IDs")
    r.add_argument("--src", nargs="+", help="source page images (single pair)")
    r.add_argument("--cand", nargs="+", help="candidate page images (single pair)")
    r.add_argument("--pair-id", default="pair", help="ID for a single pair (default: pair)")
    r.add_argument("--backend", choices=BACKENDS, default="subagent_relay")
    r.add_argument("--out", type=Path, required=True, help="one folder per model/setting/repeat")

    c = sub.add_parser("check", help="verify dataset images (and checksums if present)")
    c.add_argument("--dataset", type=Path, required=True)

    s = sub.add_parser("score", help="compare run folders with the dataset ground truth")
    s.add_argument("--dataset", type=Path, required=True)
    s.add_argument("runs", nargs="+", type=Path, help="run folders (repeats of one setting)")
    s.add_argument("--report", type=Path, help="Markdown report path (default: <first run>/report.md)")
    s.add_argument("--json", type=Path, help="full scoring JSON (default: next to the report as score.json)")

    a = ap.parse_args(argv)
    if a.cmd == "run":
        summary = run_dataset(_dataset(a), a.out, a.backend)
        return 1 if summary["failed"] else 0
    if a.cmd == "check":
        print(Dataset.load(a.dataset).check())
        return 0
    if a.cmd == "score":
        ds = Dataset.load(a.dataset)
        truth = ds.truth()
        if truth is None:
            raise SystemExit(f"{a.dataset} has no ground_truth/expected.jsonl")
        result = score(truth, a.runs)
        report_path = a.report or a.runs[0] / "report.md"
        json_path = a.json or report_path.with_name("score.json")
        report_path.parent.mkdir(parents=True, exist_ok=True)
        json_path.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
        report_path.write_text(render(result, ds.name, report_path, ds.viewer()), encoding="utf-8")
        print(f"report: {report_path}\nscores: {json_path}")
        return 0


if __name__ == "__main__":
    sys.exit(main())
