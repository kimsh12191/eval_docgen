"""Parity: the Python calculators reproduce the saved outputs of the research JavaScript engines.

Sources (inputs and outputs saved by the research runs, experiments/EVALUATION/m2_gpt_v4):
  A  results/visual_pilot.json (13 image regions + 6 fixtures), results/generation_batch_0*.json (24)
  B  irregular_structure/results.json (25 controls, 24 generations, 31 mutations), tests.json (regular100)
"""
import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))
from pipelines.m2_local import calc  # noqa: E402

RES = REPO / "experiments" / "EVALUATION" / "m2_gpt_v4"
TOL = 1e-12


def _load(rel):
    return json.loads((RES / rel).read_text(encoding="utf-8"))


def same(x, y, path="$"):
    """Deep equality with float tolerance; returns the first differing path or None."""
    if isinstance(x, bool) or isinstance(y, bool):
        return None if x is y else path
    if isinstance(x, (int, float)) and isinstance(y, (int, float)):
        return None if abs(x - y) <= TOL else f"{path}: {x} != {y}"
    if isinstance(x, dict) and isinstance(y, dict):
        if set(x) != set(y):
            return f"{path}: keys {sorted(set(x) ^ set(y))}"
        for k in x:
            d = same(x[k], y[k], f"{path}.{k}")
            if d:
                return d
        return None
    if isinstance(x, list) and isinstance(y, list):
        if len(x) != len(y):
            return f"{path}: length {len(x)} != {len(y)}"
        for i, (a, b) in enumerate(zip(x, y)):
            d = same(a, b, f"{path}[{i}]")
            if d:
                return d
        return None
    return None if x == y else f"{path}: {x!r} != {y!r}"


def _a_cases():
    vp = _load("results/visual_pilot.json")
    rows = [("visual", r) for r in vp["visual"]] + [("fixture", r) for r in vp["fixtures"]]
    for n in (1, 2, 3):
        rows += [("generation", r) for r in _load(f"results/generation_batch_0{n}.json")["rows"]]
    return [pytest.param(r, id=f"{kind}:{r['id']}") for kind, r in rows if r.get("a") and r.get("A")]


def _b_cases():
    ir = _load("irregular_structure/results.json")
    rows = [(k, r) for k in ("controls", "generation", "mutations") for r in ir[k]]
    reg = _load("irregular_structure/tests.json")["regular100"]
    rows.append(("tests", {"id": "regular100", "a": reg["a"], "b": reg["b"],
                           "alignment": reg["result"].get("alignment"), "result": reg["result"]}))
    return [pytest.param(r, id=f"{kind}:{r['id']}") for kind, r in rows]


A_CASES, B_CASES = _a_cases(), _b_cases()


def test_case_counts():
    # 43 A rows minus 4 without A input (3 B-only fixtures, 1 unread region left partial)
    assert len(A_CASES) == 39 and len(B_CASES) == 81


@pytest.mark.parametrize("row", A_CASES)
def test_A_matches_research_engine(row):
    got = calc.semantic(*row["a"], **row.get("a_options", {}))
    assert same(got, row["A"]) is None, same(got, row["A"])


@pytest.mark.parametrize("row", B_CASES)
def test_B_matches_research_engine(row):
    got = calc.compare(row["a"], row["b"], row["alignment"])
    assert same(got, row["result"]) is None, same(got, row["result"])


def test_B_refuses_unresolved_axes_and_bad_input():
    grid = {"grid": [["a", "b"]], "x_edges": [0, 1, 2], "y_edges": [0, 1]}
    assert calc.compare(grid, grid, None) == {"status": "axis_correspondence_unresolved", "score": None}
    same_axes = {"x": {"ref": [0, 1, 2], "cand": [0, 1, 2]}, "y": {"ref": [0, 1], "cand": [0, 1]}, "evidence": "e"}
    assert calc.compare(grid, grid, same_axes)["score"] == 1
    with pytest.raises(ValueError, match="nonrectangular"):
        calc.compare({"grid": [["a", "b", "a"]], "x_edges": [0, 1, 2, 3], "y_edges": [0, 1]}, grid,
                     {"x": {"ref": [0, 1, 2, 3], "cand": [0, 1, 3]}, "y": {"ref": [0, 1], "cand": [0, 1]},
                      "evidence": "e"})
    assert calc.compare({"kind": "non_grid"}, grid, same_axes)["status"] == "representation_changed"


def test_A_withholds_incomplete_and_unmatched():
    a = {"frame": [0, 0, 10, 10], "anchor_kind": "k", "nodes": [{"id": "x", "p": [1, 1]}]}
    b = {"frame": [0, 0, 10, 10], "anchor_kind": "k", "nodes": [{"id": "y", "p": [1, 1]}]}
    assert calc.semantic(a, a, complete=False)["score"] is None
    assert calc.semantic(a, b)["status"] == "not_comparable"
