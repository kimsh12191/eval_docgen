"""M2 Local pipeline command line. See pipelines/common/cli.py for the options."""
from __future__ import annotations

import sys

from ..common import cli
from .driver import run
from .report import render


def main(argv=None) -> int:
    return cli.main("python -m pipelines.m2_local", "M2 Local: region layout and physical cells preserved?",
                    run, "m2.json", render, argv)


if __name__ == "__main__":
    sys.exit(main())
