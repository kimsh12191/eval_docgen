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


def _new_run(tmp_path, n_gen=2) -> Path:
    run = tmp_path / "pair"
    run.mkdir()
    src = [_page(tmp_path / f"s{n}.png") for n in (1, 2)]
    gen = [_page(tmp_path / f"g{n}.png") for n in range(1, n_gen + 1)]
    (run / "run.json").write_text(json.dumps({"src_images": src, "cand_images": gen, "seed": 1}), encoding="utf-8")
    return run


def _sources(run):
    _answer(run, "R_src_p1", {"complete": True, "regions": [TITLE, PERSON]})
    _answer(run, "R_src_p2", {"complete": True, "regions": [TABLE, SIGN]})


def _found(i, b):
    return {"id": i, "bbox": b}


def test_same_structure_scores_one(tmp_path):
    run = _new_run(tmp_path)
    _sources(run)
    _answer(run, "R_gen_p1", {"found": [_found("p1.r1", [310, 55, 690, 105]), _found("p1.r2", [60, 160, 940, 420])]})
    _answer(run, "R_gen_p2", {"found": [_found("p2.r1", TABLE["bbox"]), _found("p2.r2", SIGN["bbox"])]})
    res = driver.run(run, _cfg())
    assert res["status"] == "pass" and res["defects"] == 0 and res["A"]["score"] == 1 and res["B"]["score"] == 1
    assert res["B"]["pairs"] == 6 and res["chunks"][1]["gen_bbox"] == [60, 160, 940, 420]
    assert res["page_moves"] == [] and res["pages"]["count_changed"] is False


def test_missing_merged_extra_and_duplicate(tmp_path):
    run = _new_run(tmp_path, n_gen=1)                      # everything squeezed onto one page
    _sources(run)
    _answer(run, "R_gen_p1", {
        "found": [_found("p1.r1", [300, 20, 700, 60]), _found("p1.r2", [50, 80, 950, 500])],
        "merged": [{"id": "p2.r1", "with": "p1.r2"}],
        "extra": [{"role": "광고", "evidence": "이벤트", "bbox": [50, 900, 950, 980]}]})
    with pytest.raises(PendingCall):                       # extra -> the source is asked again
        driver.run(run, _cfg())
    assert '"id":"p1.x1","role":"광고","evidence":"이벤트"' in (run / "X_src_p1" / "request.md").read_text(encoding="utf-8")
    _answer(run, "X_src_p1", {"found": []})
    _answer(run, "X_src_p2", {"found": [], "unresolved": []})
    res = driver.run(run, _cfg())
    state = {c["id"]: c["state"] for c in res["chunks"]}
    assert state == {"p1.r1": "found", "p1.r2": "found", "p2.r1": "merged", "p2.r2": "missing"}
    assert [e["id"] for e in res["extra"]] == ["p1.x1"]
    assert res["A"]["total"] == 5 and res["A"]["failed"] == ["p2.r1", "p2.r2"]   # merged box is on page 1 now
    assert res["A"]["defects"] == 3 and res["status"] == "fail"                  # 2 failed chunks + 1 extra
    assert res["pages"] == {"src": 2, "gen": 1, "count_changed": True}
    assert res["page_moves"] == [{"id": "p2.r1", "role": "체납 내역", "src_page": 2, "gen_page": 1}]
    out = run.parent
    (out / "inputs.jsonl").write_text(json.dumps({"pair_id": "pair"}) + "\n", encoding="utf-8")
    page = render(out).read_text(encoding="utf-8")
    assert "합쳐짐" in page and "생성에만 있음" in page and "상대 구성이 바뀐 쌍" in page
    assert "페이지 변화: 쪽수 2→1 · 체납 내역 2→1쪽" in page
    card = page[page.index("<section class='card'"):]
    assert card.index("종합") < card.index("페이지 요약") < card.index("세부") < card.index("<table class='chunks'>")
    assert "생성 1쪽에만 · 원본에 없는 블록" not in card and "생성에만 있음 (원본 되묻기에서도 못 찾음)" in card
    assert "원본 2쪽에만" in card                                    # the missing chunk: source side only


def test_unresolved_boundary_is_a_defect(tmp_path):
    run = _new_run(tmp_path)
    _sources(run)
    _answer(run, "R_gen_p1", {"found": [_found("p1.r1", TITLE["bbox"])],
                              "unresolved": [{"id": "p1.r2", "reason": "cut"}]})
    _answer(run, "R_gen_p2", {"found": [_found("p2.r1", TABLE["bbox"]), _found("p2.r2", SIGN["bbox"])],
                              "extra": [], "merged": []})
    res = driver.run(run, _cfg())
    assert res["status"] == "fail" and res["A"]["defects"] == 1 and abs(res["A"]["score"] - 0.7) < 1e-9
    assert res["A"]["unknown"] == ["p1.r2"] and res["B"]["paired_chunks"] == 3 and res["B"]["defects"] == 0
    assert res["chunks"][1]["reason"] == "boundary not visible on page 1: cut"


def test_relay_stops_twice_and_generated_reader_gets_no_positions(tmp_path):
    run = _new_run(tmp_path)
    with pytest.raises(PendingCall):
        driver.run(run, _cfg())
    assert sorted(p.parent.name for p in run.glob("R_*/request.md")) == ["R_src_p1", "R_src_p2"]
    _sources(run)
    with pytest.raises(PendingCall):
        driver.run(run, _cfg())
    request = (run / "R_gen_p2" / "request.md").read_text(encoding="utf-8")
    assert '"id":"p1.r2","role":"납세자","evidence":"납세자 인적사항"' in request
    assert "950" not in request.split("## Task")[0]          # no source coordinates


def test_extra_found_back_in_source_is_no_defect(tmp_path):
    run = _new_run(tmp_path)
    _sources(run)
    _answer(run, "R_gen_p1", {"found": [_found("p1.r1", TITLE["bbox"]), _found("p1.r2", PERSON["bbox"])],
                              "extra": [{"role": "장번호", "evidence": "장번호", "bbox": [880, 100, 970, 126]},
                                        {"role": "열람 안내", "evidence": "열람용", "bbox": [60, 920, 600, 950]}]})
    _answer(run, "R_gen_p2", {"found": [_found("p2.r1", TABLE["bbox"]), _found("p2.r2", SIGN["bbox"])],
                              "extra": [{"role": "광고", "evidence": "이벤트", "bbox": [50, 900, 950, 980]}]})
    _answer(run, "X_src_p1", {"found": [{"id": "p1.x1", "bbox": [885, 98, 968, 125]}],
                              "unresolved": [{"id": "p1.x2", "reason": "no border"}]})
    _answer(run, "X_src_p2", {"found": []})
    res = driver.run(run, _cfg())
    assert [e["id"] for e in res["extra"]] == ["p2.x1"]                  # only the advert is extra
    assert {r["id"]: r["how"] for r in res["recovered"]} == {"p1.x1": "found", "p1.x2": "unresolved"}
    row = next(c for c in res["chunks"] if c["id"] == "p1.x1")
    assert row["recovered"] and row["state"] == "found" and row["src_bbox"] == [885, 98, 968, 125]
    assert res["A"]["defects"] == 1 and res["B"]["paired_chunks"] == 5 and res["B"]["defects"] == 0
    out = run.parent
    (out / "inputs.jsonl").write_text(json.dumps({"pair_id": "pair"}) + "\n", encoding="utf-8")
    assert "원본에도 있음" in render(out).read_text(encoding="utf-8")


def test_backcheck_check():
    with pytest.raises(CheckError, match="unknown id"):
        checks.backcheck({"found": [{"id": "p1.r1", "bbox": [0, 0, 10, 10]}]}, ["p1.x1"])
    got = checks.backcheck({"found": [{"id": "p1.x1", "bbox": [0, 0, 10, 10]}]}, ["p1.x1"])
    assert got == {"found": [{"id": "p1.x1", "bbox": [0, 0, 10, 10], "clipped": False}], "unresolved": []}


def test_locate_check():
    with pytest.raises(CheckError, match="unknown id"):
        checks.locate({"found": [{"id": "p9.r1", "bbox": [0, 0, 10, 10]}]}, ["p1.r1"])
    with pytest.raises(CheckError, match="more than once"):
        checks.locate({"found": [{"id": "p1.r1", "bbox": [0, 0, 10, 10]}],
                       "unresolved": [{"id": "p1.r1"}]}, ["p1.r1"])


def test_page_reader_asks_for_top_level_chunks_only():
    from pipelines.m3_global import prompts
    text = prompts.page(1, 1)
    assert "List only top-level regions" in text and "parent" not in text
