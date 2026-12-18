"""M1 run on the controlled dataset and the M1 report (no model calls)."""
import json
import shutil
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))
from pipelines.common import pairs as P  # noqa: E402
from pipelines.m1_semantic.__main__ import main as cli  # noqa: E402
from pipelines.m1_semantic.report import render  # noqa: E402

DATA = REPO / "datasets" / "m1_controlled_v41"
SMOKE = REPO / "experiments" / "EVALUATION" / "m1_skill_vs_pipeline" / "runs" / "smoke" / "r_smoke"


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def test_controlled_dataset_runs_from_its_two_folders(tmp_path):
    items = P.from_dirs(DATA / "src", DATA / "gen")
    assert len(items) == 336
    smoke = P.select(items, P.read_ids(DATA / "subsets" / "smoke.txt"))
    assert len(smoke) == 15
    cli(["run", "--src-dir", str(DATA / "src"), "--gen-dir", str(DATA / "gen"),
         "--ids", "P0001", "--out", str(tmp_path / "a")])
    run = json.loads(_read(tmp_path / "a" / "P0001" / "run.json"))
    assert run["src_inputs"] == list(P.select(items, ["P0001"])[0].src)
    assert (tmp_path / "a" / "P0001" / "S_src_p1" / "request.md").is_file()   # anchored mode: source sections first
    assert "pending" in _read(tmp_path / "a" / "report.html")


def test_report_shows_scores_and_findings(tmp_path):
    out = tmp_path / "run"
    shutil.copytree(SMOKE, out / "smoke")
    (out / "inputs.jsonl").write_text(json.dumps({"pair_id": "smoke", "src": [], "gen": []}) + "\n",
                                      encoding="utf-8")
    page = _read(render(out))
    m1 = json.loads(_read(out / "smoke" / "m1.json"))
    assert "smoke" in page and f">{m1['status']}<" in page
    assert "필드 장부" in page and "생년월일" in page and ">누락<" in page  # the deleted field is a ledger defect
    card = page[page.index("<section class='card'"):]
    assert card.index("summary-line") < card.index("페이지 요약") < card.index("세부") < card.index("필드 장부")
    assert "[A 필드]" in card and "생년월일: 누락" in card
    assert "섹션 대응" not in card and "1. 필드 장부" in card


def test_old_result_cannot_resume_as_v7(tmp_path):
    import pytest
    from pipelines.common import config, runner
    from pipelines.m1_semantic.driver import run
    cfg = config.load(backend="subagent_relay")
    config.record(tmp_path, cfg)
    with pytest.raises(ValueError, match="fresh --out"):
        runner.run_pairs([], tmp_path, cfg, run, "m1.json")
