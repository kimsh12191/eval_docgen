"""M1 Semantic pipeline command line. See pipelines/common/cli.py for the options."""
from __future__ import annotations

import sys

from ..common import cli
from .driver import run
from .report import render


def main(argv=None) -> int:
    return cli.main("python -m pipelines.m1_semantic", "M1 Semantic: business fields and relations preserved?",
                    run, "m1.json", render, argv)


if __name__ == "__main__":
    sys.exit(main())
