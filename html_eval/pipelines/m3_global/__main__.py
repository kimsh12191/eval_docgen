"""M3 Global pipeline command line. See pipelines/common/cli.py for the options."""
from __future__ import annotations

import sys

from ..common import cli
from .driver import run
from .report import render


def main(argv=None) -> int:
    return cli.main("python -m pipelines.m3_global", "M3 Global: page position and relative layout of regions preserved?",
                    run, "m3.json", render, argv)


if __name__ == "__main__":
    sys.exit(main())
