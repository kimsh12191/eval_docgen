"""Parity: the Python calculator reproduces the 84 frozen research results of the JavaScript engine.

Same cases as skills/docgen-m3-global/scripts/replay_expanded_v4.cjs
(experiments/EVALUATION/m3_gpt_v4/expanded_v4): 24 natural pairs and 5 x 12 controlled edits.
"""
import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))
from pipelines.m3_global import calc  # noqa: E402

RES = REPO / "experiments" / "EVALUATION" / "m3_gpt_v4" / "expanded_v4"
TOL = 1e-12


def _load(rel):
    return json.loads((RES / rel).read_text(encoding="utf-8-sig"))


def same(x, y, path="$"):
    if isinstance(x, bool) or isinstance(y, bool):
        return None if x is y else path
    if isinstance(x, (int, float)) and isinstance(y, (int, float)):
        return None if abs(x - y) <= TOL else f"{path}: {x} != {y}"
    if isinstance(x, dict) and isinstance(y, dict):
        if list(x) != list(y):
            return f"{path}: keys {list(x)} != {list(y)}"
        return next((d for k in x if (d := same(x[k], y[k], f"{path}.{k}"))), None)
    if isinstance(x, list) and isinstance(y, list):
        if len(x) != len(y):
            return f"{path}: length {len(x)} != {len(y)}"
        return next((d for i, (a, b) in enumerate(zip(x, y)) if (d := same(a, b, f"{path}[{i}]"))), None)
    return None if x == y else f"{path}: {x!r} != {y!r}"


def _cases():
    obs, exp = _load("natural_observations.json"), _load("natural_results.json")["rows"]
    assert len(obs["cases"]) == 24 and len(exp) == 24
    for c, e in zip(obs["cases"], exp):
        assert c["id"] == e["id"]
        yield c["id"], obs["docs"][c["reference"]], obs["docs"][c["candidate"]], e["result"]
    for name in ("health", "building", "family", "tax", "gov"):
        p = _load(f"controlled/{name}.json")
        assert len(p["rows"]) == 12
        for r in p["rows"]:
            yield r["id"], p["reference"], r["document"], r["result"]


CASES = list(_cases())


def test_denominator():
    assert len(CASES) == 84


@pytest.mark.parametrize("case", CASES, ids=[c[0] for c in CASES])
def test_matches_frozen_result(case):
    _, ref, cand, expected = case
    assert same(calc.compare(ref, cand), expected) is None


def test_invalid_inputs():
    page = {"width": 100, "height": 100, "scope": "p1", "complete_scope": True,
            "regions": [{"role": "a", "evidence": "x", "bbox": [0, 0, 50, 50]}]}
    with pytest.raises(ValueError, match="bad bbox"):
        calc.compare(page, {**page, "regions": [{"role": "a", "evidence": "x", "bbox": [0, 0, 150, 50]}]})
    with pytest.raises(ValueError, match="scope mismatch"):
        calc.compare(page, {**page, "scope": "p2"})
    r = calc.compare(page, {**page, "regions": [{"role": "a", "evidence": "", "bbox": [0, 0, 50, 50]}]})
    assert r["status"] == "partial" and r["coverage"]["unknown_candidate"] == ["a"] and r["A"]["score"] is None
