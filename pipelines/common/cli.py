"""Command line shared by the metric pipelines.

  python -m pipelines.<metric> run --src-dir src/ --gen-dir gen/ --out work/run1
  python -m pipelines.<metric> run --src-dir src/ --gen-dir gen/ --ids-file smoke.txt --out work/smoke
  python -m pipelines.<metric> report --out work/run1        (rebuild report.html only)

A generated document is paired with the source of the same name. Sources are
images; generated documents are images or HTML (HTML is rendered to PNG only
when the document has no image). When the run finishes, <out>/report.html
shows each pair's result next to its images.
"""
from __future__ import annotations

import argparse
from pathlib import Path
from typing import Callable

from . import pairs as P
from .runner import run_pairs

BACKENDS = ("subagent_relay", "anthropic_api", "openai_compatible")


def _pairs(a) -> list[P.Pair]:
    items = P.from_dirs(a.src_dir, a.gen_dir)
    ids = [i for i in (a.ids or "").split(",") if i] + (P.read_ids(a.ids_file) if a.ids_file else [])
    return P.select(items, ids)


def main(prog: str, title: str, measure: Callable[[Path, str], dict], result_file: str,
         render: Callable[[Path], Path], argv=None) -> int:
    ap = argparse.ArgumentParser(prog=prog, description=f"{title}\n\n{__doc__}",
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    r = sub.add_parser("run", help="measure every source/generated pair in two folders")
    r.add_argument("--src-dir", type=Path, required=True, help="folder of source documents (images)")
    r.add_argument("--gen-dir", type=Path, required=True, help="folder of generated documents (images or HTML)")
    r.add_argument("--ids", help="only these document names, comma-separated")
    r.add_argument("--ids-file", type=Path, help="only the document names listed in this file, one per line")
    r.add_argument("--backend", choices=BACKENDS, default="subagent_relay")
    r.add_argument("--out", type=Path, required=True, help="one folder per model/setting/repeat")

    rp = sub.add_parser("report", help="rebuild <out>/report.html from an existing run")
    rp.add_argument("--out", type=Path, required=True)

    a = ap.parse_args(argv)
    if a.cmd == "run":
        try:
            pairs = _pairs(a)
        except ValueError as e:
            raise SystemExit(f"input error: {e}")
        summary = run_pairs(pairs, a.out, a.backend, measure, result_file)
        print(f"report: {render(a.out)}")
        return 1 if summary["failed"] else 0
    print(f"report: {render(a.out)}")
    return 0
