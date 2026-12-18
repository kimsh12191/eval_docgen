"""Stage instructions, answer checks and the boundary-pair lattice (no model calls)."""
import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))
from pipelines.m2_local import calc, checks, lattice, prompts  # noqa: E402

RES = REPO / "experiments" / "EVALUATION" / "m2_gpt_v4"


# --- instructions ----------------------------------------------------------------------------

def test_prompts_fill_every_placeholder():
    lay = {"regions": [{"id": "R1", "page": 1, "kind": "table", "role": "인적사항", "bbox": [0, 0, 500, 500]}]}
    read = {"frame": [0, 0, 1000, 1000], "labels": [{"id": "l1", "text": "성명", "p": [10, 10]}],
            "grid": {"kind": "grid", "grid": [["a"]], "x_edges": [0, 1000], "y_edges": [0, 1000]}}
    texts = [prompts.layout(1, 1), prompts.region("인적사항", "table"),
             prompts.pair_regions(lay, {"R1": read}, lay, {"R1": read}),
             prompts.align_region("인적사항", read, read),
             prompts.verify(["source R1", "generated R1"], [("q1", "statement")])]
    assert all("{{" not in t for t in texts)
    assert '"labels":["성명"]' in texts[2] and "1x1 grid" in texts[2]
    assert "col 0 (lines 0-1): 성명" in texts[3] and "0@0, 1@1000" in texts[3]
    assert prompts.PROMPT_VERSION.startswith("m2p-")


# --- answer checks ---------------------------------------------------------------------------

def test_layout_check_clamps_and_rejects():
    ok = checks.layout({"complete": True, "regions": [
        {"id": "R1", "kind": "table", "role": "r", "bbox": [-5, 10, 1010, 300]}]}, page=2)
    assert ok["regions"][0]["bbox"] == [0.0, 10.0, 1000.0, 300.0]
    assert ok["regions"][0]["id"] == "p2-R1" and ok["regions"][0]["page"] == 2
    with pytest.raises(checks.CheckError, match="bad region id"):
        checks.layout({"regions": [{"id": "p1-R1", "kind": "table", "bbox": [0, 0, 1, 1]}]}, page=1)
    with pytest.raises(checks.CheckError, match="more than once"):
        checks.layout({"regions": [{"id": "R1", "kind": "kv", "bbox": [0, 0, 1, 1]}] * 2}, page=1)


def test_lines_and_merged_cells_round_trip_every_research_grid():
    """Any lattice the research runs recorded is expressed exactly by lines + merged cells."""
    grids = []
    for path in RES.rglob("*.json"):
        try:
            stack = [json.loads(path.read_text(encoding="utf-8-sig"))]
        except ValueError:
            continue
        while stack:
            x = stack.pop()
            if isinstance(x, dict):
                if isinstance(x.get("grid"), list) and x["grid"] and isinstance(x["grid"][0], list) and "x_edges" in x:
                    grids.append(x)
                stack += list(x.values())
            elif isinstance(x, list):
                stack += x
    assert len(grids) > 100
    for t in grids:
        try:
            boxes = calc.validate(t)
        except ValueError:
            continue                                   # recorded invalid on purpose
        rebuilt = checks.grid_from_merges(t["x_edges"], t["y_edges"], checks.merges_from_grid(t["grid"]))
        assert sorted(calc.validate({**t, "grid": rebuilt}).values()) == sorted(boxes.values())


def test_overlapping_merges_make_the_grid_unknown():
    read = checks.region({"truncated": False, "frame": [0, 0, 1000, 1000], "labels": [],
                          "grid": {"kind": "grid", "x_edges": [0, 1, 2], "y_edges": [0, 1, 2],
                                   "merged": [[0, 0, 1, 0], [1, 0, 1, 1]]}})
    assert read["grid"]["kind"] == "unknown" and "overlaps" in read["grid"]["reason"]


def test_bad_grid_becomes_unknown_not_an_error():
    read = checks.region({"truncated": False, "frame": [0, 0, 1000, 1000], "labels": [],
                          "grid": {"kind": "grid", "grid": [["a", "b", "a"]], "x_edges": [0, 1, 2, 3],
                                   "y_edges": [0, 1]}})
    assert read["grid"]["kind"] == "unknown" and "nonrectangular" in read["grid"]["reason"]


def test_pairing_must_place_every_region_once():
    ok = checks.pairing({"pairs": [{"src": "R1", "gen": "R9"}], "unmatched_src": ["R2"], "unmatched_gen": [],
                         "ambiguous": []}, ["R1", "R2"], ["R9"])
    assert ok["pairs"][0]["gen"] == "R9"
    with pytest.raises(checks.CheckError, match="not placed"):
        checks.pairing({"pairs": [{"src": "R1", "gen": "R9"}]}, ["R1", "R2"], ["R9"])
    with pytest.raises(checks.CheckError, match="more than once"):
        checks.pairing({"pairs": [{"src": "R1", "gen": "R9"}, {"src": "R2", "gen": "R9"}]}, ["R1", "R2"], ["R9"])


def _read(grid):
    return {"labels": [{"id": "l1", "text": "a", "p": [1, 1]}], "grid": grid}


def test_alignment_without_evidence_or_grid_is_unresolved():
    g = {"kind": "grid", "grid": [["a"]], "x_edges": [0, 10], "y_edges": [0, 10]}
    no_ev = checks.alignment({"labels": [["l1", "l1"]], "axes": {"x": [[0, 0], [1, 1]], "y": [[0, 0], [1, 1]]}},
                             _read(g), _read(g))
    assert no_ev["axes"] is None and "evidence" in no_ev["axes_unresolved"]
    not_grid = checks.alignment({"labels": [], "axes": {"x": [], "y": [], "evidence": "e"}},
                                _read(g), _read({"kind": "non_grid"}))
    assert not_grid["axes"] is None
    with pytest.raises(checks.CheckError, match="out of range"):
        checks.alignment({"labels": [], "axes": {"x": [[0, 0], [5, 1]], "y": [[0, 0], [1, 1]], "evidence": "e"}},
                         _read(g), _read(g))


def test_verification_answers_must_cover_every_statement():
    import pytest
    from pipelines.common.stages import CheckError
    assert checks.answers({"answers": {"q1": "TRUE", "q2": {"answer": "unknown", "evidence": "blur"}}}, ["q1", "q2"]) == \
        {"q1": {"answer": "true", "evidence": ""}, "q2": {"answer": "unknown", "evidence": "blur"}}
    with pytest.raises(CheckError):
        checks.answers({"answers": {"q1": "TRUE", "q2": "maybe"}}, ["q1", "q2", "q3"])


# --- boundary pairs -> common lattice --------------------------------------------------------

def test_axis_map_interleaves_unpaired_lines():
    # source edges 0,1,2,3 ; generated 0,1,2 ; source edge 2 has no counterpart
    m = lattice.axis_map([[0, 0], [1, 1], [3, 2]], [0, 30, 60, 100], [0, 30, 100])
    assert m == {"ref": [0, 1, 2, 3], "cand": [0, 1, 3]}
    # both sides have an unpaired line between 1 and the end: ordered by normalized position
    m = lattice.axis_map([[0, 0], [1, 1], [3, 3]], [0, 30, 80, 100], [0, 30, 50, 100])
    assert m == {"ref": [0, 1, 3, 4], "cand": [0, 1, 2, 4]}


def test_axis_map_rejects_crossing_and_open_ends():
    with pytest.raises(lattice.LatticeError, match="cross"):
        lattice.axis_map([[0, 0], [1, 2], [2, 1], [3, 3]], [0, 1, 2, 3], [0, 1, 2, 3])
    with pytest.raises(lattice.LatticeError, match="outer"):
        lattice.axis_map([[0, 0], [2, 2]], [0, 1, 2, 3], [0, 1, 2])


def _pairs_of(axis):
    common = {}
    for i, v in enumerate(axis["ref"]):
        common.setdefault(v, [None, None])[0] = i
    for j, v in enumerate(axis["cand"]):
        common.setdefault(v, [None, None])[1] = j
    return [p for p in common.values() if None not in p]


def test_boundary_pairs_reproduce_research_alignments():
    """Research alignments, rewritten as boundary pairs, give the same B through the new lattice."""
    ir = json.loads((RES / "irregular_structure" / "results.json").read_text(encoding="utf-8"))
    rows = [r for k in ("controls", "generation", "mutations") for r in ir[k]
            if r["result"].get("status") == "aligned_scoped"]
    same_b = 0
    for r in rows:
        axes = {"x": _pairs_of(r["alignment"]["x"]), "y": _pairs_of(r["alignment"]["y"]), "evidence": "e"}
        got = calc.compare(r["a"], r["b"], lattice.alignment(axes, r["a"], r["b"]))
        keys = ("score", "cell_f1", "adjacency_f1", "geometry", "matched_cells")
        same_b += all(abs((got[k] or 0) - (r["result"][k] or 0)) < 1e-12 for k in keys)
    assert len(rows) == 76 and same_b == len(rows)
