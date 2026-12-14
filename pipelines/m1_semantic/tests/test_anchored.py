"""Anchored mode end to end on a synthetic pair with prepared answers (no model calls)."""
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

S1 = {"id": "S1", "role": "인적사항", "evidence": "신청인 인적사항", "bbox": [50, 50, 950, 300]}
S2 = {"id": "S2", "role": "거래 내역", "evidence": "거래일자 / 금액", "bbox": [50, 400, 950, 900]}


def _page(path: Path) -> str:
    from PIL import Image
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", (400, 600), "white").save(path)
    return str(path)


def _answer(run: Path, name: str, obj) -> None:
    d = run / name
    d.mkdir(parents=True, exist_ok=True)
    (d / "response.txt").write_text(json.dumps(obj, ensure_ascii=False), encoding="utf-8")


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


def _source(run):
    _answer(run, "S_src_p1", {"complete": True, "sections": [S1, S2]})
    _answer(run, "R_src_p1-S1", {"truncated": False,
                                 "fields": [_field("f1", "성명", "applicant/name"),
                                            _field("f2", "생년월일", "applicant/birth")],
                                 "groups": [{"id": "g1", "role": "applicant", "repeatable": False}],
                                 "schema_edges": [{"source": "f1", "predicate": "belongs_to", "target": "g1"},
                                                  {"source": "f2", "predicate": "belongs_to", "target": "g1"}]})
    _answer(run, "R_src_p1-S2", {"truncated": False, "fields": [_field("f1", "금액", "txn/amount")]})
    _answer(run, "X_src", {"schema_edges": [{"source": "p1-S2.f1", "predicate": "qualified_by",
                                             "target": "p1-S1.g1"}]})


def _setup(tmp_path, extra_block_fields, verify="false"):
    run = _new_run(tmp_path)
    _source(run)
    _answer(run, "G_gen_p1", {"found": [{"id": "p1-S1", "bbox": [60, 40, 940, 320]},
                                        {"id": "p1-S2", "bbox": [50, 420, 950, 880]}],
                              "extra": [{"role": "안내", "evidence": "유의사항", "bbox": [50, 900, 950, 990]}]})
    _answer(run, "C_p1-S1", {"fields": [{"id": "p1-S1.f1", "status": "present", "seen_label": "성명"},
                                        {"id": "p1-S1.f2", "status": "absent"}],
                             "relations": [{"id": "p1-S1.e1", "holds": "yes"}, {"id": "p1-S1.e2", "holds": "no"}]})
    _answer(run, "C_p1-S2", {"fields": [{"id": "p1-S2.f1", "status": "present", "seen_label": "거래금액"}],
                             "extra_fields": [{"label": "비고", "type": "text"}]})
    _answer(run, "E_p1.x1", {"fields": extra_block_fields})
    _answer(run, "XC_gen", {"relations": [{"id": "X1", "holds": "yes"}]})
    _answer(run, "V_verify_1", {"answers": {q: verify for q in (
        "A_FN:p1-S1.f2", "A_FP:g:x1", "A_FP:g:x2", "B_FN:p1-S1.e2")} | {
        "CTRL:p1-S1.f1|g:p1-S1.f1": "true", "CTRL:p1-S2.f1|g:p1-S2.f1": "true"}})
    return run


def test_deleted_field_and_extra_fields_are_counted(tmp_path):
    run = _setup(tmp_path, [{"label": "광고 문구", "type": "text"}])
    res = driver.run(run, _cfg())
    assert res["mode"] == "anchored" and res["prompt_version"].startswith("p4-")
    assert res["status"] == "fail"
    assert (res["M1_A"]["tp"], res["M1_A"]["fn"], res["M1_A"]["fp"]) == (2, 1, 2)
    bs = res["M1_B"]["schema"]
    assert (bs["tp"], bs["fn"], bs["fp"]) == (2, 1, 0)          # S1.e1 and the cross relation X1 hold
    cand = json.loads((run / "obs_cand.json").read_text(encoding="utf-8"))
    assert {f["label"] for f in cand["fields"]} == {"성명", "거래금액", "비고", "광고 문구"}
    trace = json.loads((run / "trace.json").read_text(encoding="utf-8"))
    assert trace["field_checks"]["p1-S1.f2"]["status"] == "absent"
    out = run.parent
    (out / "inputs.jsonl").write_text(json.dumps({"pair_id": "pair", "src": [], "gen": []}) + "\n", encoding="utf-8")
    assert "생년월일" in render(out).read_text(encoding="utf-8")


def test_field_moved_to_another_block_is_present_but_leaves_its_group(tmp_path):
    run = _setup(tmp_path, [{"label": "생년월일", "type": "date", "same_as": "p1-S1.f2"}])
    _answer(run, "V_verify_1", {"answers": {"A_FP:g:x1": "false", "B_FN:p1-S1.e2": "false",
                                            "CTRL:p1-S1.f1|g:p1-S1.f1": "true", "CTRL:p1-S1.f2|g:p1-S1.f2": "true",
                                            "CTRL:p1-S2.f1|g:p1-S2.f1": "true"}})
    res = driver.run(run, _cfg())
    assert (res["M1_A"]["tp"], res["M1_A"]["fn"], res["M1_A"]["fp"]) == (3, 0, 1)
    assert res["M1_B"]["schema"]["fn"] == 1                     # 생년월일 no longer belongs to the applicant group
    trace = json.loads((run / "trace.json").read_text(encoding="utf-8"))
    assert trace["field_checks"]["p1-S1.f2"]["moved_to"] == "p1.x1"


def test_missing_section_makes_its_fields_absent(tmp_path):
    run = _new_run(tmp_path)
    _source(run)
    _answer(run, "G_gen_p1", {"found": [{"id": "p1-S1", "bbox": [60, 40, 940, 320]}]})
    _answer(run, "C_p1-S1", {"fields": [{"id": "p1-S1.f1", "status": "present", "seen_label": "성명"},
                                        {"id": "p1-S1.f2", "status": "present", "seen_label": "생년월일"}],
                             "relations": [{"id": "p1-S1.e1", "holds": "yes"}, {"id": "p1-S1.e2", "holds": "yes"}]})
    _answer(run, "XC_gen", {"relations": [{"id": "X1", "holds": "no"}]})
    with pytest.raises(PendingCall):
        driver.run(run, _cfg())
    trace_props = (run / "V_verify_1" / "request.md").read_text(encoding="utf-8")
    assert "A_FN:p1-S2.f1" in trace_props


def _unlocated_section_run(tmp_path):
    """S1 is on the generated page but its boundary cannot be seen: its fields are unsettled."""
    run = _new_run(tmp_path)
    _source(run)
    _answer(run, "G_gen_p1", {"found": [{"id": "p1-S2", "bbox": [50, 420, 950, 880]}],
                              "unresolved": [{"id": "p1-S1", "reason": "header row runs into the title"}]})
    _answer(run, "C_p1-S2", {"fields": [{"id": "p1-S2.f1", "status": "present", "seen_label": "금액"}]})
    _answer(run, "XC_gen", {"relations": [{"id": "X1", "holds": "yes"}]})
    with pytest.raises(PendingCall):
        driver.run(run, _cfg())
    import re
    qids = re.findall(r"^- (\S+): ", (run / "V_verify_1" / "request.md").read_text(encoding="utf-8"), re.M)
    return run, qids


def test_unsettled_fields_go_to_verification_and_refuted_ones_match(tmp_path):
    run, qids = _unlocated_section_run(tmp_path)
    assert {"A_FN:p1-S1.f1", "A_FN:p1-S1.f2"} <= set(qids)
    _answer(run, "V_verify_1", {"answers": {q: {"answer": "false" if q.startswith("I_") else "true",
                                                "evidence": "page 1 top"} for q in qids}})
    res = driver.run(run, _cfg())
    assert res["status"] == "pass" and res["defects"] == 0 and res["M1_A"]["score"] == 1.0
    trace = json.loads((run / "trace.json").read_text(encoding="utf-8"))
    assert set(trace["unsettled_proposed_as_defects"]["A_missing"]) == {"p1-S1.f1", "p1-S1.f2"}
    assert "header row runs into the title" in trace["section_states"]["p1-S1"]["reason"]
    v = {x["qid"]: x for x in trace["verification_log"]}
    assert v["A_FN:p1-S1.f1"]["final"] == "not_defect" and v["A_FN:p1-S1.f1"]["evidence"] == "page 1 top"
    assert v["A_FN:p1-S1.f1"]["text"].startswith("The candidate document contains")


def test_unsettled_fields_that_verification_cannot_settle_are_defects(tmp_path):
    run, qids = _unlocated_section_run(tmp_path)
    _answer(run, "V_verify_1", {"answers": {q: ("unknown" if q.startswith("A_FN") else "true") for q in qids}})
    res = driver.run(run, _cfg())
    assert res["status"] == "fail" and res["M1_A"]["fn"] == 2
    assert abs(res["M1_A"]["score"] - 1 / (1 + 2 * (1 / 0.7 - 1))) < 1e-9


def test_unanswered_verification_is_an_evaluation_error(tmp_path):
    run, qids = _unlocated_section_run(tmp_path)
    _answer(run, "V_verify_1", {"answers": {q: "true" for q in qids[1:]}})
    with pytest.raises(PendingCall):              # asked again once (format_retries)
        driver.run(run, _cfg())
    _answer(run, "V_verify_1", {"answers": {q: "true" for q in qids[1:]}})
    with pytest.raises(CheckError, match="verification"):
        driver.run(run, _cfg())


def test_failed_section_check_is_an_evaluation_error(tmp_path):
    run = _setup(tmp_path, [{"label": "광고 문구", "type": "text"}])
    _answer(run, "C_p1-S2", ["not", "an", "object"])
    (run / "C_p1-S2" / "response.rejected1.txt").write_text("{}", encoding="utf-8")   # retry used up
    with pytest.raises(CheckError, match="C:p1-S2"):
        driver.run(run, _cfg())


def test_relay_stops_per_stage_and_generated_reader_gets_no_source_positions(tmp_path):
    run = _new_run(tmp_path)
    with pytest.raises(PendingCall):
        driver.run(run, _cfg())
    assert (run / "S_src_p1" / "request.md").is_file()
    _answer(run, "S_src_p1", {"complete": True, "sections": [S1, S2]})
    with pytest.raises(PendingCall):
        driver.run(run, _cfg())
    asked = sorted(p.parent.name for p in run.glob("*/request.md"))
    assert asked == ["G_gen_p1", "R_src_p1-S1", "R_src_p1-S2", "S_src_p1"]
    locate = (run / "G_gen_p1" / "request.md").read_text(encoding="utf-8")
    assert '"evidence":"신청인 인적사항"' in locate and "950" not in locate.split("For every source section")[0]


def test_compare_check_never_guesses_presence():
    reading = {"fields": [{"id": "a"}, {"id": "b"}, {"id": "c"}], "groups": [], "schema_edges": [{"id": "e"}],
               "records": []}
    got = ck.compare({"fields": [{"id": "a", "status": "present"}, {"id": "b", "status": "present",
                                                                    "seen_label": "B"}]}, reading, set())
    assert got["fields"]["a"]["status"] == "unsure"        # present without the label it saw
    assert got["fields"]["b"]["status"] == "present"
    assert got["fields"]["c"]["status"] == "unsure"        # not answered
    assert got["relations"]["e"] == "unsure"


def test_source_section_ids_are_checked():
    with pytest.raises(CheckError, match="bad section id"):
        ck.source_sections({"sections": [{"id": "p1-S1", "bbox": [0, 0, 10, 10]}]})


def test_prompts_share_the_scope_and_name_the_target_block():
    from pipelines.m1_semantic import anchored_prompts as pr
    texts = [pr.source_sections(1, 1, 15), pr.locate(1, 1, [{"id": "p1-S1", "role": "r", "evidence": "e"}]),
             pr.compare("p1-S1", "r", {"fields": [], "groups": [], "schema_edges": [], "records": []}, []),
             pr.extra_block([]), pr.section_reader(1, "신청인", "신청인 인적사항")]
    assert all(pr.SCOPE_TEXT in t for t in texts)
    assert 'the block identified by "신청인 인적사항"' in texts[-1] and "ignore them" in texts[-1]


def test_verification_names_documents_not_image_numbers():
    from pipelines.m1_semantic import anchored_prompts as pr
    src = {"fields": [{"id": "a", "label": "생년월일", "type": "date", "role_path": "신청인/생년월일",
                       "evidence": {"page": 2, "section": "p2-S1", "region": "우상"}}]}
    text = pr.proposition({"kind": "field_missing", "target": "a"}, src, {}, [])
    assert text == ('The candidate document contains a field equivalent to the source field "생년월일" '
                    '(date, role 신청인/생년월일, page 2, 우상).')


def test_overlapping_sections_with_the_same_label_are_flagged():
    sections = [{"id": "p1-S1", "page": 1, "bbox": [0, 0, 1000, 700]},
                {"id": "p1-S2", "page": 1, "bbox": [0, 400, 1000, 1000]},
                {"id": "p2-S1", "page": 2, "bbox": [0, 0, 1000, 1000]}]
    reads = {"p1-S1": {"fields": [{"id": "p1-S1.f1", "label": "합 계"}]},
             "p1-S2": {"fields": [{"id": "p1-S2.f4", "label": "합계"}]},
             "p2-S1": {"fields": [{"id": "p2-S1.f1", "label": "합계"}]}}
    assert driver.possible_duplicates(sections, reads) == [{"label": "합 계", "fields": ["p1-S1.f1", "p1-S2.f4"]}]


def test_split_table_parts_are_read_with_the_first_part_ids(tmp_path):
    run = _new_run(tmp_path)
    head = {"id": "S1", "role": "거래 내역", "evidence": "거래일자 / 금액", "bbox": [50, 50, 950, 500]}
    tail = {"id": "S2", "role": "거래 내역", "evidence": "거래일자 / 금액", "bbox": [50, 500, 950, 950],
            "continues": "S1"}
    _answer(run, "S_src_p1", {"complete": True, "sections": [head, tail]})
    with pytest.raises(PendingCall):
        driver.run(run, _cfg())
    assert not (run / "R_src_p1-S2").exists()                 # the later part waits for the first
    _answer(run, "R_src_p1-S1", {"truncated": False,
                                 "fields": [_field("f1", "금액", "거래/1행/금액"), _field("f2", "금액", "거래/2행/금액")],
                                 "groups": [{"id": "g1", "role": "거래 행", "repeatable": True}],
                                 "schema_edges": [{"source": "f1", "predicate": "belongs_to", "target": "g1"},
                                                  {"source": "f2", "predicate": "belongs_to", "target": "g1"}],
                                 "records": [{"id": "r1", "group_id": "g1", "member_ids": ["f1"]},
                                             {"id": "r2", "group_id": "g1", "member_ids": ["f2"]}]})
    _answer(run, "G_gen_p1", {"found": [{"id": "p1-S1", "bbox": [50, 50, 950, 950]}],
                              "merged": [{"id": "p1-S2", "with": "p1-S1"}]})
    with pytest.raises(PendingCall):
        driver.run(run, _cfg())
    cont = (run / "R_cont_p1-S2" / "request.md").read_text(encoding="utf-8")
    assert '"id":"p1-S1.g1"' in cont
    _answer(run, "R_cont_p1-S2", {"truncated": False, "fields": [_field("f1", "금액", "거래/3행/금액")],
                                  "schema_edges": [{"source": "f1", "predicate": "belongs_to", "target": "p1-S1.g1"}],
                                  "records": [{"id": "r1", "group_id": "p1-S1.g1", "member_ids": ["f1"]}]})
    with pytest.raises(PendingCall):
        driver.run(run, _cfg())
    note = (run / "C_p1-S2" / "request.md").read_text(encoding="utf-8")
    assert "rows after the first 2 rows of that table" in note
    obs = json.loads(json.dumps(driver._qualify("p1-S2", 1, ck.section_read(
        {"fields": [{"id": "f1"}], "schema_edges": [{"source": "f1", "predicate": "belongs_to", "target": "p1-S1.g1"}],
         "records": [{"id": "r1", "group_id": "p1-S1.g1", "member_ids": ["f1"]}]}, {"p1-S1.g1"}), {"p1-S1.g1"})))
    assert obs["schema_edges"][0]["target"] == "p1-S1.g1" and obs["records"][0]["group_id"] == "p1-S1.g1"


def test_continues_must_name_an_earlier_part():
    got = ck.source_sections({"sections": [{"id": "S1", "bbox": [0, 0, 10, 10], "continues": "S2"},
                                           {"id": "S2", "bbox": [0, 10, 10, 20], "continues": "S1"}]})
    assert [s["continues"] for s in got["sections"]] == [None, "S1"]


def test_reader_prompts_no_longer_paste_the_skill_procedure():
    from pipelines.m1_semantic import anchored_prompts as pr
    r = pr.section_reader(1, "신청인", "신청인 인적사항")
    assert "V4 reader" not in r and "instance_audit" not in r and "audit" not in r
    v = pr.verify([("q1", "x")], 1, 1)
    assert "Small-defect verification" not in v and "look through all of that" in v


def test_touching_sections_are_not_flagged():
    sections = [{"id": "p1-S1", "page": 1, "bbox": [0, 0, 1000, 505]},
                {"id": "p1-S2", "page": 1, "bbox": [0, 495, 1000, 1000]}]
    reads = {"p1-S1": {"fields": [{"id": "p1-S1.f1", "label": "구분"}]},
             "p1-S2": {"fields": [{"id": "p1-S2.f1", "label": "구분"}]}}
    assert driver.possible_duplicates(sections, reads) == []


def test_removed_rows_are_not_checked_and_moved_rows_are_checked_where_they_went():
    src = {"sections": [{"id": "A"}, {"id": "B"}],
           "fields": [], "groups": [], "schema_edges": [],
           "records": [{"id": "A.r1", "section": "A", "group_id": "A.g1"},
                       {"id": "A.r2", "section": "A", "group_id": "A.g1"}]}
    states = {"A": {"state": "found"}, "B": {"state": "found"}}
    empty = {"fields": {}, "relations": {}, "extra_fields": [], "extra_relations": []}
    compares = {"A": {**empty, "records": {"A.r1": {"status": "absent", "constraint": ""},
                                           "A.r2": {"status": "absent", "constraint": ""}}, "extra_records": []},
                "B": {**empty, "records": {}, "extra_records": [
                    {"content": "공용 (계단실)", "same_as": "A.r1", "status": "unknown", "constraint": "no rule"}]}}
    _, al, _, _ = driver.build_candidate(src, states, compares, {}, {})
    assert [(c["id"], c["status"], c["evidence"]) for c in al["instance_checks"]] == [("I:A.r1", "unknown", "B")]


def test_new_rows_are_audited_and_a_plain_addition_is_valid():
    src = {"sections": [{"id": "A"}], "fields": [], "groups": [], "schema_edges": [],
           "records": [{"id": "A.r1", "section": "A", "group_id": "A.g1"}]}
    states = {"A": {"state": "found"}}
    empty = {"fields": {}, "relations": {}, "extra_fields": [], "extra_relations": []}
    compares = {"A": {**empty, "records": {"A.r1": {"status": "valid", "constraint": ""}}, "extra_records": [
        {"content": "매출 합계", "same_as": None, "status": "invalid", "constraint": "a date sits in the amount column"},
        {"content": "추가 행", "same_as": None, "status": "valid", "constraint": ""}]}}
    _, al, _, _ = driver.build_candidate(src, states, compares, {}, {})
    got = {c["id"]: (c["status"], c.get("new_row", False)) for c in al["instance_checks"]}
    assert got == {"I:A.r1": ("valid", False), "I:new:A#1": ("invalid", True), "I:new:A#2": ("valid", True)}
    from pipelines.m1_semantic import anchored_prompts as ap
    text = ap.proposition({"kind": "instance_invalid", "target": "I:new:A#1"}, src, {"fields": []},
                          al["instance_checks"])
    assert 'the new row "매출 합계"' in text and "a date sits in the amount column" in text


def test_new_row_without_status_is_a_normal_addition():
    from pipelines.m1_semantic import checks as ck
    reading = {"fields": [], "groups": [], "schema_edges": [], "records": []}
    got = ck.compare({"fields": [], "relations": [], "records": [],
                      "extra_records": [{"content": "행"}]}, reading, set(), set())
    assert got["extra_records"][0]["status"] == "valid"


def test_verification_place_is_kept_and_a_bad_place_is_dropped():
    from pipelines.m1_semantic import checks as ck
    got = ck.answers({"answers": {
        "q1": {"answer": "true", "evidence": "p1", "where": {"src": {"page": 1, "bbox": [10, 20, 300, 40]},
                                                             "gen": None}},
        "q2": {"answer": "false", "where": {"src": {"page": 0, "bbox": [1, 2]}, "gen": "top"}},
        "q3": "unknown"}}, ["q1", "q2", "q3"])
    assert got["q1"]["where"] == {"src": {"page": 1, "bbox": [10.0, 20.0, 300.0, 40.0]}, "gen": None}
    assert got["q2"]["where"] is None and got["q3"]["where"] is None
