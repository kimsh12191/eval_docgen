"""M1 pipeline command line.

Every input becomes a list of (source, generated) pairs and goes through the
same code; when the run finishes, <out>/report.html shows each pair's scores
next to its images.

  python -m pipelines.m1_semantic run --src a.png --cand b.png --out work/one
  python -m pipelines.m1_semantic run --src-dir sources/ --cand-dir generated/ --out work/batch
  python -m pipelines.m1_semantic run --pairs data/pairs.jsonl [--ids P1,P2 | --ids-file list.txt] --out work/run1
  python -m pipelines.m1_semantic report --out work/run1        (rebuild report.html only)

Generated documents may be PNG or HTML; HTML is rendered to PNG first.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import pairs as P
from .report import render
from .runner import run_pairs

BACKENDS = ("subagent_relay", "anthropic_api", "openai_compatible")


def _pairs(a) -> list[P.Pair]:
    given = [bool(a.src or a.cand), bool(a.src_dir or a.cand_dir), bool(a.pairs)]
    if sum(given) != 1:
        raise SystemExit("give exactly one of: --src/--cand, --src-dir/--cand-dir, --pairs")
    if a.pairs:
        items = P.from_jsonl(a.pairs)
    elif a.src_dir or a.cand_dir:
        if not (a.src_dir and a.cand_dir):
            raise SystemExit("--src-dir and --cand-dir go together")
        items = P.from_dirs(a.src_dir, a.cand_dir)
    else:
        if not (a.src and a.cand):
            raise SystemExit("--src and --cand go together")
        items = P.single(a.src, a.cand, a.pair_id)
    ids = [i for i in (a.ids or "").split(",") if i] + (P.read_ids(a.ids_file) if a.ids_file else [])
    return P.select(items, ids)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m pipelines.m1_semantic", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    r = sub.add_parser("run", help="measure M1 for one pair, two folders or a pair list")
    r.add_argument("--src", nargs="+", help="source page images, in page order")
    r.add_argument("--cand", nargs="+", help="generated pages (PNG or HTML), in page order")
    r.add_argument("--pair-id", default="pair", help="name for a single pair (default: pair)")
    r.add_argument("--src-dir", type=Path, help="folder of source documents")
    r.add_argument("--cand-dir", type=Path, help="folder of generated documents")
    r.add_argument("--pairs", type=Path, help="pairs.jsonl")
    r.add_argument("--ids", help="comma-separated pair IDs to run")
    r.add_argument("--ids-file", type=Path, help="file with one pair ID per line")
    r.add_argument("--backend", choices=BACKENDS, default="subagent_relay")
    r.add_argument("--out", type=Path, required=True, help="one folder per model/setting/repeat")

    rp = sub.add_parser("report", help="rebuild <out>/report.html from an existing run")
    rp.add_argument("--out", type=Path, required=True)

    a = ap.parse_args(argv)
    if a.cmd == "run":
        summary = run_pairs(_pairs(a), a.out, a.backend)
        print(f"report: {render(a.out)}")
        return 1 if summary["failed"] else 0
    print(f"report: {render(a.out)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
