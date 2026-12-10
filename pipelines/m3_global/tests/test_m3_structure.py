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
    assert r["A"]["failed"] == ["left", "right"]
    assert r["B"]["agreeing_pairs"] == 2 and r["B"]["pairs"] == 3       # top stays above both
    d = r["B"]["disagreeing"][0]
    assert d["pair"] == ["left", "right"] and d["source"]["x"] == "before" and d["generated"]["x"] == "after"


def test_touching_borders_stay_above_below():
    # stacked blocks whose read borders overlap a little: still "above", not "overlap"
    a, b = [50, 50, 950, 300], [50, 290, 950, 600]
    assert S.relation(a, b) == {"x": "overlap", "y": "before"}


def test_missing_and_extra_chunks_count_against_both():
    r = _score({"top": TOP, "left": LEFT}, extra=[[520, 650, 950, 900]])
    assert r["A"]["score"] == 2 / 4 and r["A"]["failed"] == ["right"]
    assert r["B"]["pairs"] == 6 and r["B"]["agreeing_pairs"] == 1 and r["B"]["pairs_with_extra"] == 3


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


def test_unknown_chunks_are_left_out():
    r = _score({"top": TOP, "left": LEFT}, unknown=["right"])
    assert r["A"]["score"] == 1 and r["B"]["pairs"] == 1
