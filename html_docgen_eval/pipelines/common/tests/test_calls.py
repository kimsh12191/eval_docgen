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


def _cfg(max_requests=1):
    cfg = C.load(backend="openai_compatible")
    cfg["run"]["max_concurrent_requests"] = max_requests
    return cfg


def test_truncated_answer_is_kept_aside_and_not_asked_again(tmp_path, monkeypatch):
    calls = []

    def fake(prompt, images, cfg, partial=None):
        calls.append(cfg["generation"]["max_tokens"])
        return '{"partial": ', "length", {"completion_tokens": 64000}, {"model": "m"}

    monkeypatch.setattr(adapter, "_openai_compatible", fake)
    d = tmp_path / "R1"
    for _ in range(2):                                   # second time: resumed, no new request
        with pytest.raises(adapter.ResponseTruncated, match="max_tokens"):
            adapter.call("p", [], d, _cfg())
    assert calls == [16000, 32000]                       # the answer was cut: asked once more with x2
    assert not (d / "response.txt").exists() and (d / "response.truncated.txt").is_file()
    meta = json.loads((d / "call_meta.json").read_text(encoding="utf-8"))
    assert meta["finish_reason"] == "length" and meta["usage"]["completion_tokens"] == 64000
    assert "elapsed_s" in meta


def test_stage_calls_run_in_parallel_and_errors_are_per_call(tmp_path, monkeypatch):
    live, peak, lock = [0], [0], threading.Lock()

    def fake(prompt, images, cfg, partial=None):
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
    got, errors = stages.answer_many(jobs, _cfg(max_requests=2), retries=1)
    assert set(got) == {"j1", "j2", "j4"} and list(errors) == ["j3"]
    assert peak[0] == 2                                  # never more than run.max_concurrent_requests in flight


def test_max_concurrent_requests_does_not_block_resuming():
    a, b = _cfg(1), _cfg(8)
    assert C.result_affecting(a) == C.result_affecting(b)


def test_each_call_is_logged_and_recorded(tmp_path, monkeypatch, capsys):
    def fake(prompt, images, cfg, partial=None):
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
          ("2026-12-10T10:02:10", "P2", "R_src_S4", {"event": "start"}),
          ("2026-12-10T10:00:00", "P1", "C_S1", {"event": "start"}),
          ("2026-12-10T10:00:30", "P1", "C_S1", {"event": "end", "elapsed_s": 30, "finish_reason": "repeating",
                                                 "usage": {"completion_tokens": 9000}}),
          ("2026-12-10T10:00:30", "P1", "C_S1", {"event": "retry", "cause": "repeating", "attempt": 2}),
          ("2026-12-10T10:00:31", "P1", "C_S1", {"event": "start"}),
          ("2026-12-10T10:00:41", "P1", "C_S1", {"event": "end", "elapsed_s": 10, "finish_reason": "stop",
                                                 "usage": {"completion_tokens": 1000}})]
    (out / "calls.jsonl").write_text("".join(json.dumps({"time": t, "pair": p, "stage": s, **e}) + "\n"
                                             for t, p, s, e in ev), encoding="utf-8")
    text = status.summarize(out, "m1.json", server=False)
    assert "pairs 3: done 1 (0 first time, 1 after asking a call again), failed 1, in progress 1" in text
    assert "calls asked again, by cause: repeating 1" in text
    assert "P2 R_src_S4" in text
    assert re.search(r"S_src\s+2\s+110\s+33500\s+1\s+0\s+0", text)
    assert re.search(r"C\s+2\s+20\s+5000\s+1\s+0\s+1", text)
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


class _Stream:
    """A streamed (server-sent events) chat completion, read line by line like urlopen's response."""

    def __init__(self, events, then=None):
        self.lines = [b"data: " + json.dumps(e).encode() + b"\n" for e in events] + [b"data: [DONE]\n"]
        self.then = then                                 # raised instead of [DONE] (e.g. a timeout)
        if then:
            self.lines.pop()

    def readline(self):
        if self.lines:
            return self.lines.pop(0)
        if self.then:
            raise self.then
        return b""

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def _delta(**d):
    return {"choices": [{"delta": d, "finish_reason": None}]}


def _stream_cfg(**oc):
    cfg = _cfg()
    cfg["openai_compatible"].update(base_url="http://x/v1", model="m", **oc)
    return cfg


def test_streamed_answer_keeps_thinking_usage_and_drops_partial(tmp_path, monkeypatch):
    sent = []
    events = [_delta(reasoning_content="think "), _delta(reasoning_content="more"), _delta(content='{"ok"'),
              _delta(content=": 1}"), {"choices": [{"delta": {}, "finish_reason": "stop"}]},
              {"choices": [], "usage": {"prompt_tokens": 10, "completion_tokens": 5,
                                        "completion_tokens_details": {"reasoning_tokens": 3}}}]

    def urlopen(rq, timeout):
        sent.append(json.loads(rq.data))
        return _Stream(events)

    monkeypatch.setattr("urllib.request.urlopen", urlopen)
    d = tmp_path / "P1" / "S_src"
    assert adapter.call("p", [], d, _stream_cfg()) == '{"ok": 1}'
    assert sent[0]["stream"] is True and sent[0]["stream_options"] == {"include_usage": True}
    assert (d / "reasoning.txt").read_text(encoding="utf-8") == "think more"
    assert not (d / "response.partial.txt").exists()
    meta = json.loads((d / "call_meta.json").read_text(encoding="utf-8"))
    assert meta["finish_reason"] == "stop" and meta["usage"]["completion_tokens"] == 5 and meta["streamed"]


def test_looping_answer_is_stopped_early_and_not_asked_again(tmp_path, monkeypatch, capsys):
    loop = "Wait, let me re-check the second row of the table once more. " * 4
    events = [_delta(reasoning_content="I read the form. ")] + [_delta(reasoning_content=loop)] * 2000
    stream, calls = _Stream(events), []

    def urlopen(rq, timeout):
        calls.append(1)
        return stream

    monkeypatch.setattr("urllib.request.urlopen", urlopen)
    d = tmp_path / "P1" / "S_src"
    for _ in range(2):                                   # second time: resumed, no new request
        with pytest.raises(adapter.ResponseTruncated, match="repeating"):
            adapter.call("p", [], d, _stream_cfg())
    assert len(calls) == 2 and len(stream.lines) > 1500  # one retry; stopped long before the stream ended
    assert "STOPPED: REPEATING" in capsys.readouterr().out
    assert (d / "response.truncated.txt").is_file() and "re-check" in (d / "reasoning.txt").read_text(encoding="utf-8")
    assert json.loads((d / "call_meta.json").read_text(encoding="utf-8"))["finish_reason"] == "repeating"


def test_repeat_check_can_be_turned_off_and_ignores_varied_text(tmp_path, monkeypatch):
    loop = "Wait, let me re-check the second row of the table once more. " * 4
    events = [_delta(reasoning_content=loop)] * 300 + [_delta(content="{}"),
                                                      {"choices": [{"delta": {}, "finish_reason": "stop"}]}]
    monkeypatch.setattr("urllib.request.urlopen", lambda rq, timeout: _Stream(events))
    assert adapter.call("p", [], tmp_path / "a", _stream_cfg(stop_on_repeat=False)) == "{}"
    rows = "".join(f'{{"id": "S{i}", "label": "field {i * 7 % 13}", "value": "{i * i}"}},\n' for i in range(3000))
    assert not adapter.repeating(rows)


def test_thinking_past_its_cap_is_stopped_and_asked_again_as_thinking_too_long(tmp_path, monkeypatch, capsys):
    varied = [_delta(reasoning_content=f"Row {i}: let me check the label again. ") for i in range(5000)]
    stream, sent = _Stream(varied), []

    def urlopen(rq, timeout):
        sent.append(json.loads(rq.data))
        return stream

    monkeypatch.setattr("urllib.request.urlopen", urlopen)
    d = tmp_path / "P1" / "C_S1"
    with pytest.raises(adapter.ResponseTruncated, match="max_thinking_tokens"):
        adapter.call("p", [], d, _stream_cfg(max_thinking_tokens=100))
    assert [s["temperature"] for s in sent] == [0, 0.6]          # asked again with the thinking_too_long fix
    assert len(stream.lines) > 4700                              # both tries stopped near 100 pieces
    assert json.loads((d / "attempt1" / "retry.json").read_text(encoding="utf-8"))["cause"] == "thinking_too_long"
    assert json.loads((d / "call_meta.json").read_text(encoding="utf-8"))["finish_reason"] == "thinking_cap"
    assert "STOPPED: THINKING CAP" in capsys.readouterr().out
    assert not adapter.repeating("".join(e["choices"][0]["delta"]["reasoning_content"] for e in varied))


def test_thinking_cap_counts_inline_think_but_not_the_answer(tmp_path, monkeypatch):
    done = {"choices": [{"delta": {}, "finish_reason": "stop"}]}
    short = ([_delta(content="<think>first")] + [_delta(content=" step")] * 50 + [_delta(content="</thi"),
             _delta(content="nk>{")] + [_delta(content=" ")] * 500 + [_delta(content="}"), done])
    monkeypatch.setattr("urllib.request.urlopen", lambda rq, timeout: _Stream(short))
    assert adapter.call("p", [], tmp_path / "a", _stream_cfg(max_thinking_tokens=100)).endswith("}")
    long = [_delta(content="<think>first")] + [_delta(content=" step")] * 500 + [done]
    monkeypatch.setattr("urllib.request.urlopen", lambda rq, timeout: _Stream(long))
    with pytest.raises(adapter.ResponseTruncated, match="max_thinking_tokens"):
        adapter.call("p", [], tmp_path / "b", _stream_cfg(max_thinking_tokens=100))
    monkeypatch.setattr("urllib.request.urlopen", lambda rq, timeout: _Stream(long))
    assert adapter.call("p", [], tmp_path / "c", _stream_cfg()).startswith("<think>")   # 0: no cap


def test_timeout_mid_stream_keeps_what_arrived(tmp_path, monkeypatch, capsys):
    events = [_delta(reasoning_content="looking at the header row")]
    monkeypatch.setattr("urllib.request.urlopen", lambda rq, timeout: _Stream(events, then=TimeoutError("timed out")))
    d = tmp_path / "P1" / "S_src"
    with pytest.raises(adapter.ApiError, match="nothing received for timeout_s 600s"):
        adapter.call("p", [], d, _stream_cfg())
    assert "looking at the header row" in (d / "response.partial.txt").read_text(encoding="utf-8")
    assert "streamed before the error" in capsys.readouterr().out
