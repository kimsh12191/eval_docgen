"""Input folders, run layout and report (no model calls)."""
import json
import shutil
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))
from pipelines.m1_semantic import pairs as P  # noqa: E402
from pipelines.m1_semantic.__main__ import main as cli  # noqa: E402
from pipelines.m1_semantic.report import render  # noqa: E402

DATA = REPO / "datasets" / "m1_controlled_v41"
SMOKE = REPO / "experiments" / "EVALUATION" / "m1_skill_vs_pipeline" / "runs" / "smoke" / "r_smoke"


def _file(path: Path, data: bytes = b"\x89PNG\r\n\x1a\n"):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return path


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def test_same_name_pairs_files_and_folders(tmp_path):
    s1 = _file(tmp_path / "src" / "doc1" / "p01.png")
    s2 = _file(tmp_path / "src" / "doc1" / "p02.png")
    s3 = _file(tmp_path / "src" / "doc2.png")
    g1 = _file(tmp_path / "gen" / "doc1.png")
    g2 = _file(tmp_path / "gen" / "doc2" / "p01.png")
    pairs = P.from_dirs(tmp_path / "src", tmp_path / "gen")
    assert [(p.pair_id, p.src, p.gen) for p in pairs] == [
        ("doc1", (str(s1.resolve()), str(s2.resolve())), (str(g1.resolve()),)),
        ("doc2", (str(s3.resolve()),), (str(g2.resolve()),))]


def test_generated_image_wins_over_html(tmp_path):
    _file(tmp_path / "src" / "a.png")
    _file(tmp_path / "src" / "b.png")
    _file(tmp_path / "src" / "c.png")
    png = _file(tmp_path / "gen" / "a.png")
    _file(tmp_path / "gen" / "a.html", b"<html></html>")
    html = _file(tmp_path / "gen" / "b.html", b"<html></html>")
    page = _file(tmp_path / "gen" / "c" / "p01.png")
    _file(tmp_path / "gen" / "c" / "index.html", b"<html></html>")
    got = {p.pair_id: p.gen for p in P.from_dirs(tmp_path / "src", tmp_path / "gen")}
    assert got == {"a": (str(png.resolve()),), "b": (str(html.resolve()),),
                   "c": (str(page.resolve()),)}


def test_names_must_match_one_to_one(tmp_path):
    _file(tmp_path / "src" / "F01.png")
    _file(tmp_path / "gen" / "F02.png")
    with pytest.raises(ValueError) as e:
        P.from_dirs(tmp_path / "src", tmp_path / "gen")
    assert "F01" in str(e.value) and "F02" in str(e.value)


def test_controlled_dataset_runs_from_its_two_folders(tmp_path):
    items = P.from_dirs(DATA / "src", DATA / "gen")
    assert len(items) == 336
    smoke = P.select(items, P.read_ids(DATA / "subsets" / "smoke.txt"))
    assert len(smoke) == 15
    cli(["run", "--src-dir", str(DATA / "src"), "--gen-dir", str(DATA / "gen"),
         "--ids", "P0001", "--out", str(tmp_path / "a")])
    run = json.loads(_read(tmp_path / "a" / "P0001" / "run.json"))
    assert run["src_inputs"] == list(P.select(items, ["P0001"])[0].src)
    assert (tmp_path / "a" / "P0001" / "R1_source" / "request.md").is_file()
    assert "pending" in _read(tmp_path / "a" / "report.html")


def test_report_shows_scores_and_findings(tmp_path):
    out = tmp_path / "run"
    shutil.copytree(SMOKE, out / "smoke")
    (out / "inputs.jsonl").write_text(json.dumps({"pair_id": "smoke", "src": [], "gen": []}) + "\n",
                                      encoding="utf-8")
    page = _read(render(out))
    m1 = json.loads(_read(out / "smoke" / "m1.json"))
    assert "smoke" in page and f">{m1['status']}<" in page
    assert "A 누락" in page and "생년월일" in page  # the deleted field is named in the report
