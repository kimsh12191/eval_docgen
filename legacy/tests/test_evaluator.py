"""Discover active calculator tests from the repository's public test command."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "legacy/code/docgen_eval_scripts"))


def load_tests(loader, tests, pattern):
    directory = Path(__file__).parent / "unit"
    return loader.discover(str(directory), pattern="test_*.py", top_level_dir=str(directory))
