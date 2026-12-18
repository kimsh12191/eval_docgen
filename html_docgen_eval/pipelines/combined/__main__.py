"""Run M1, M2 and M3 over the same pairs in one go; one report per metric and one combined report.

  python -m pipelines.combined run --src-dir dataset_v3/src --gen-dir dataset_v3/gen \\
      --ids-file dataset_v3/subsets/smoke.txt --truth dataset_v3/comparison.html --out work/combined_smoke
  python -m pipelines.combined run ... --metrics m1,m3 --out ...     (only these)
  python -m pipelines.combined report --out work/combined_smoke     (rebuild the four reports)
  python -m pipelines.combined status --out work/combined_smoke     (where each metric stands)

Writes
  <out>/m1, <out>/m2, <out>/m3   ordinary metric run folders, each with its report.html
                                 (python -m pipelines.m2_local report --out <out>/m2 works on them)
  <out>/combined.html            every pair's results of all metrics on one screen
  <out>/combined.json            the metrics asked for and the ground truth file (read by `report`)

The metrics run side by side, and inside each, pairs and a stage's calls run in parallel as in a
single-metric run. All of them share one limit: at most run.max_concurrent_requests model requests are in flight
at once (adapter.py), so the server sees the same load as a single-metric run; running the metrics
side by side fills the slots one metric leaves idle (a stage with one call, a pair rendering). With
run.max_concurrent_requests 1 the calls still go one at a time. Log lines carry the metric (m1 P0002 S_src_p1 ...).
combined.html is rebuilt whenever a metric ends, so it can be opened while the run goes on (metrics
not finished yet show as 대기). Re-running the same command resumes: pairs with a result are
skipped. Settings come from pipelines/config.json and --config, as for a single metric.
"""
from __future__ import annotations

import argparse
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from ..common import cli, config as C, progress, status
from ..common.progress import say
from ..common.runner import run_pairs
from . import build
from .metrics import METRICS, parse


def _render_all(out: Path, keys: list[str], truth: Path | None) -> None:
    for k in keys:
        if (out / k / "inputs.jsonl").is_file():
            print(f"{k} report: {METRICS[k].render(out / k)}")
    print(f"combined report: {build.render(out, truth)}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m pipelines.combined", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run", help="measure every pair with each metric, then write all reports")
    cli.add_run_args(r)
    r.add_argument("--metrics", help="comma-separated, in run order (default m1,m2,m3)")
    r.add_argument("--truth", type=Path, help="ground truth: dataset_v3/comparison.html or its data JSON")
    rp = sub.add_parser("report", help="rebuild every metric's report.html and combined.html")
    rp.add_argument("--out", type=Path, required=True)
    rp.add_argument("--truth", type=Path, help="overrides the ground truth recorded by run")
    st = sub.add_parser("status", help="where each metric of a combined run stands")
    st.add_argument("--out", type=Path, required=True)
    st.add_argument("--no-server", action="store_true", help="do not ask the vLLM server for its load")
    a = ap.parse_args(argv)
    out = a.out.resolve()

    if a.cmd == "status":
        keys = build.read_manifest(out).get("metrics") or list(METRICS)
        for k in keys:
            print(f"===== {k} =====")
            if (out / k / "inputs.jsonl").is_file():
                print(status.summarize(out / k, METRICS[k].result_file, server=not a.no_server))
            else:
                print("not started")
        return 0
    if a.cmd == "report":
        _render_all(out, list(METRICS), a.truth)
        return 0

    try:
        keys = parse(a.metrics)
        cfg = C.load(a.config, a.backend)
        pairs = cli.pairs_of(a)
        if a.truth:
            build.load_truth(a.truth)              # a bad truth file fails now, not after hours of runs
    except ValueError as e:
        raise SystemExit(f"input error: {e}")
    build.write_manifest(out, keys, a.truth)
    rendering = threading.Lock()                   # combined.html is rebuilt by whichever metric ends

    def run_one(k: str) -> str | None:
        met = METRICS[k]
        progress.tag(out / k, k)

        def log(msg: str) -> None:
            say(f"{k} {msg}")

        log(f"===== {met.title} =====")
        problem = None
        try:
            summary = run_pairs(pairs, out / k, cfg, met.measure, met.result_file, log=log)
            if summary["failed"]:
                problem = f"{k}: {len(summary['failed'])} pairs failed"
        except ValueError as e:                    # e.g. the folder holds a run with other settings
            problem = f"{k}: {e}"
            log(f"ERROR {e}")
        if (out / k / "inputs.jsonl").is_file():
            log(f"report: {met.render(out / k)}")
        with rendering:
            log(f"combined report: {build.render(out)}")
        return problem

    with ThreadPoolExecutor(max_workers=len(keys)) as pool:
        failed = [p for p in pool.map(run_one, keys) if p]
    if failed:
        print("failures: " + "; ".join(failed))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
