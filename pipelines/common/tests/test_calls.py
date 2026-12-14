"""Truncated answers, usage records, parallel stage calls and parallel pairs (no real model)."""
import json
import re
import sys
import threading
import time
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))
from pipelines.common import adapter, stages  # noqa: E402
from pipelines.common import config as C  # noqa: E402


def _cfg(concurrency=1):
    cfg = C.load(backend="openai_compatible")
    cfg["run"]["concurrency"] = concurrency
    return cfg


def test_truncated_answer_is_kept_aside_and_not_asked_again(tmp_path, monkeypatch):
    calls = []

    def fake(prompt, images, cfg):
        calls.append(prompt)
        return '{"partial": ', "length", {"completion_tokens": 64000}, {"model": "m"}

    monkeypatch.setattr(adapter, "_openai_compatible", fake)
    d = tmp_path / "R1"
    for _ in range(2):                                   # second time: resumed, no new request
        with pytest.raises(adapter.ResponseTruncated, match="max_tokens"):
            adapter.call("p", [], d, _cfg())
    assert len(calls) == 1
    assert not (d / "response.txt").exists() and (d / "response.truncated.txt").is_file()
    meta = json.loads((d / "call_meta.json").read_text(encoding="utf-8"))
    assert meta["finish_reason"] == "length" and meta["usage"]["completion_tokens"] == 64000
    assert "elapsed_s" in meta


def test_stage_calls_run_in_parallel_and_errors_are_per_call(tmp_path, monkeypatch):
    live, peak, lock = [0], [0], threading.Lock()

    def fake(prompt, images, cfg):
        with lock:
            live[0] += 1
            peak[0] = max(peak[0], live[0])
        time.sleep(0.05)
        with lock:
            live[0] -= 1
        if prompt == "cut":
            return "", "length", {}, {"model": "m"}
        return '{"ok": true}', "stop", {}, {"model": "m"}

    monkeypatch.setattr(adapter, "_openai_compatible", fake)
    jobs = {k: (tmp_path / k, "cut" if k == "j3" else "ask", [], lambda a: a) for k in ("j1", "j2", "j3", "j4")}
    got, errors = stages.answer_many(jobs, _cfg(concurrency=2), retries=1)
    assert set(got) == {"j1", "j2", "j4"} and list(errors) == ["j3"]
    assert peak[0] == 2                                  # never more than run.concurrency in flight


def test_concurrency_does_not_block_resuming():
    a, b = _cfg(1), _cfg(8)
    assert C.result_affecting(a) == C.result_affecting(b)


def test_each_call_is_logged_and_recorded(tmp_path, monkeypatch, capsys):
    def fake(prompt, images, cfg):
        return '{"ok": true}', "stop", {"prompt_tokens": 1500, "completion_tokens": 900,
                                         "completion_tokens_details": {"reasoning_tokens": 700}}, {"model": "m"}

    monkeypatch.setattr(adapter, "_openai_compatible", fake)
    adapter.call("p", ["a.png"], tmp_path / "P0001" / "S_src", _cfg())
    out = capsys.readouterr().out
    assert "P0001 S_src: start (1 image)" in out
    assert "P0001 S_src: done" in out and "in 1500 out 900 (reasoning 700)" in out and "finish stop" in out
    start, end = (json.loads(l) for l in (tmp_path / "calls.jsonl").read_text(encoding="utf-8").splitlines())
    assert start["event"] == "start" and start["pair"] == "P0001" and start["stage"] == "S_src"
    assert end["event"] == "end" and end["usage"]["completion_tokens"] == 900
    assert adapter.progress.in_flight() == []


def test_status_summarizes_a_run_folder(tmp_path):
    from pipelines.common import status
    out = tmp_path / "run"
    for p in ("P1", "P2", "P3"):
        (out / p).mkdir(parents=True)
    (out / "inputs.jsonl").write_text("".join(json.dumps({"pair_id": p}) + "\n" for p in ("P1", "P2", "P3")),
                                      encoding="utf-8")
    (out / "P1" / "m1.json").write_text("{}", encoding="utf-8")
    (out / "P3" / "error.txt").write_text("x", encoding="utf-8")
    ev = [("2026-12-10T10:00:00", "P1", "S_src", {"event": "start"}),
          ("2026-12-10T10:01:40", "P1", "S_src", {"event": "end", "elapsed_s": 100, "finish_reason": "stop",
                                                  "usage": {"completion_tokens": 3000}}),
          ("2026-12-10T10:00:00", "P3", "S_src", {"event": "start"}),
          ("2026-12-10T10:02:00", "P3", "S_src", {"event": "end", "elapsed_s": 120, "finish_reason": "length",
                                                  "usage": {"completion_tokens": 64000}}),
          ("2026-12-10T10:02:10", "P2", "R_src_S4", {"event": "start"})]
    (out / "calls.jsonl").write_text("".join(json.dumps({"time": t, "pair": p, "stage": s, **e}) + "\n"
                                             for t, p, s, e in ev), encoding="utf-8")
    text = status.summarize(out, "m1.json", server=False)
    assert "pairs 3: done 1, failed 1, in progress 1" in text
    assert "P2 R_src_S4" in text
    assert re.search(r"S_src\s+2\s+110\s+33500\s+1\s+0", text)
    assert status.stage_group("V_verify_3") == "V_verify" and status.stage_group("L_S1__S2") == "L"


def test_heartbeat_lists_calls_in_flight(capsys):
    from pipelines.common import progress
    progress.started("P7 S_src")
    stop = progress.heartbeat(lambda: "[0/1 pairs]", every=0.05)
    time.sleep(0.2)
    stop.set()
    progress.finished("P7 S_src")
    out = capsys.readouterr().out
    assert "in flight 1: P7 S_src 0m00s [0/1 pairs]" in out


def test_separate_reasoning_is_kept(tmp_path, monkeypatch):
    import io

    class R(io.BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    body = {"choices": [{"message": {"content": None, "reasoning_content": "thinking... thinking..."},
                         "finish_reason": "length"}], "usage": {"completion_tokens": 64000}}
    monkeypatch.setattr("urllib.request.urlopen", lambda rq, timeout: R(json.dumps(body).encode()))
    cfg = _cfg()
    cfg["openai_compatible"].update(base_url="http://x/v1", model="m")
    d = tmp_path / "P1" / "S_src"
    with pytest.raises(adapter.ResponseTruncated):
        adapter.call("p", [], d, cfg)
    assert (d / "reasoning.txt").read_text(encoding="utf-8") == "thinking... thinking..."
    assert "_reasoning" not in json.loads((d / "call_meta.json").read_text(encoding="utf-8"))


def test_extra_body_goes_unchanged_to_every_stage(tmp_path, monkeypatch):
    import io
    sent = []

    class R(io.BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    def urlopen(rq, timeout):
        sent.append(json.loads(rq.data))
        return R(json.dumps({"choices": [{"message": {"content": "{}"}, "finish_reason": "stop"}]}).encode())

    monkeypatch.setattr("urllib.request.urlopen", urlopen)
    cfg = _cfg()
    extra = {"chat_template_kwargs": {"enable_thinking": True, "reasoning_effort": "xhigh"}}
    cfg["openai_compatible"].update(base_url="http://x/v1", model="m", extra_body=extra)
    adapter.call("p", [], tmp_path / "P1" / "S_src_p1", cfg)
    adapter.call("p", [], tmp_path / "P1" / "C_p1-S1", cfg)
    assert [b["chat_template_kwargs"] for b in sent] == [extra["chat_template_kwargs"]] * 2
    assert all("reasoning_effort" not in b for b in sent)
    meta = json.loads((tmp_path / "P1" / "S_src_p1" / "call_meta.json").read_text(encoding="utf-8"))
    assert meta["extra_body"] == extra and "reasoning_effort" not in meta


def test_per_stage_effort_table_is_no_longer_a_setting(tmp_path):
    f = tmp_path / "c.json"
    f.write_text('{"m1_semantic": {"effort": {"R_src": "high"}}}', encoding="utf-8")
    with pytest.raises(ValueError, match="unknown config key: m1_semantic.effort"):
        C.load(f)
