"""H5: aggregation reproduces technical_report/v0/replay_m1_report.py, plus rule tests."""
import contextlib
import importlib.util
import io
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
REPO = HERE.parents[3]
sys.path.insert(0, str(REPO))
from pipelines.m1_semantic import aggregate as ag  # noqa: E402
from pipelines.common.scoring import defect_score  # noqa: E402
TOL = 1e-12


def _replay_rows():
    spec = importlib.util.spec_from_file_location(
        "replay", REPO / "technical_report/v0/replay_m1_report.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        mod.main()
    return json.loads(buf.getvalue())["scoped_replay"]


def test_replay_raw_reproduced():
    """raw F1 and the defect counts still reproduce the v0 replay; the score now comes from the
    defect curve (common/scoring.py), not the old 0.95 cap."""
    rows = _replay_rows()
    assert len(rows) == 15  # 2 invoice directions + 5 + 4 + 4
    checked = 0
    for case, comps in rows.items():
        for comp, r in comps.items():
            if comp == "B_instance":
                ours = ag.instance_component(r["valid"], r["invalid"])
            else:
                ours = ag.f1_component(r["tp"], r["fp"], r["fn"])
            assert abs(ours["raw"] - r["raw"]) < TOL, (case, comp)
            assert ours["edit_ops"] == r["edit_ops"], (case, comp)
            assert abs(ours["score"] - defect_score(r["edit_ops"])) < TOL, (case, comp)
            checked += 1
    assert checked == 20


def test_defect_curve():
    assert defect_score(0) == 1.0
    assert abs(defect_score(1) - 0.7) < TOL
    assert round(defect_score(2), 3) == 0.538 and round(defect_score(10), 3) == 0.189
    assert round(ag.f1_component(40, 0, 1)["raw"], 4) == 0.9877   # 41-field ladder: raw barely moves
    assert abs(ag.f1_component(40, 0, 1)["score"] - 0.7) < TOL     # but one defect costs 0.3
    assert abs(ag.instance_component(4, 6)["score"] - defect_score(6)) < TOL
    assert abs(ag.f1_component(1, 0, 1, first=0.5)["score"] - 0.5) < TOL


def _obs(fields, groups=(), edges=()):
    return {"fields": [{"id": f} for f in fields], "groups": [{"id": g} for g in groups],
            "schema_edges": [{"id": e[0], "source": e[1], "predicate": e[2], "target": e[3]}
                             for e in edges]}


def test_one_to_one_reuse_goes_unknown():
    src, cand = _obs(["s1", "s2"]), _obs(["c1"])
    a = ag.score_A(src, cand, [{"src": "s1", "cand": "c1", "verdict": "equivalent"},
                               {"src": "s2", "cand": "c1", "verdict": "equivalent"}])
    assert a["matched"] == [] and set(a["unknown_src"]) == {"s1", "s2"}
    assert a["missing"] == [] and a["extra"] == []


EMPTY_B = {"matched": [], "missing": [], "extra": [], "unknown_src": [], "unknown_cand": []}
EMPTY_I = {"valid": [], "invalid": [], "unknown": []}


def test_A_counts_missing_and_extra():
    src, cand = _obs(["s1", "s2", "s3"]), _obs(["c1", "c2", "c9"])
    a = ag.score_A(src, cand, [{"src": "s1", "cand": "c1", "verdict": "equivalent"},
                               {"src": "s2", "cand": "c2", "verdict": "equivalent"}])
    assert a["missing"] == ["s3"] and a["extra"] == ["c9"]
    r = ag.finalize(a, dict(EMPTY_B), dict(EMPTY_I))
    assert r["M1_A"]["tp"] == 2 and r["M1_A"]["edit_ops"] == 2 and r["defects"] == 2
    assert abs(r["M1_A"]["score"] - defect_score(2)) < TOL and r["status"] == "fail"
    assert abs(r["M1_A"]["raw"] - 4 / 6) < TOL


def test_role_swap_is_one_FN_one_FP_in_B():
    # source: id belongs_to grantor ; candidate: id belongs_to debtor
    src = _obs(["id"], ["grantor", "debtor"], [("e1", "id", "belongs_to", "grantor")])
    cand = _obs(["id2"], ["grantor2", "debtor2"], [("x1", "id2", "belongs_to", "debtor2")])
    nm = [{"src": "id", "cand": "id2", "verdict": "equivalent"},
          {"src": "grantor", "cand": "grantor2", "verdict": "equivalent"},
          {"src": "debtor", "cand": "debtor2", "verdict": "equivalent"}]
    b = ag.score_B_schema(src, cand, nm)
    assert b["missing"] == ["e1"] and b["extra"] == ["x1"] and b["matched"] == []


def _unknown_field_case():
    """s2 was left unsettled by the readers (its section could not be located)."""
    src, cand = _obs(["s1", "s2"]), _obs(["c1"])
    a = ag.score_A(src, cand, [{"src": "s1", "cand": "c1", "verdict": "equivalent"},
                               {"src": "s2", "cand": None, "verdict": "unknown"}])
    b, inst = dict(EMPTY_B), {"valid": [], "invalid": [], "unknown": ["I:r1"]}
    assert a["unknown_src"] == ["s2"]
    moved = ag.unknowns_to_claims(a, b, inst)
    assert moved["A_missing"] == ["s2"] and moved["I_invalid"] == ["I:r1"]
    assert a["missing"] == ["s2"] and a["unknown_src"] == [] and inst["invalid"] == ["I:r1"]
    props = ag.select_propositions(a, b, inst, seed=1)
    assert [p["qid"] for p in props] == ["A_FN:s2", "I_INV:I:r1", "CTRL:s1|c1"]
    return a, b, inst, props


def test_unsettled_item_refuted_by_verification_is_not_a_defect():
    a, b, inst, props = _unknown_field_case()
    log = ag.apply_verification(a, b, inst, props, {
        "A_FN:s2": {"answer": "true", "evidence": "p1 top"},     # the field is there
        "I_INV:I:r1": "false", "CTRL:s1|c1": "true"})
    r = ag.finalize(a, b, inst)
    assert ("s2", "g:s2") in a["matched"] and r["M1_A"]["score"] == 1.0
    assert inst["valid"] == ["I:r1"] and r["status"] == "pass" and r["defects"] == 0
    assert log[0]["final"] == "not_defect" and log[0]["evidence"] == "p1 top"


def test_unsettled_verification_keeps_the_defect():
    a, b, inst, props = _unknown_field_case()
    ag.apply_verification(a, b, inst, props, {"A_FN:s2": "unknown", "I_INV:I:r1": "true",
                                              "CTRL:s1|c1": "true"})
    r = ag.finalize(a, b, inst)
    assert r["M1_A"]["fn"] == 1 and abs(r["M1_A"]["score"] - 0.7) < TOL
    assert r["M1_B"]["instance"]["invalid"] == 1 and r["status"] == "fail" and r["defects"] == 2


def test_refuted_control_counts_a_missing_field():
    src, cand = _obs(["s1"]), _obs(["c1"])
    a = ag.score_A(src, cand, [{"src": "s1", "cand": "c1", "verdict": "equivalent"}])
    b, inst = dict(EMPTY_B), dict(EMPTY_I)
    props = ag.select_propositions(a, b, inst, seed=1)
    ag.apply_verification(a, b, inst, props, {"CTRL:s1|c1": "unknown"})
    r = ag.finalize(a, b, inst)
    assert a["matched"] == [] and a["missing"] == ["s1"] and r["status"] == "fail"


def test_finalize_refuses_leftover_unknowns():
    a = {"matched": [], "missing": [], "extra": [], "unknown_src": ["s1"], "unknown_cand": []}
    try:
        ag.finalize(a, dict(EMPTY_B), dict(EMPTY_I))
    except ValueError:
        return
    raise AssertionError("leftover unknown must not be scored")


def test_instance_not_applicable_uses_schema():
    a = {"matched": [("s", "c")], "missing": [], "extra": [], "unknown_src": [], "unknown_cand": []}
    b = {"matched": [("e", "x")], "missing": [], "extra": [], "unknown_src": [], "unknown_cand": []}
    r = ag.finalize(a, b, dict(EMPTY_I))
    assert r["overall"]["score"] == 1.0 and r["status"] == "pass"
    assert r["M1_B"]["instance"]["status"] == "not_applicable"


def test_overall_is_the_curve_of_summed_defects():
    a = {"matched": [("s", "c")], "missing": [], "extra": [], "unknown_src": [], "unknown_cand": []}
    b = {"matched": [("e", "x")], "missing": [], "extra": [], "unknown_src": [], "unknown_cand": []}
    inst = {"valid": ["v1", "v2", "v3", "v4"], "invalid": ["i1", "i2", "i3", "i4", "i5", "i6"],
            "unknown": []}
    r = ag.finalize(a, b, inst)
    assert abs(r["overall"]["score"] - defect_score(6)) < TOL and r["status"] == "fail"
    assert r["overall"]["parts"]["B_instance"] == {"defects": 6, "score": defect_score(6)}
    assert r["overall"]["parts"]["A"]["defects"] == 0 and r["defects"] == 6
    assert abs(r["M1_B"]["instance"]["raw"] - 0.4) < TOL
