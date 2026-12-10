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
    assert r1["B"]["verification"] == {"q1": "true"} and r1["B"]["score"] < 1
    assert 0 < r1["A"]["score"] < 1 and r1["weight_A"] == 2 and r1["weight_B"] == 3
    # R2 is unmatched: A counts 0 with weight 1 label; B weight 0 (not a grid)
    doc = res["document"]
    assert abs(doc["A"]["score"] - r1["A"]["score"] * 2 / 3) < 1e-12
    assert abs(doc["B"]["score"] - r1["B"]["score"]) < 1e-12
    assert res["status"] == "scored" and doc["A"]["worst_region"]["id"] == "p1-R2"
    trace = json.loads((run / "trace.json").read_text(encoding="utf-8"))
    assert "row 1, columns 1-2" in trace["statements"][0]["text"] and "'성명'" in trace["statements"][0]["text"]
    assert (run / "crops" / "src" / "p1-R1.png").is_file()


def test_unconfirmed_event_makes_region_b_null(tmp_path):
    run = _setup(tmp_path, verify_answer="unknown")
    res = driver.run(run, _cfg())
    b = res["regions"][0]["B"]
    assert b["status"] == "unverified" and b["score"] is None and b["raw_score"] < 1
    assert res["status"] == "unknown" and res["document"]["B"]["coverage"] == 0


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
    assert "인적사항" in page and "split 1" in page and "대응 없음" in page


def test_document_unknown_when_source_grid_unreadable():
    regions = [{"src": "R1", "A": {"score": 1.0}, "B": {"score": None}, "weight_A": 2, "weight_B": None}]
    doc = score.document(regions, [], [], complete=True)
    assert doc["status"] == "unknown" and doc["A"]["score"] == 1.0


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


def test_failed_verification_call_leaves_region_unverified(tmp_path):
    run = _setup(tmp_path)
    (run / "V_p1-R1_1" / "response.txt").write_text("not json", encoding="utf-8")
    cfg = _cfg()
    cfg["m2_local"]["format_retries"] = 0
    res = driver.run(run, cfg)
    assert res["regions"][0]["B"]["status"] == "unverified"
    trace = json.loads((run / "trace.json").read_text(encoding="utf-8"))
    assert trace["verification_calls"][0]["error"]


def test_grid_given_as_lines_and_merged_cells(tmp_path):
    """The reader gives line positions and merged cells; the lattice is built by code."""
    run = _setup(tmp_path)
    merged_src = {"kind": "grid", "x_edges": [0, 500, 1000], "y_edges": [0, 500, 1000], "merged": [[0, 0, 0, 1]]}
    labels = [{"id": "l1", "text": "성명", "p": [250, 250]}, {"id": "l2", "text": "주소", "p": [250, 750]}]
    _answer(run, "R_src_p1-R1", {"truncated": False, "frame": [0, 0, 1000, 1000], "labels": labels, "grid": merged_src})
    res = driver.run(run, _cfg())
    r1 = res["regions"][0]
    assert r1["B"]["status"] == "aligned_scoped" and r1["B"]["events"][0]["kind"] == "split"
