"""pipelines.combined: one run writes every metric's folder and report plus combined.html."""
from __future__ import annotations

import json
import re

import pytest
from PIL import Image

from pipelines.combined import __main__ as cmd, build
from pipelines.combined.metrics import METRICS, Metric, parse
from pipelines.common import progress
from pipelines.common.htmlkit import load_json, pair_ids

PARTS = {"m1": ["A", "B_schema"], "m2": ["A", "B"], "m3": ["A", "B"]}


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
            rows.append({"pair_id": pid, "dir": out / pid, key: load_json(f)})   # None while being written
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
    assert [p["key"] for p in m1["parts"]] == ["A", "B_schema"]


def test_subset_of_metrics_and_resume(fakes, docs):
    assert _run(docs, "--metrics", "m3,m1") == 0
    assert sorted(fakes) == [(k, p) for k in ("m1", "m3") for p in ("P0001", "P0002")]
    data = _data(docs / "out")
    assert data["cases"][0]["m"]["m2"]["status"] == "not_run"
    fakes.clear()
    assert _run(docs, "--metrics", "m3,m1") == 0
    assert fakes == []                                                    # every pair already measured


def test_metrics_run_side_by_side_and_log_their_name(fakes, docs, monkeypatch, capsys):
    import threading
    together = threading.Barrier(3, timeout=10)             # passes only if all three metrics are measuring at once
    for k in ("m1", "m2", "m3"):
        inner = METRICS[k].measure

        def measure(run_dir, cfg, inner=inner):
            if run_dir.name == "P0001":
                together.wait()
            return inner(run_dir, cfg)
        monkeypatch.setitem(METRICS, k, METRICS[k].__class__(**{**METRICS[k].__dict__, "measure": measure}))
    assert _run(docs) == 0
    log = capsys.readouterr().out
    for k in ("m1", "m2", "m3"):
        assert f" {k} P0001: measuring" in log and f" {k} combined report: " in log
    assert progress.call_name(docs / "out" / "m2" / "P0001" / "R_src_p1") == "m2 P0001 R_src_p1"
    assert progress.call_name(docs / "elsewhere" / "P0001" / "R_src_p1") == "P0001 R_src_p1"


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
    assert v["M1_A"] == "hit" and v["M1_B_schema"] == "hit" and "M1_B_instance" not in v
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


# ---------------------------------------------------------------- what each sub-score looked at (units.py)
from pipelines.combined import units as U


def _chunk(cid, src, gen, kept=True, state="found", role=None):
    return {"id": cid, "role": role or cid, "evidence": "", "src_page": 1, "src_bbox": src, "state": state,
            "gen_page": 1 if gen else None, "gen_bbox": gen, "position_kept": kept if gen else False}


def test_m3_units_states_sizes_and_relations():
    m3 = {"status": "fail", "B": {"out_of_order": ["c"]},
          "chunks": [_chunk("a", [100, 100, 900, 150], [100, 100, 900, 150]),
                     _chunk("b", [100, 200, 900, 208], [100, 212, 900, 220], kept=False, role="머리줄"),
                     _chunk("c", [100, 300, 900, 400], [100, 50, 900, 95], kept=False),
                     _chunk("d", [100, 500, 900, 600], None, state="missing")],
          "extra": [{"id": "x", "kind": "extra", "role": "추가 블록", "page": 1, "bbox": [100, 700, 900, 750]}],
          "disagreeing_pairs": [{"pair": ["a", "c"], "source": {"y": "before", "x": "overlap"},
                                 "generated": {"y": "after", "x": "overlap"}}]}
    us = {u["id"]: u for u in U.m3_units({"m3": m3})}
    assert us["a"]["parts"]["A"]["state"] == "ok" and us["a"]["parts"]["B"]["state"] == "ok"
    thin = us["b"]["parts"]["A"]
    assert thin["state"] == "defect" and any("얇은 박스" in l for l in thin["lines"])
    assert any("↓1.2%" in l and "안 겹침" in l for l in thin["lines"])
    assert us["c"]["parts"]["B"]["state"] == "defect"
    # c is below a in the source, above it in the generated page
    assert any("1번 ‘a’ 기준 위치: 원본 아래·가로 겹침 → 생성 위·가로 겹침" in l for l in us["c"]["parts"]["B"]["lines"])
    assert us["d"]["parts"]["A"]["state"] == "src_only" and "B" not in us["d"]["parts"]
    assert us["x"]["parts"]["A"]["state"] == "gen_only" and us["x"]["src"] == []


def test_m2_units_labels_cells_and_unpaired_regions():
    m2 = {"status": "fail",
          "regions": [{"src": "s1", "gen": "g1", "role": "인적사항",
                       "A": {"defects": 3, "coverage": {"matched": 5, "source_total": 6, "candidate_total": 6},
                             "unpaired_src": ["사업연도"], "unpaired_gen": ["업 종"], "shift_threshold": 0.15,
                             "shifted": [{"labels": ["업태"], "displacement": 0.31}],
                             "label_checks": [{"side": "gen", "text": "업 종", "defect": False, "answer": "false"}]},
                       "B": {"defects": 1, "reference_cells": 12, "candidate_cells": 13, "matched_cells": 11,
                             "events": [{"kind": "split", "reference": ["c1_2"], "candidate": ["c1_2", "c1_3"]}]}}],
          "unmatched_src": [], "unmatched_gen": [{"gen": "g2", "role": "접수 정보", "weight_A": 4, "weight_B": 8}],
          "ambiguous": []}
    trace = {"layouts": {"src": {"regions": [{"id": "s1", "page": 1, "bbox": [0, 0, 500, 500]}]},
                         "gen": {"regions": [{"id": "g1", "page": 1, "bbox": [0, 0, 500, 520]},
                                             {"id": "g2", "page": 1, "bbox": [0, 600, 500, 700]}]}}}
    us = U.m2_units({"m2": m2, "trace": trace})
    a, b = us[0]["parts"]["A"], us[0]["parts"]["B"]
    assert a["state"] == "defect" and us[0]["src"] == [[1, 0, 0, 500, 500]]
    assert "원본 라벨 ‘사업연도’ — 생성에 짝 없음 · 결함 (재확인 안 함)" in a["lines"]
    assert "생성 라벨 ‘업 종’ — 원본에 짝 없음 · 결함 아님 (재확인: 원본에도 있음)" in a["lines"]
    assert any("‘업태’ 자리 이동 0.31 (기준 0.15 넘음)" in l for l in a["lines"])
    assert any(l.startswith("칸 나뉨(분할): 원본 칸 c1_2 → 생성 칸 c1_2, c1_3") for l in b["lines"])
    assert us[1]["parts"]["A"]["state"] == "gen_only" and us[1]["src"] == [] and "원본에서 짝 영역을 못 찾음" in us[1]["parts"]["A"]["lines"][0]


def test_m1_units_sections_and_plain_sentences():
    row = {"m1": {"M1_A": {"extensions": []}},
           "trace": {"sections": [{"id": "p1-S1", "page": 1, "bbox": [0, 0, 1000, 300], "role": "발급 정보"},
                                  {"id": "p1-S2", "page": 1, "bbox": [0, 300, 1000, 600], "role": "재무 정보"}],
                     "section_states": {"p1-S1": {"state": "found", "occurrences": [{"page": 1, "bbox": [0, 0, 1000, 310]}]},
                                        "p1-S2": {"state": "found", "occurrences": [{"page": 1, "bbox": [0, 310, 1000, 600]}]}},
                     "A_detail": {"missing": ["f2"], "matched": [["f1", "g1"]]},
                     "B_schema_detail": {"missing": ["e1"]}},
           "obs_src": {"fields": [{"id": "f1", "label": "발급번호", "section": "p1-S1"},
                                  {"id": "f2", "label": "사업연도", "section": "p1-S2"}],
                       "groups": [{"id": "g", "label": "발급 정보", "section": "p1-S1"}],
                       "schema_edges": [{"id": "e1", "source": "f2", "target": "g", "predicate": "belongs_to"}]},
           "obs_cand": {}, "align": {}}
    us = {u["id"]: u for u in U.m1_units(row, {"A": "A 필드", "B_schema": "B 스키마"})}
    assert us["p1-S1"]["parts"]["A"]["state"] == "ok"
    a = us["p1-S2"]["parts"]["A"]
    assert a["state"] == "defect" and any("‘사업연도’ 항목이 생성본에 없음" in l for l in a["lines"])
    b = us["p1-S2"]["parts"]["B_schema"]
    assert b["state"] == "defect" and any("생성본에서 끊긴 관계: ‘사업연도’가 ‘발급 정보’에 속함" in l for l in b["lines"])


def test_plain_sentences_and_error_summary():
    assert U.plain_m1("관계 누락: 사업연도 (표준재무제표증명/사업연도) —belongs_to→ 발급 정보") \
        == "생성본에서 끊긴 관계: ‘사업연도’가 ‘발급 정보’에 속함"
    assert U.plain_m1("총결정세액: 누락") == "‘총결정세액’ 항목이 생성본에 없음"
    assert U.plain_m1("무엇이든 모르는 모양") == "무엇이든 모르는 모양"
    err = ("CheckError: verification not usable: V_p1-R2_1: answer cut at max_tokens (usage {'prompt_tokens': 1879, "
           "'completion_tokens': 96000, 'completion_tokens_details': {'reasoning_tokens': 96000}}); see /x/response.truncated.txt")
    s = U.summarize_error(err)
    assert s.startswith("평가 실패: 모델 응답이 최대 토큰에서 잘림") and "V_p1-R2_1" in s and "96,000" in s


def test_old_m1_results_with_record_part_render(fakes, docs, monkeypatch):
    """Results of the older M1 (parts A, B_schema, B_instance) and a 7-column truth still render and judge."""
    m1 = METRICS["m1"]
    monkeypatch.setitem(METRICS, "m1", Metric(**{**m1.__dict__, "names": {"A": "A 필드", "B_schema": "B 구조", "B_instance": "B 기록"}}))
    truth = {"labels": ["M1 필드", "M1 구조", "M1 기록", "M2 라벨", "M2 셀", "M3 위치", "M3 배치"],
             "cases": [{"id": "P0001", "expected": ["down", "keep", "keep", "keep", "keep", "keep", "keep"], "changes": []}]}
    tf = docs / "t.json"
    tf.write_text(json.dumps(truth, ensure_ascii=False), encoding="utf-8")
    assert _run(docs, "--truth", str(tf)) == 0
    case = _data(docs / "out")["cases"][0]
    assert [p["key"] for p in case["m"]["m1"]["parts"]] == ["A", "B_schema", "B_instance"]
    v = {x["sub"]: x["verdict"] for x in case["truth"]["checks"]}
    assert v["M1_A"] == "hit" and v["M1_B_instance"] == "no_result"   # the fake writes no B_instance part
