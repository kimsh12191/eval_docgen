"""M3 structure score rules (no model calls)."""
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))
from pipelines.m3_global import structure as S  # noqa: E402

TOP = [50, 50, 950, 300]
LEFT = [50, 320, 480, 600]
RIGHT = [520, 320, 950, 600]
SRC = {"top": TOP, "left": LEFT, "right": RIGHT}


def _score(gen, extra=(), unknown=()):
    return S.score(SRC, gen, [{"id": f"x{k}", "box": b} for k, b in enumerate(extra)], set(unknown))


def test_same_layout_scores_one_even_when_shifted_and_resized():
    assert (_score(SRC)["A"]["score"], _score(SRC)["B"]["score"]) == (1, 1)
    moved = {"top": [80, 70, 900, 280], "left": [60, 350, 450, 700], "right": [500, 350, 960, 700]}
    r = _score(moved)
    assert r["A"]["score"] == 1 and r["B"]["score"] == 1


def test_swapped_tables_fail_position_and_arrangement():
    r = _score({"top": TOP, "left": RIGHT, "right": LEFT})
    assert r["A"]["failed"] == ["left", "right"] and r["A"]["defects"] == 2
    assert r["B"]["agreeing_pairs"] == 2 and r["B"]["pairs"] == 3       # top stays above both
    assert r["B"]["defects"] == 1 and abs(r["B"]["score"] - 0.7) < 1e-9  # one chunk out of order, not two
    d = r["B"]["disagreeing"][0]
    assert d["pair"] == ["left", "right"] and d["source"]["x"] == "before" and d["generated"]["x"] == "after"


def test_touching_borders_stay_above_below():
    # stacked blocks whose read borders overlap a little: still "above", not "overlap"
    a, b = [50, 50, 950, 300], [50, 290, 950, 600]
    assert S.relation(a, b) == {"x": "overlap", "y": "before"}


def test_missing_and_extra_chunks_are_A_defects_only():
    r = _score({"top": TOP, "left": LEFT}, extra=[[520, 650, 950, 900]])
    assert r["A"]["raw"] == 2 / 4 and r["A"]["failed"] == ["right"] and r["A"]["defects"] == 2
    assert r["B"]["pairs"] == 6 and r["B"]["agreeing_pairs"] == 1 and r["B"]["defects"] == 0


def test_merged_chunks_break_their_pair_only():
    both = [50, 320, 950, 600]
    r = _score({"top": TOP, "left": both, "right": both})
    assert r["A"]["score"] == 1
    assert [d["pair"] for d in r["B"]["disagreeing"]] == [["left", "right"]]


def test_chunk_moved_to_the_next_page_keeps_its_order():
    src = {"a": S.stacked(1, [50, 50, 950, 400]), "b": S.stacked(1, [50, 500, 950, 900])}
    gen = {"a": S.stacked(1, [50, 50, 950, 400]), "b": S.stacked(2, [50, 50, 950, 400])}
    r = S.score(src, gen, [], set())
    assert r["A"]["failed"] == ["b"] and r["B"]["score"] == 1


def test_unknown_chunks_count_as_not_kept():
    r = _score({"top": TOP, "left": LEFT}, unknown=["right"])
    assert r["A"]["defects"] == 1 and r["A"]["unknown"] == ["right"] and r["B"]["paired_chunks"] == 2


def test_fewest_chunks_to_remove():
    # one chunk out of order with three others counts once
    assert S.fewest_to_remove([("a", "x"), ("b", "x"), ("c", "x")]) == ["x"]
    assert len(S.fewest_to_remove([("a", "b"), ("c", "d")])) == 2
    assert S.fewest_to_remove([]) == []
    many = [(f"n{i}", f"n{i + 1}") for i in range(30)]            # greedy path above the exact limit
    cover = set(S.fewest_to_remove(many))
    assert all(a in cover or b in cover for a, b in many)


def test_borderline_overlap_is_no_defect():
    # P0226: r5 and r7 sit in the same place in both documents; their x share is 0.494 / 0.497
    src = {"r5": [501, 218, 967, 446], "r7": [320, 861, 678, 980]}
    gen = {"r5": [500, 218, 967, 445], "r7": [322, 859, 678, 980]}
    res = S.score(src, gen, [], set())
    assert res["B"]["defects"] == 0 and res["B"]["disagreeing"] == []
    assert S.relation(src["r5"], src["r7"])["x"] == "near-after"


def test_band_edges():
    assert S._axis_agrees("near-before", "overlap") and S._axis_agrees("near-before", "before")
    assert not S._axis_agrees("near-before", "after") and not S._axis_agrees("near-before", "near-after")
    assert not S._axis_agrees("before", "overlap") and not S._axis_agrees("before", "after")
    # a clear swap still disagrees
    src = {"a": [0, 0, 100, 100], "b": [0, 200, 100, 300]}
    gen = {"a": [0, 200, 100, 300], "b": [0, 0, 100, 100]}
    assert S.score(src, gen, [], set())["B"]["defects"] == 1
