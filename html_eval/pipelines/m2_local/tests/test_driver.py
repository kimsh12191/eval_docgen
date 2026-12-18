"""End to end on a synthetic pair with prepared answers (no model calls)."""
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))
from pipelines.common import config as C  # noqa: E402
from pipelines.common.adapter import PendingCall  # noqa: E402
from pipelines.m2_local import driver, score  # noqa: E402
from pipelines.m2_local.report import render  # noqa: E402

GRID_SRC = {"kind": "grid", "grid": [["a", "a"], ["b", "c"]], "x_edges": [0, 500, 1000], "y_edges": [0, 500, 1000]}
GRID_GEN = {"kind": "grid", "grid": [["a", "d"], ["b", "c"]], "x_edges": [0, 500, 1000], "y_edges": [0, 500, 1000]}


def _page(path: Path):
    from PIL import Image
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", (400, 600), "white").save(path)
    return str(path)


def _answer(run: Path, name: str, obj):
    d = run / name
    d.mkdir(parents=True, exist_ok=True)
    (d / "response.txt").write_text(json.dumps(obj, ensure_ascii=False), encoding="utf-8")


def _setup(tmp_path, verify_answer="true"):
    run = tmp_path / "pair"
    run.mkdir()
    src, gen = _page(tmp_path / "s.png"), _page(tmp_path / "g.png")
    (run / "run.json").write_text(json.dumps({"src_images": [src], "cand_images": [gen], "seed": 1}), encoding="utf-8")
    region = {"id": "R1", "page": 1, "kind": "table", "role": "인적사항", "bbox": [100, 100, 900, 400]}
    kv = {"id": "R2", "page": 1, "kind": "kv", "role": "발급 기관", "bbox": [100, 600, 900, 800]}
    _answer(run, "L_src_p1", {"complete": True, "regions": [region, kv], "unreadable": []})
    _answer(run, "L_gen_p1", {"complete": True, "regions": [region], "unreadable": []})
    labels = [{"id": "l1", "text": "성명", "p": [250, 250]}, {"id": "l2", "text": "주소", "p": [250, 750]}]
    _answer(run, "R_src_p1-R1", {"truncated": False, "frame": [0, 0, 1000, 1000], "labels": labels, "grid": GRID_SRC})
    _answer(run, "R_src_p1-R2", {"truncated": False, "frame": [0, 0, 1000, 1000],
                              "labels": [{"id": "l1", "text": "기관", "p": [100, 500]}], "grid": {"kind": "non_grid"}})
    _answer(run, "R_gen_p1-R1", {"truncated": False, "frame": [0, 0, 1000, 1000],
                              "labels": [{"id": "l1", "text": "성명", "p": [300, 250]},
                                         {"id": "l2", "text": "주소", "p": [250, 760]}], "grid": GRID_GEN})
    _answer(run, "P_pair", {"pairs": [{"src": "p1-R1", "gen": "p1-R1", "evidence": "same fields"}],
                            "unmatched_src": ["p1-R2"], "unmatched_gen": [], "ambiguous": []})
    _answer(run, "A_p1-R1__p1-R1", {"labels": [["l1", "l1"], ["l2", "l2"]],
                              "axes": {"x": [[0, 0], [1, 1], [2, 2]], "y": [[0, 0], [1, 1], [2, 2]],
                                       "evidence": "same three columns and rows"}})
    _answer(run, "V_p1-R1_1", {"answers": {"q1": verify_answer}})
    return run


def _cfg():
    cfg = C.load(backend="subagent_relay")
    return cfg


def test_full_pair_with_confirmed_split(tmp_path):
    run = _setup(tmp_path)
    res = driver.run(run, _cfg())
    r1 = res["regions"][0]
    assert r1["B"]["status"] == "aligned_scoped" and r1["B"]["events"][0]["kind"] == "split"
    assert r1["B"]["verification"] == {"q1": "true"} and r1["B"]["defects"] == 1
    assert abs(r1["B"]["score"] - 0.7) < 1e-12 and r1["B"]["raw"] < 1
    assert r1["A"]["defects"] == 0 and r1["A"]["score"] == 1 and 0 < r1["A"]["raw"] < 1   # small moves only
    assert r1["weight_A"] == 2 and r1["weight_B"] == 3 and r1["evidence"] == "same fields"
    # R2 is unmatched: its one label is an A defect; it is not a grid, so no B defect
    doc = res["document"]
    assert doc["A"]["defects"] == 1 and doc["B"]["defects"] == 1 and res["defects"] == 2
    assert res["status"] == "fail" and doc["A"]["worst_region"]["id"] == "p1-R2"
    trace = json.loads((run / "trace.json").read_text(encoding="utf-8"))
    assert "row 1, columns 1-2" in trace["statements"][0]["text"] and "'성명'" in trace["statements"][0]["text"]
    assert (run / "crops" / "src" / "p1-R1.png").is_file()


def test_unsettled_event_stays_a_defect(tmp_path):
    run = _setup(tmp_path, verify_answer="unknown")
    res = driver.run(run, _cfg())
    b = res["regions"][0]["B"]
    assert b["defects"] == 1 and b["events"][0]["defect"] and b["events"][0]["answer"] == "unknown"


def test_refuted_event_is_not_a_defect(tmp_path):
    run = _setup(tmp_path)
    _answer(run, "V_p1-R1_1", {"answers": {"q1": {"answer": "false", "evidence": "one cell in both"}}})
    res = driver.run(run, _cfg())
    b = res["regions"][0]["B"]
    assert b["defects"] == 0 and b["score"] == 1 and b["events"][0]["evidence"] == "one cell in both"


def test_label_moved_beyond_the_threshold_is_a_defect(tmp_path):
    run = _setup(tmp_path)
    _answer(run, "R_gen_p1-R1", {"truncated": False, "frame": [0, 0, 1000, 1000],
                                 "labels": [{"id": "l1", "text": "성명", "p": [700, 250]},
                                            {"id": "l2", "text": "주소", "p": [250, 760]},
                                            {"id": "l3", "text": "비고", "p": [800, 800]}], "grid": GRID_GEN})
    _answer(run, "V_p1-R1_1", {"answers": {"q1": "true", "q2": {"answer": "true", "evidence": "no 비고 in source"}}})
    a = driver.run(run, _cfg())["regions"][0]["A"]
    assert a["defects"] == 2 and a["unpaired_gen"] == ["비고"] and a["shifted"][0]["labels"][0] == "성명"
    assert a["label_checks"][0]["defect"] and a["found_other_side"] == []


def test_unpaired_label_found_in_the_other_image_is_no_defect(tmp_path):
    """One reader left the title out of the region; verification sees it in both crops."""
    run = _setup(tmp_path)
    _answer(run, "R_gen_p1-R1", {"truncated": False, "frame": [0, 0, 1000, 1000],
                                 "labels": [{"id": "l1", "text": "성명", "p": [300, 250]},
                                            {"id": "l2", "text": "주소", "p": [250, 760]},
                                            {"id": "l3", "text": "인적사항", "p": [100, 20]}], "grid": GRID_GEN})
    (run / "V_p1-R1_1" / "response.txt").unlink()
    try:
        driver.run(run, _cfg())
    except PendingCall:
        pass
    request = (run / "V_p1-R1_1" / "request.md").read_text(encoding="utf-8")
    assert "q2" in request and "'인적사항'" in request and "the source image does not show" in request
    _answer(run, "V_p1-R1_1", {"answers": {"q1": "true",
                                            "q2": {"answer": "false", "evidence": "title above the table in source"}}})
    res = driver.run(run, _cfg())
    a = res["regions"][0]["A"]
    assert a["defects"] == 0 and a["unpaired_gen"] == []
    assert a["found_other_side"] == [{"side": "gen", "text": "인적사항", "evidence": "title above the table in source"}]
    trace = json.loads((run / "trace.json").read_text(encoding="utf-8"))
    assert [s["kind"] for s in trace["statements"]] == ["event", "label"]
    (tmp_path / "inputs.jsonl").write_text(json.dumps({"pair_id": "pair"}) + "\n", encoding="utf-8")
    page = render(tmp_path).read_text(encoding="utf-8")
    assert "원본에도 있음, V가 반박" in page


def test_label_verification_can_be_turned_off(tmp_path):
    run = _setup(tmp_path)
    _answer(run, "R_gen_p1-R1", {"truncated": False, "frame": [0, 0, 1000, 1000],
                                 "labels": [{"id": "l1", "text": "성명", "p": [300, 250]},
                                            {"id": "l2", "text": "주소", "p": [250, 760]},
                                            {"id": "l3", "text": "비고", "p": [800, 800]}], "grid": GRID_GEN})
    cfg = _cfg()
    cfg["m2_local"]["verify_labels"] = False
    a = driver.run(run, cfg)["regions"][0]["A"]
    assert a["defects"] == 1 and "label_checks" not in a


def test_failed_region_reading_is_an_evaluation_error(tmp_path):
    import pytest
    from pipelines.common.stages import CheckError
    run = _setup(tmp_path)
    _answer(run, "R_gen_p1-R1", ["not", "an", "object"])
    cfg = _cfg()
    cfg["m2_local"]["format_retries"] = 0
    with pytest.raises(CheckError, match="region readings"):
        driver.run(run, cfg)


def test_relay_stops_once_per_stage(tmp_path):
    run = _setup(tmp_path)
    for name in ("R_src_p1-R1", "R_src_p1-R2", "R_gen_p1-R1"):
        (run / name / "response.txt").unlink()
    try:
        driver.run(run, _cfg())
    except PendingCall:
        pass
    assert all((run / n / "request.md").is_file() for n in ("R_src_p1-R1", "R_src_p1-R2", "R_gen_p1-R1"))


def test_bad_answer_is_asked_again_then_kept(tmp_path):
    run = _setup(tmp_path)
    (run / "P_pair" / "response.txt").write_text('{"pairs": []}', encoding="utf-8")   # R1 not placed
    try:
        driver.run(run, _cfg())
    except PendingCall:
        pass
    assert (run / "P_pair" / "response.rejected1.txt").is_file() and (run / "P_pair" / "request.md").is_file()


def test_report_lists_regions(tmp_path):
    run = _setup(tmp_path)
    driver.run(run, _cfg())
    out = run.parent
    (out / "inputs.jsonl").write_text(json.dumps({"pair_id": "pair"}) + "\n", encoding="utf-8")
    page = render(out).read_text(encoding="utf-8")
    assert "인적사항" in page and "분할 1" in page and "대응 영역 없음" in page and "명제:" in page
    card = page[page.index("<section class='card'"):]
    assert card.index("종합") < card.index("페이지 요약") < card.index("세부") < card.index("<table class='regions'>")
    assert "원본 1쪽 ↔ 생성 1쪽" in card and "원본 1쪽에만" in card      # split region on both sides, unmatched R2


def test_region_cut_off_is_amber_not_red(tmp_path):
    run = _setup(tmp_path)
    _answer(run, "R_gen_p1-R1", {"truncated": True, "frame": [0, 0, 1000, 1000],
                                 "labels": [{"id": "l1", "text": "성명", "p": [300, 250]},
                                            {"id": "l2", "text": "주소", "p": [250, 760]}], "grid": GRID_GEN})
    res = driver.run(run, _cfg())
    assert res["regions"][0]["A"]["unjudged"] and res["regions"][0]["A"]["defects"] == 1
    out = run.parent
    (out / "inputs.jsonl").write_text(json.dumps({"pair_id": "pair"}) + "\n", encoding="utf-8")
    page = render(out).read_text(encoding="utf-8")
    assert "class='pt unj'" in page and "class='pt bad'" not in page
    assert "<span class='dno u'>1</span>" in page and "판단 불가, 결함으로 셈" in page


def test_region_prompt_says_a_cut_neighbour_is_no_truncation():
    from pipelines.m2_local import prompts
    text = prompts.region("인적사항", "table")
    assert "neighbouring block that is cut off at the crop edge does not make the region truncated" in text


def test_unreadable_grid_is_one_defect():
    src = {"truncated": False, "grid": {"kind": "unknown", "reason": "overlaps"}}
    gen = {"truncated": False, "grid": {"kind": "grid", "grid": [["a"]], "x_edges": [0, 1000], "y_edges": [0, 1000]}}
    b = score.region_b(src, gen, None)
    assert b["status"] == "partial" and b["defects"] == 1 and b["unjudged"] and abs(b["score"] - 0.7) < 1e-12
    regions = [{"src": "R1", "A": {"defects": 0}, "B": b, "weight_A": 2, "weight_B": None}]
    doc = score.document(regions, [], gen_unreadable=[{"page": 1, "reason": "stain"}])
    assert doc["status"] == "fail" and doc["A"]["defects"] == 1 and doc["B"]["defects"] == 1


def test_pairing_is_text_only_and_verification_sees_one_region(tmp_path):
    run = _setup(tmp_path)
    for name in ("P_pair", "V_p1-R1_1"):
        (run / name / "response.txt").unlink()
    try:
        driver.run(run, _cfg())
    except PendingCall:
        pass
    pair_request = (run / "P_pair" / "request.md").read_text(encoding="utf-8")
    assert ".png" not in pair_request and "No images are given" in pair_request
    _answer(run, "P_pair", {"pairs": [{"src": "p1-R1", "gen": "p1-R1", "evidence": "same fields"}],
                            "unmatched_src": ["p1-R2"], "unmatched_gen": [], "ambiguous": []})
    try:
        driver.run(run, _cfg())
    except PendingCall:
        pass
    v_request = (run / "V_p1-R1_1" / "request.md").read_text(encoding="utf-8")
    images = [l for l in v_request.splitlines() if l.startswith("- ") and l.endswith(".png")]
    assert [Path(i).name for i in images] == ["p1-R1.png", "p1-R1.png"] and "q1" in v_request


def test_failed_verification_call_is_an_evaluation_error(tmp_path):
    import pytest
    from pipelines.common.stages import CheckError
    run = _setup(tmp_path)
    (run / "V_p1-R1_1" / "response.txt").write_text("not json", encoding="utf-8")
    cfg = _cfg()
    cfg["m2_local"]["format_retries"] = 0
    with pytest.raises(CheckError, match="verification"):
        driver.run(run, cfg)


def test_grid_given_as_lines_and_merged_cells(tmp_path):
    """The reader gives line positions and merged cells; the lattice is built by code."""
    run = _setup(tmp_path)
    merged_src = {"kind": "grid", "x_edges": [0, 500, 1000], "y_edges": [0, 500, 1000], "merged": [[0, 0, 0, 1]]}
    labels = [{"id": "l1", "text": "성명", "p": [250, 250]}, {"id": "l2", "text": "주소", "p": [250, 750]}]
    _answer(run, "R_src_p1-R1", {"truncated": False, "frame": [0, 0, 1000, 1000], "labels": labels, "grid": merged_src})
    res = driver.run(run, _cfg())
    r1 = res["regions"][0]
    assert r1["B"]["status"] == "aligned_scoped" and r1["B"]["events"][0]["kind"] == "split"


def test_label_statements_and_their_verdicts():
    a = {"defects": 3, "unpaired_src": ["발급번호"], "unpaired_gen": ["비고", "비고"], "shifted": [], "outside_frame": []}
    stmts = score.label_statements("p1-R1", "머리", a, 4)
    assert [s["qid"] for s in stmts] == ["q4", "q5", "q6"]
    assert "the source image shows the label text '발급번호'" in stmts[0]["text"]
    assert "the generated image shows the label text '비고'" in stmts[1]["text"]
    out = score.apply_label_verification(a, {"q4": "unknown", "q5": "false", "q6": {"answer": "true"}}, stmts)
    assert out["unpaired_src"] == ["발급번호"] and out["unpaired_gen"] == ["비고"] and out["defects"] == 2
    assert [f["text"] for f in out["found_other_side"]] == ["비고"] and abs(out["score"] - score.defect_score(2)) < 1e-12
    assert score.apply_label_verification(a, {}, []) is a
