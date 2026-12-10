"""M3 pipeline end to end on a synthetic pair with prepared answers (no model calls)."""
import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))
from pipelines.common import config as C  # noqa: E402
from pipelines.common.adapter import PendingCall  # noqa: E402
from pipelines.common.stages import CheckError  # noqa: E402
from pipelines.m3_global import checks, driver  # noqa: E402
from pipelines.m3_global.report import render  # noqa: E402

TITLE = {"id": "r1", "role": "제목", "evidence": "납세증명서", "bbox": [300, 50, 700, 100]}
PERSON = {"id": "r2", "role": "납세자", "evidence": "납세자 인적사항", "bbox": [50, 150, 950, 400]}
TABLE = {"id": "r1", "role": "체납 내역", "evidence": "체납액", "bbox": [50, 100, 950, 600]}
SIGN = {"id": "r2", "role": "발급 기관", "evidence": "세무서장", "bbox": [500, 800, 950, 900]}


def _page(path: Path) -> str:
    from PIL import Image
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", (800, 1100), "white").save(path)
    return str(path)


def _answer(run: Path, name: str, obj) -> None:
    d = run / name
    d.mkdir(parents=True, exist_ok=True)
    (d / "response.txt").write_text(json.dumps(obj, ensure_ascii=False), encoding="utf-8")


def _cfg():
    return C.load(backend="subagent_relay")


def _new_run(tmp_path) -> Path:
    run = tmp_path / "pair"
    run.mkdir()
    imgs = {s: [_page(tmp_path / f"{s}{n}.png") for n in (1, 2)] for s in ("src", "gen")}
    (run / "run.json").write_text(json.dumps({"src_images": imgs["src"], "cand_images": imgs["gen"], "seed": 1}),
                                  encoding="utf-8")
    return run


def _setup(tmp_path) -> Path:
    """Source pages [title+person, table+sign]; generated pages swapped, its person block clipped."""
    run = _new_run(tmp_path)
    _answer(run, "R_src_p1", {"complete": True, "regions": [TITLE, PERSON]})
    _answer(run, "R_src_p2", {"complete": True, "regions": [TABLE, SIGN]})
    _answer(run, "R_gen_p1", {"complete": True, "regions": [TABLE, SIGN]})
    _answer(run, "R_gen_p2", {"complete": True, "regions": [{**TITLE, "bbox": [300, 60, 700, 110]},
                                                           {**PERSON, "clipped": True}]})
    _answer(run, "C_pair", {"matches": [{"src": "p1.r1", "gen": "p2.r1"}, {"src": "p1.r2", "gen": "p2.r2"},
                                        {"src": "p2.r1", "gen": "p1.r1"}, {"src": "p2.r2", "gen": "p1.r2"}]})
    return run


def test_pages_are_paired_by_their_regions(tmp_path):
    run = _setup(tmp_path)
    res = driver.run(run, _cfg())
    assert [(p["src_page"], p["gen_page"]) for p in res["pages"]] == [(1, 2), (2, 1)]
    assert res["page_order_preserved"] is False and res["document"] is None
    first, second = (p["result"] for p in res["pages"])
    assert first["status"] == "partial" and first["A"]["score"] is None          # clipped person block
    assert first["coverage"]["unknown_candidate"] == [None] and first["A"]["conditional_score"] < 1
    assert second["status"] == "compared_scope" and second["A"]["score"] == 1 and second["B"]["score"] == 1
    assert res["status"] == "partial" and res["unknown_regions"]["gen"] == {"p2.r2": "clipped"}
    out = run.parent
    (out / "inputs.jsonl").write_text(json.dumps({"pair_id": "pair"}) + "\n", encoding="utf-8")
    page = render(out).read_text(encoding="utf-8")
    assert "원본 1쪽 ↔ 생성 2쪽" in page and "페이지 순서가 바뀜" in page and "<rect class='u'" in page


def test_moved_region_is_missing_on_its_page(tmp_path):
    run = _setup(tmp_path)
    _answer(run, "R_gen_p2", {"complete": True, "regions": [TITLE]})          # person moved to page 1
    _answer(run, "R_gen_p1", {"complete": True, "regions": [TABLE, SIGN, {**PERSON, "id": "r3"}]})
    _answer(run, "C_pair", {"matches": [{"src": "p1.r1", "gen": "p2.r1"}, {"src": "p1.r2", "gen": "p1.r3"},
                                        {"src": "p2.r1", "gen": "p1.r1"}, {"src": "p2.r2", "gen": "p1.r2"}]})
    res = driver.run(run, _cfg())
    p1, p2 = (p["result"] for p in res["pages"])
    assert p1["coverage"]["missing"] == ["p1.r2"] and p2["coverage"]["extra"] == ["p1.r2"]


def test_relay_stops_once_per_stage_and_correspondence_sees_no_geometry(tmp_path):
    run = _new_run(tmp_path)
    with pytest.raises(PendingCall):
        driver.run(run, _cfg())
    assert sorted(p.parent.name for p in run.glob("R_*/request.md")) == ["R_gen_p1", "R_gen_p2", "R_src_p1", "R_src_p2"]
    for side, regs in (("src", [[TITLE, PERSON], [TABLE, SIGN]]), ("gen", [[TABLE, SIGN], [TITLE, PERSON]])):
        for n, rr in enumerate(regs, 1):
            _answer(run, f"R_{side}_p{n}", {"complete": True, "regions": rr})
    with pytest.raises(PendingCall):
        driver.run(run, _cfg())
    request = (run / "C_pair" / "request.md").read_text(encoding="utf-8")
    assert '"evidence":"납세자 인적사항"' in request and "bbox" not in request.split("## Output")[0]
    assert ".png" not in request


def test_correspondence_must_place_every_region_once():
    with pytest.raises(CheckError, match="not placed"):
        checks.correspondence({"matches": [{"src": "p1.r1", "gen": "p1.r1"}]}, ["p1.r1", "p1.r2"], ["p1.r1"])
    with pytest.raises(CheckError, match="more than once"):
        checks.correspondence({"matches": [{"src": "p1.r1", "gen": "p1.r1"}], "unmatched_gen": ["p1.r1"]},
                              ["p1.r1"], ["p1.r1"])
    ok = checks.correspondence({"matches": [], "ambiguous": [{"src": ["p1.r1"], "gen": ["p1.r1", "p1.r2"],
                                                              "reason": "split"}]}, ["p1.r1"], ["p1.r1", "p1.r2"])
    assert ok["ambiguous"][0]["gen"] == ["p1.r1", "p1.r2"]
