"""Regression tests for report evidence and component navigation. No model calls."""
from pipelines.common.htmlkit import example_links, overall_line
from pipelines.common.scoring import summary
from pipelines.m1_semantic.report import _verification_summary
from pipelines.m2_local.report import _cell_marks


def test_component_examples_and_custom_curve():
    rows = [{"pair_id": pid, "result": {"status": "fail", "overall": summary(parts, .8)}}
            for pid, parts in [("mixed", {"A": 1, "B": 1}), ("solo", {"A": 2, "B": 0})]]
    links = example_links(rows, "result", lambda m: m["overall"], {"A": "필드", "B": "관계", "C": "기록"})
    assert "필드 · solo" in links and "관계 · mixed" in links and "기록 · 결함 사례 없음" in links
    line = overall_line(rows[0]["result"]["overall"], {}, .8)
    assert "1 + 1 = 2건" in line and "1 / 0.8" in line and "0.667" in line
    assert "평가할 영역이 없어" in overall_line(summary({"A": 0}), {}, status="no_regions")


def test_verification_controls_do_not_inflate_candidate_counts():
    log = [{"kind": "field_missing", "final": "defect", "answer": "false"},
           {"kind": "edge_missing", "final": "not_defect", "answer": "true",
            "text": "<question>", "evidence": "A & B"},
           {"kind": "control_match", "final": "defect", "answer": "unknown"}]
    page = _verification_summary({"trace": {"verification_log": log}})
    assert "A 필드</td><td>1</td><td>0</td><td>1</td><td>2" in page
    assert "판단 못 함 1건" in page and "제외한 후보 1건" in page
    assert "&lt;question&gt;" in page and "A &amp; B" in page


def test_cell_overlay_uses_observed_spans_and_skips_refuted_events():
    read = {"grid": {"kind": "grid", "x_edges": [10, 120, 680], "y_edges": [37, 257, 920],
                     "grid": [["header", "header"], ["a", "b"]]},
            "labels": [{"p": [310, 80], "text": "확인"}]}
    events = [{"reference": ["header"], "candidate": ["a", "b"]},
              {"reference": ["a"], "candidate": ["b"], "defect": False}]
    src, _ = _cell_marks(read, events, "src")
    gen, names = _cell_marks(read, events, "gen")
    assert src.count("<rect") == 1 and "width='670'" in src
    assert gen.count("<rect") == 2 and "2행 2열 (확인)" in names[1]
    assert _cell_marks({}, events, "src") == ("", {})
    assert _cell_marks(read, [{"reference": ["unknown"]}], "src") == ("", {})
