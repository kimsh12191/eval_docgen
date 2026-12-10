"""Compatibility entry point for the former docgen-eval M1 path.
Canonical implementation lives in the independent docgen-m1-semantic skill.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'skills' / 'docgen-m1-semantic' / 'scripts'))
from semantic_calculator import *  # noqa: F401,F403,E402

if __name__ == '__main__':
    main()
