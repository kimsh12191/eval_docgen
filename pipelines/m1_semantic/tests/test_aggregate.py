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


def test_replay_reproduced():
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
            assert abs(ours["score"] - r["adjusted"]) < TOL, (case, comp)
            assert ours["edit_ops"] == r["edit_ops"], (case, comp)
            checked += 1
    assert checked == 20


def test_report_headline_numbers():
    assert round(ag.f1_component(3, 1, 0)["score"], 4) == 0.8571   # invoice
    assert round(ag.f1_component(40, 0, 1)["raw"], 4) == 0.9877   # 41-field ladder
    assert round(ag.f1_component(40, 0, 1)["score"], 4) == 0.95
    assert round(ag.instance_component(4, 6)["score"], 4) == 0.4    # payroll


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


def test_A_counts_missing_and_extra():
    src, cand = _obs(["s1", "s2", "s3"]), _obs(["c1", "c2", "c9"])
    a = ag.score_A(src, cand, [{"src": "s1", "cand": "c1", "verdict": "equivalent"},
                               {"src": "s2", "cand": "c2", "verdict": "equivalent"}])
    assert a["missing"] == ["s3"] and a["extra"] == ["c9"]
    r = ag.finalize(a, {"matched": [], "missing": [], "extra": [], "unknown_src": [],
                        "unknown_cand": []}, {"valid": [], "invalid": [], "unknown": []}, set())
    assert r["M1_A"]["tp"] == 2 and r["M1_A"]["edit_ops"] == 2
    assert abs(r["M1_A"]["score"] - 4 / 6) < TOL and r["status"] == "fail"  # raw 4/6 below cap 0.9025


def test_role_swap_is_one_FN_one_FP_in_B():
    # source: id belongs_to grantor ; candidate: id belongs_to debtor
    src = _obs(["id"], ["grantor", "debtor"], [("e1", "id", "belongs_to", "grantor")])
    cand = _obs(["id2"], ["grantor2", "debtor2"], [("x1", "id2", "belongs_to", "debtor2")])
    nm = [{"src": "id", "cand": "id2", "verdict": "equivalent"},
          {"src": "grantor", "cand": "grantor2", "verdict": "equivalent"},
          {"src": "debtor", "cand": "debtor2", "verdict": "equivalent"}]
    b = ag.score_B_schema(src, cand, nm)
    assert b["missing"] == ["e1"] and b["extra"] == ["x1"] and b["matched"] == []


def test_verification_refuted_defect_moves_to_unknown_and_nulls():
    src, cand = _obs(["s1", "s2"]), _obs(["c1"])
    a = ag.score_A(src, cand, [{"src": "s1", "cand": "c1", "verdict": "equivalent"}])
    b = {"matched": [], "missing": [], "extra": [], "unknown_src": [], "unknown_cand": []}
    inst = {"valid": [], "invalid": [], "unknown": []}
    props = ag.select_propositions(a, b, inst, seed=1)
    assert [p["qid"] for p in props] == ["A_FN:s2", "CTRL:s1|c1"]
    ag.apply_verification(a, b, inst, props, {"A_FN:s2": "true", "CTRL:s1|c1": "true"})
    r = ag.finalize(a, b, inst, set())
    assert r["M1_A"]["score"] is None and r["M1_A"]["unknown"] == 1
    assert r["M1_A"]["sens_raw"] == 1.0 and r["status"] == "unknown"


def test_instance_not_applicable_uses_schema():
    a = {"matched": [("s", "c")], "missing": [], "extra": [], "unknown_src": [], "unknown_cand": []}
    b = {"matched": [("e", "x")], "missing": [], "extra": [], "unknown_src": [], "unknown_cand": []}
    r = ag.finalize(a, b, {"valid": [], "invalid": [], "unknown": []}, set())
    assert r["M1_B"]["score"] == 1.0 and r["status"] == "pass"


def test_B_min_and_ambiguous_null():
    a = {"matched": [("s", "c")], "missing": [], "extra": [], "unknown_src": [], "unknown_cand": []}
    b = {"matched": [("e", "x")], "missing": [], "extra": [], "unknown_src": [], "unknown_cand": []}
    inst = {"valid": ["v1", "v2", "v3", "v4"], "invalid": ["i1", "i2", "i3", "i4", "i5", "i6"],
            "unknown": []}
    r = ag.finalize(a, b, inst, set())
    assert abs(r["M1_B"]["score"] - 0.4) < TOL and r["status"] == "fail"
    r2 = ag.finalize(a, b, {"valid": ["v"], "invalid": [], "unknown": []}, {"B_schema"})
    assert r2["M1_B"]["score"] is None and r2["status"] == "unknown"
