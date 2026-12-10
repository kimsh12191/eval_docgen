"""Split mode end to end on a synthetic pair with prepared answers (no model calls)."""
import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))
from pipelines.common import config as C  # noqa: E402
from pipelines.common.adapter import PendingCall  # noqa: E402
from pipelines.common.stages import CheckError  # noqa: E402
from pipelines.m1_semantic import checks as ck  # noqa: E402
from pipelines.m1_semantic import driver  # noqa: E402
from pipelines.m1_semantic.report import render  # noqa: E402

S1 = {"id": "S1", "page": 1, "role": "인적사항", "bbox": [50, 50, 950, 300]}
S2 = {"id": "S2", "page": 1, "role": "거래 내역", "bbox": [50, 400, 950, 900]}


def _page(path: Path) -> str:
    from PIL import Image
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", (400, 600), "white").save(path)
    return str(path)


def _answer(run: Path, name: str, obj) -> None:
    d = run / name
    d.mkdir(parents=True, exist_ok=True)
    (d / "response.txt").write_text(obj if isinstance(obj, str) else json.dumps(obj, ensure_ascii=False),
                                    encoding="utf-8")


def _field(fid, label, role):
    return {"id": fid, "type": "text", "label": label, "role_path": role, "state": "visible",
            "evidence": {"page": 1, "region": "left"}}


def _cfg(**m1):
    cfg = C.load(backend="subagent_relay")
    cfg["m1_semantic"].update(m1)
    return cfg


def _new_run(tmp_path) -> Path:
    run = tmp_path / "pair"
    run.mkdir()
    src, gen = _page(tmp_path / "s.png"), _page(tmp_path / "g.png")
    (run / "run.json").write_text(json.dumps({"src_images": [src], "cand_images": [gen], "seed": 7}),
                                  encoding="utf-8")
    return run


def _setup(tmp_path, missing_answer="false") -> Path:
    run = _new_run(tmp_path)
    _answer(run, "S_src", {"complete": True, "scope": "all business fields", "exclusions": [],
                           "sections": [S1, S2], "unreadable": []})
    _answer(run, "S_gen", {"complete": True, "sections": [S1, S2], "unreadable": []})
    person = {"id": "g1", "role": "applicant", "repeatable": False, "evidence": {"page": 1, "region": "top"}}
    _answer(run, "R_src_S1", {"truncated": False,
                              "fields": [_field("f1", "성명", "applicant/name"),
                                         _field("f2", "생년월일", "applicant/birth")],
                              "groups": [person],
                              "schema_edges": [{"source": "f1", "predicate": "belongs_to", "target": "g1"},
                                               {"source": "f2", "predicate": "belongs_to", "target": "g1"},
                                               {"source": "f1", "predicate": "belongs_to", "target": "nowhere"}]})
    _answer(run, "R_gen_S1", {"truncated": False, "fields": [_field("f1", "성명", "applicant/name")],
                              "groups": [person],
                              "schema_edges": [{"source": "f1", "predicate": "belongs_to", "target": "g1"}]})
    for side in ("src", "gen"):
        _answer(run, f"R_{side}_S2", {"truncated": False, "fields": [_field("f1", "금액", "txn/amount")]})
    _answer(run, "X_src", {"schema_edges": [{"source": "S2.f1", "predicate": "qualified_by", "target": "S1.g1"},
                                            {"source": "S1.f1", "predicate": "belongs_to", "target": "S1.g1"}]})
    _answer(run, "X_gen", {"schema_edges": [{"source": "S2.f1", "predicate": "qualified_by", "target": "S1.g1"}]})
    _answer(run, "P_pair", {"groups": [{"src": ["S1"], "gen": ["S1"], "evidence": "same applicant block"},
                                       {"src": ["S2"], "gen": ["S2"], "evidence": "same table"}],
                            "unmatched_src": [], "unmatched_gen": []})
    _answer(run, "L_S1__S1", {"A_matches": [{"src": "S1.f1", "cand": "S1.f1", "verdict": "equivalent"}],
                              "B_node_map": [{"src": "S1.f1", "cand": "S1.f1", "verdict": "equivalent"},
                                             {"src": "S1.g1", "cand": "S1.g1", "verdict": "equivalent"}]})
    _answer(run, "L_S2__S2", {"A_matches": [{"src": "S2.f1", "cand": "S2.f1", "verdict": "equivalent"}],
                              "B_node_map": [{"src": "S2.f1", "cand": "S2.f1", "verdict": "equivalent"}]})
    # propositions: A_FN:S1.f2, B_FN:S1.e2 (its edge), two controls; verify_batch 2 -> two calls
    answers = {"answers": {"A_FN:S1.f2": missing_answer, "B_FN:S1.e2": missing_answer,
                           "CTRL:S1.f1|S1.f1": "true", "CTRL:S2.f1|S2.f1": "true"}}
    _answer(run, "V_verify_1", answers)
    _answer(run, "V_verify_2", answers)
    return run


def test_split_pair_finds_the_deleted_field(tmp_path):
    run = _setup(tmp_path)
    res = driver.run(run, _cfg(verify_batch=2))
    assert res["mode"] == "split" and res["prompt_version"].startswith("p2-")
    assert res["status"] == "fail"
    assert (res["M1_A"]["tp"], res["M1_A"]["fn"], res["M1_A"]["fp"]) == (2, 1, 0)
    bs = res["M1_B"]["schema"]
    assert (bs["tp"], bs["fn"], bs["fp"]) == (2, 1, 0)           # S1.e1 and the cross edge X1 kept
    obs = json.loads((run / "obs_src.json").read_text(encoding="utf-8"))
    assert {f["id"] for f in obs["fields"]} == {"S1.f1", "S1.f2", "S2.f1"}
    assert [e["id"] for e in obs["schema_edges"] if e["id"].startswith("X")] == ["X1"]
    assert obs["unknown"][0]["item"]["reason"].startswith("endpoint")   # edge to "nowhere" dropped
    trace = json.loads((run / "trace.json").read_text(encoding="utf-8"))
    assert [b["call"] for b in trace["verification_batches"]] == ["V_verify_1", "V_verify_2"]
    assert trace["cross_dropped"]["src"][0]["reason"].startswith("both ends")
    assert (run / "crops" / "src" / "S2.png").is_file()
    # the report reads the merged observations and names the deleted field
    out = run.parent
    (out / "inputs.jsonl").write_text(json.dumps({"pair_id": "pair", "src": [], "gen": []}) + "\n", encoding="utf-8")
    assert "생년월일" in render(out).read_text(encoding="utf-8")


def test_unconfirmed_defect_becomes_unknown(tmp_path):
    run = _setup(tmp_path, missing_answer="unknown")
    res = driver.run(run, _cfg(verify_batch=2))
    assert res["status"] == "unknown" and res["M1_A"]["score"] is None


def test_relay_stops_once_per_stage(tmp_path):
    run = _new_run(tmp_path)
    with pytest.raises(PendingCall):
        driver.run(run, _cfg())
    assert (run / "S_src" / "request.md").is_file() and (run / "S_gen" / "request.md").is_file()
    _answer(run, "S_src", {"complete": True, "scope": "all", "exclusions": [], "sections": [S1, S2]})
    _answer(run, "S_gen", {"complete": True, "sections": [S1]})
    with pytest.raises(PendingCall):
        driver.run(run, _cfg())
    assert sorted(p.parent.name for p in run.glob("R_*/request.md")) == ["R_gen_S1", "R_src_S1", "R_src_S2"]
    request = (run / "R_src_S2" / "request.md").read_text(encoding="utf-8")
    assert "page 1, role \"거래 내역\"" in request and "scope: all" in request


def test_bad_answer_is_asked_again_then_fails(tmp_path):
    run = _new_run(tmp_path)
    _answer(run, "S_src", {"complete": True, "scope": "all", "sections": [S1, {**S2, "id": "S1"}]})
    _answer(run, "S_gen", {"complete": True, "sections": [S1]})
    with pytest.raises(PendingCall):              # duplicate id: rejected, asked once more
        driver.run(run, _cfg())
    assert (run / "S_src" / "response.rejected1.txt").is_file()
    _answer(run, "S_src", {"complete": True, "scope": "all", "sections": [S1, {**S2, "id": "S1"}]})
    with pytest.raises(CheckError, match="sections not usable"):
        driver.run(run, _cfg())


def test_pairing_must_place_every_section():
    ok = ck.pairing({"groups": [{"src": ["S1"], "gen": ["S1", "S2"]}], "unmatched_src": ["S2"]},
                    ["S1", "S2"], ["S1", "S2"])
    assert ok["groups"][0]["gen"] == ["S1", "S2"]
    with pytest.raises(CheckError, match="not placed"):
        ck.pairing({"groups": [{"src": ["S1"], "gen": ["S1"]}]}, ["S1", "S2"], ["S1"])
    with pytest.raises(CheckError, match="more than once"):
        ck.pairing({"groups": [{"src": ["S1"], "gen": ["S1"]}, {"src": ["S1"], "gen": ["S2"]}]},
                   ["S1"], ["S1", "S2"])


def test_whole_mode_still_runs_the_four_stages(tmp_path):
    run = _new_run(tmp_path)
    with pytest.raises(PendingCall) as e:
        driver.run(run, _cfg(mode="whole"))
    assert Path(e.value.request_path).parent.name == "R1_source"
