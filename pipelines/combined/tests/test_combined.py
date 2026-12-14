"""pipelines.combined: one run writes every metric's folder and report plus combined.html."""
from __future__ import annotations

import json
import re

import pytest
from PIL import Image

from pipelines.combined import __main__ as cmd, build
from pipelines.combined.metrics import METRICS, Metric, parse
from pipelines.common.htmlkit import pair_ids

PARTS = {"m1": ["A", "B_schema", "B_instance"], "m2": ["A", "B"], "m3": ["A", "B"]}


def _fake(key: str, calls: list) -> Metric:
    """A metric that needs no model: one defect in the first part, one page item."""
    parts = PARTS[key]

    def measure(run_dir, cfg):
        calls.append((key, run_dir.name))
        p = {k: {"defects": int(i == 0), "score": 0.7 if i == 0 else 1.0} for i, k in enumerate(parts)}
        res = {"status": "fail", "defects": 1, "overall": {"score": 0.7, "defects": 1, "parts": p}}
        if key == "m2":
            res["document"] = {k: {"defects": p[k]["defects"]} for k in parts}
        if key == "m3":
            res.update({k: {"defects": p[k]["defects"]} for k in parts})
        (run_dir / f"{key}.json").write_text(json.dumps(res), encoding="utf-8")
        return res

    def collect(out):
        rows = []
        for pid in pair_ids(out):
            f = out / pid / f"{key}.json"
            rows.append({"pair_id": pid, "dir": out / pid, key: json.loads(f.read_text()) if f.exists() else None})
        return rows

    def render(out):
        (out / "report.html").write_text("ok", encoding="utf-8")
        return out / "report.html"

    return Metric(key, key.upper(), measure, f"{key}.json", render, collect, lambda m: m.get("overall"),
                  lambda r: [{"num": 1, "kind": "defect", "sub": "A", "text": "x", "src": [(1, [10, 20, 30, 40])],
                              "gen": [(1, None)]}] if r.get(key) else [],
                  {k: k for k in parts})


@pytest.fixture
def fakes(monkeypatch):
    calls = []
    for k in list(METRICS):
        monkeypatch.setitem(METRICS, k, _fake(k, calls))
    return calls


@pytest.fixture
def docs(tmp_path):
    for side in ("src", "gen"):
        for pid in ("P0001", "P0002"):
            (tmp_path / side / pid).mkdir(parents=True)
            Image.new("RGB", (20, 28), "white").save(tmp_path / side / pid / "p01.png")
    return tmp_path


def _data(out):
    text = (out / "combined.html").read_text(encoding="utf-8")
    return json.loads(re.search(r'id="data">(.*?)</script>', text, re.S).group(1))


def _run(docs, *extra):
    return cmd.main(["run", "--src-dir", str(docs / "src"), "--gen-dir", str(docs / "gen"),
                     "--backend", "subagent_relay", "--out", str(docs / "out"), *extra])


def test_run_writes_every_report(fakes, docs):
    assert _run(docs) == 0
    out = docs / "out"
    for k in ("m1", "m2", "m3"):
        assert (out / k / "report.html").is_file()
        assert (out / k / "P0001" / f"{k}.json").is_file()
    data = _data(out)
    assert [c["id"] for c in data["cases"]] == ["P0001", "P0002"]
    c = data["cases"][0]
    assert c["src"] == ["../src/P0001/p01.png"] and c["gen"] == ["../gen/P0001/p01.png"]   # relative to out
    m1 = c["m"]["m1"]
    assert m1["status"] == "fail" and m1["score"] == 0.7 and m1["link"] == "m1/report.html#P0001"
    assert m1["items"][0]["src"] == [[1, 10, 20, 30, 40]] and m1["items"][0]["gen"] == []   # boxless side dropped
    assert [p["key"] for p in m1["parts"]] == ["A", "B_schema", "B_instance"]


def test_subset_of_metrics_and_resume(fakes, docs):
    assert _run(docs, "--metrics", "m3,m1") == 0
    assert [k for k, _ in fakes[::2]] == ["m3", "m1"]                    # in the order given
    data = _data(docs / "out")
    assert data["cases"][0]["m"]["m2"]["status"] == "not_run"
    fakes.clear()
    assert _run(docs, "--metrics", "m3,m1") == 0
    assert fakes == []                                                    # every pair already measured


def test_metric_not_reached_yet_is_pending(fakes, docs):
    build.write_manifest(docs / "out", ["m1", "m2", "m3"], None)
    _run(docs, "--metrics", "m1")
    build.write_manifest(docs / "out", ["m1", "m2", "m3"], None)        # as if m2, m3 were still to come
    build.render(docs / "out")
    assert _data(docs / "out")["cases"][0]["m"]["m2"]["status"] == "pending"


def test_eval_error_shows_reason(fakes, docs, monkeypatch):
    def boom(run_dir, cfg):
        raise RuntimeError("server down")
    monkeypatch.setitem(METRICS, "m2", METRICS["m2"].__class__(**{**METRICS["m2"].__dict__, "measure": boom}))
    assert _run(docs) == 1
    cell = _data(docs / "out")["cases"][0]["m"]["m2"]
    assert cell["status"] == "eval_error" and "server down" in cell["error"]
    assert _data(docs / "out")["cases"][0]["m"]["m3"]["status"] == "fail"   # later metrics still ran


def test_truth_boxes_and_checks(fakes, docs):
    truth = {"labels": ["M1 필드", "M1 구조", "M1 기록", "M2 라벨", "M2 셀", "M3 위치", "M3 배치"],
             "cases": [{"id": "P0001", "form": "서식", "expected": ["down", "keep", "check", "keep", "keep", "down", "keep"],
                        "changes": [{"desc": "라벨 누락", "keys": ["0"], "src": [[1, 112, 158.4, 112, 158.4]], "gen": []}]}]}
    tf = docs / "comparison.html"
    tf.write_text('<script type="application/json" id="data">' + json.dumps(truth, ensure_ascii=False) + "</script>",
                  encoding="utf-8")
    assert _run(docs, "--truth", str(tf)) == 0
    case = _data(docs / "out")["cases"][0]
    ch = case["truth"]["changes"][0]
    assert ch["src"] == [[1, 100.0, 100.0, 200.0, 200.0]] and ch["subs"] == ["M1 필드"]
    v = {x["sub"]: x["verdict"] for x in case["truth"]["checks"]}
    # fakes put one defect in each metric's first part
    assert v["M1_A"] == "hit" and v["M1_B_schema"] == "hit" and v["M1_B_instance"] == "info"
    assert v["M2_A"] == "excess" and v["M3_A"] == "hit" and v["M3_B"] == "hit"
    assert _data(docs / "out")["cases"][1]["truth"] is None
    # report reuses the truth recorded by run
    cmd.main(["report", "--out", str(docs / "out")])
    assert _data(docs / "out")["has_truth"] is True


def test_parse_metrics():
    assert parse(None) == ["m1", "m2", "m3"]
    assert parse("M3, m1,m3") == ["m3", "m1"]
    with pytest.raises(ValueError):
        parse("m4")
