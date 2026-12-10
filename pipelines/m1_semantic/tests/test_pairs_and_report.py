"""Input normalisation, run layout and report (no model calls)."""
import json
import shutil
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))
from pipelines.m1_semantic import pairs as P  # noqa: E402
from pipelines.m1_semantic.__main__ import main as cli  # noqa: E402
from pipelines.m1_semantic.report import render  # noqa: E402

DATA = REPO / "pipelines" / "m1_semantic" / "datasets" / "controlled_v41"
SMOKE = REPO / "experiments" / "EVALUATION" / "m1_skill_vs_pipeline" / "runs" / "smoke" / "r_smoke"


def _png(path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"\x89PNG\r\n\x1a\n")
    return path


def test_three_inputs_give_the_same_pair(tmp_path):
    s1 = _png(tmp_path / "S" / "F01" / "p01.png")
    s2 = _png(tmp_path / "S" / "F01" / "p02.png")
    c1 = _png(tmp_path / "C" / "F01__v1.png")
    one = P.single([str(s1), str(s2)], [str(c1)], "F01__v1")
    dirs = P.from_dirs(tmp_path / "S", tmp_path / "C")
    (tmp_path / "pairs.jsonl").write_text(json.dumps(
        {"pair_id": "F01__v1", "src": ["S/F01/p01.png", "S/F01/p02.png"], "cand": ["C/F01__v1.png"]}) + "\n")
    listed = P.from_jsonl(tmp_path / "pairs.jsonl")
    assert one == dirs == listed


def test_folder_without_source_is_an_error(tmp_path):
    _png(tmp_path / "S" / "F01.png")
    _png(tmp_path / "C" / "F02.png")
    try:
        P.from_dirs(tmp_path / "S", tmp_path / "C")
    except ValueError as e:
        assert "F02" in str(e)
    else:
        raise AssertionError("expected ValueError")


def test_controlled_dataset_is_just_a_pair_list(tmp_path):
    items = P.from_jsonl(DATA / "pairs.jsonl")
    assert len(items) == 336
    smoke = P.select(items, P.read_ids(DATA / "subsets" / "smoke.txt"))
    assert len(smoke) == 15
    cli(["run", "--pairs", str(DATA / "pairs.jsonl"), "--ids", "P0001", "--out", str(tmp_path / "a")])
    first = items[0] if items[0].pair_id == "P0001" else P.select(items, ["P0001"])[0]
    cli(["run", "--src", *first.src, "--cand", *first.cand, "--pair-id", "P0001", "--out", str(tmp_path / "b")])
    ra = json.loads((tmp_path / "a" / "P0001" / "run.json").read_text())
    rb = json.loads((tmp_path / "b" / "P0001" / "run.json").read_text())
    assert ra == rb and (tmp_path / "a" / "P0001" / "R1_source" / "request.md").is_file()
    assert "pending" in (tmp_path / "a" / "report.html").read_text()


def test_report_shows_scores_and_findings(tmp_path):
    out = tmp_path / "run"
    shutil.copytree(SMOKE, out / "smoke")
    (out / "pairs.jsonl").write_text(json.dumps({"pair_id": "smoke", "src": [], "cand": []}) + "\n")
    page = render(out).read_text()
    m1 = json.loads((out / "smoke" / "m1.json").read_text())
    assert "smoke" in page and f">{m1['status']}<" in page
    assert "A 누락" in page and "생년월일" in page  # the deleted field is named in the report
