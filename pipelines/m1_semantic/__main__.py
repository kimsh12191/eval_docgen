"""M1 pipeline command line.

Give a folder of source documents and a folder of generated documents; a
generated document is paired with the source of the same name. Every pair goes
through the same code, and when the run finishes <out>/report.html shows each
pair's scores next to its images.

  python -m pipelines.m1_semantic run --src-dir src/ --gen-dir gen/ --out work/run1
  python -m pipelines.m1_semantic run --src-dir src/ --gen-dir gen/ --ids-file smoke.txt --out work/smoke
  python -m pipelines.m1_semantic report --out work/run1        (rebuild report.html only)

Sources are images. Generated documents are images or HTML; HTML is rendered
to PNG only when the document has no image.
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
    items = P.from_dirs(a.src_dir, a.gen_dir)
    ids = [i for i in (a.ids or "").split(",") if i] + (P.read_ids(a.ids_file) if a.ids_file else [])
    return P.select(items, ids)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m pipelines.m1_semantic", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    r = sub.add_parser("run", help="measure M1 for every source/generated pair in two folders")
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
        summary = run_pairs(pairs, a.out, a.backend)
        print(f"report: {render(a.out)}")
        return 1 if summary["failed"] else 0
    print(f"report: {render(a.out)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
