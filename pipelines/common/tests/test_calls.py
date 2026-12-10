"""Truncated answers, usage records, parallel stage calls and parallel pairs (no real model)."""
import json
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
    rec = json.loads((tmp_path / "calls.jsonl").read_text(encoding="utf-8"))
    assert rec["pair"] == "P0001" and rec["stage"] == "S_src" and rec["usage"]["completion_tokens"] == 900
