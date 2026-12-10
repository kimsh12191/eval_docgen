"""score_against_truth.py on synthetic run folders (no model calls)."""
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import score_against_truth as sr  # noqa: E402

DATA = REPO / "pipelines" / "m1_semantic" / "datasets" / "controlled_v41"
TRUTH = sr.load_truth(DATA / "ground_truth" / "expected.jsonl")


def _m1(fp_a, fn_a, fp_b, fn_b, status, null=False):
    s = None if null else 0.9
    return {"M1_A": {"tp": 10, "fp": fp_a, "fn": fn_a, "edit_ops": fp_a + fn_a, "score": s},
            "M1_B": {"score": s,
                     "schema": {"tp": 10, "fp": fp_b, "fn": fn_b, "edit_ops": fp_b + fn_b, "score": s},
                     "instance": {"valid": 1, "invalid": 0, "unknown": 0, "score": 1.0}},
            "status": status}


def _write(tmp, pid, m1):
    d = tmp / pid
    d.mkdir(parents=True)
    (d / "m1.json").write_text(json.dumps(m1))


def _oracle(tmp):
    for pid, t in TRUTH.items():
        e = t["expected"]
        if e["A"] is None:
            _write(tmp, pid, _m1(0, 0, 0, 0, "unknown", null=True))
        else:
            _write(tmp, pid, _m1(e["A"]["fp"], e["A"]["fn"], e["B"]["fp"], e["B"]["fn"],
                                 sr.expected_status(e)))


def test_oracle_run_scores_perfectly(tmp_path):
    _oracle(tmp_path)
    s = sr.summarize(sr.score_dir(tmp_path, TRUTH))
    assert s["ran"] == 336 and s["status_agreement"] == 1.0
    for comp in ("A", "B_schema"):
        assert s[comp]["sensitivity"] == 1.0
        assert s[comp]["false_alarm_rate"] == 0.0
        assert s[comp]["exact_count_rate"] == 1.0


def test_always_pass_run_misses_every_defect(tmp_path):
    for pid in TRUTH:
        _write(tmp_path, pid, _m1(0, 0, 0, 0, "pass"))
    s = sr.summarize(sr.score_dir(tmp_path, TRUTH))
    assert s["A"]["sensitivity"] == 0.0 and s["A"]["false_alarm_rate"] == 0.0
    assert s["status_confusion"]["fail->pass"] > 0


def test_always_fail_run_alarms_on_every_clean_pair(tmp_path):
    for pid in TRUTH:
        _write(tmp_path, pid, _m1(1, 0, 1, 0, "fail"))
    s = sr.summarize(sr.score_dir(tmp_path, TRUTH))
    assert s["A"]["false_alarm_rate"] == 1.0 and s["A"]["sensitivity"] == 1.0


def test_missing_pairs_and_consistency(tmp_path):
    a, b = tmp_path / "r1", tmp_path / "r2"
    _write(a, "P0001", _m1(0, 2, 0, 2, "fail"))
    _write(b, "P0001", _m1(0, 1, 0, 2, "fail"))
    rows_a, rows_b = sr.score_dir(a, TRUTH), sr.score_dir(b, TRUTH)
    assert sr.summarize(rows_a)["ran"] == 1
    c = sr.consistency([rows_a, rows_b])
    assert c["identical_status_rate"] == 1.0
    assert c["A"]["max_spread"] == 1 and c["B_schema"]["identical_edit_ops_rate"] == 1.0


def test_cli_writes_json(tmp_path):
    _oracle(tmp_path / "r1")
    _oracle(tmp_path / "r2")
    sr.main(["--truth", str(DATA / "ground_truth" / "expected.jsonl"), str(tmp_path / "r1"), str(tmp_path / "r2"),
             "--out", str(tmp_path / "v.json")])
    v = json.loads((tmp_path / "v.json").read_text())
    assert v["per_run"][0]["summary"]["status_agreement"] == 1.0
    assert v["consistency"]["identical_status_rate"] == 1.0
