"""Dataset / runner / scoring / report on synthetic runs (no model calls)."""
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))
from pipelines.m1_semantic import scoring as sr  # noqa: E402
from pipelines.m1_semantic.__main__ import main as cli  # noqa: E402
from pipelines.m1_semantic.dataset import Dataset  # noqa: E402

DATA = REPO / "pipelines" / "m1_semantic" / "datasets" / "controlled_v41"
DS = Dataset.load(DATA)
TRUTH = DS.truth()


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


def test_dataset_shape():
    assert len(TRUTH) == 336
    smoke = [l for l in (DATA / "subsets" / "smoke.txt").read_text().splitlines()
             if l and not l.startswith("#")]
    assert set(smoke) <= set(TRUTH) and len(smoke) == 15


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


def test_single_pair_and_dataset_share_layout(tmp_path):
    """run on one pair and on a dataset subset produce the same <out>/<pair_id>/ layout."""
    one = Dataset.single(["a.png"], ["b.png"], "X1")
    assert [p.pair_id for p in one.pairs] == ["X1"]
    smoke = DS.select(subset="smoke")
    assert len(smoke.pairs) == 15 and DS.select(ids=["P0001"]).pairs[0].pair_id == "P0001"
    cli(["run", "--dataset", str(DATA), "--ids", "P0001", "--out", str(tmp_path / "ds")])
    cli(["run", "--src", *DS.select(ids=["P0001"]).pairs[0].src,
         "--cand", *DS.select(ids=["P0001"]).pairs[0].cand, "--pair-id", "P0001", "--out", str(tmp_path / "one")])
    for d in ("ds", "one"):
        assert (tmp_path / d / "P0001" / "R1_source" / "request.md").is_file()
    a = json.loads((tmp_path / "ds" / "P0001" / "run.json").read_text())
    b = json.loads((tmp_path / "one" / "P0001" / "run.json").read_text())
    assert a == b


def test_score_cli_writes_report(tmp_path):
    _oracle(tmp_path / "r1")
    _oracle(tmp_path / "r2")
    cli(["score", "--dataset", str(DATA), str(tmp_path / "r1"), str(tmp_path / "r2"),
         "--report", str(tmp_path / "report.md")])
    md = (tmp_path / "report.md").read_text()
    assert "## 2. 요약" in md and "| 1 | 100% |" in md and "## 5. 반복 일치도" in md
    assert json.loads((tmp_path / "score.json").read_text())["consistency"]["identical_status_rate"] == 1.0
