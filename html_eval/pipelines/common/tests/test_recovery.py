"""A failed call is asked again with settings chosen by why it failed (generation.recovery)."""
import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))
from pipelines.common import adapter, stages  # noqa: E402
from pipelines.common import config as C  # noqa: E402

LOOP = ("repeating", "", "loop loop", "repeating")          # (cause tag, answer, thinking, finish)
THINK = ("think", "", "still thinking", "length")
LONG = ("long", '{"rows": [1, 2', "done thinking", "length")
OK = ("ok", '{"ok": true}', "fine", "stop")


def _cfg(tries=1, **oc):
    cfg = C.load(backend="openai_compatible")
    cfg["openai_compatible"].update(base_url="http://x/v1", model="m", **oc)
    cfg["generation"]["recovery"]["tries"] = tries
    return cfg


def _script(monkeypatch, *steps):
    """Each request takes the next step: an answer tuple above, or an exception to raise."""
    sent, steps = [], list(steps)

    def fake(prompt, images, cfg, partial=None):
        sent.append({"temperature": cfg["generation"]["temperature"], "max_tokens": cfg["generation"]["max_tokens"],
                     "extra_body": cfg["openai_compatible"]["extra_body"]})
        step = steps.pop(0)
        if isinstance(step, BaseException):
            raise step
        _, answer, thinking, finish = step
        return answer, finish, {"completion_tokens": 10}, {"model": "m", "_reasoning": thinking}

    monkeypatch.setattr(adapter, "_openai_compatible", fake)
    return sent


def test_loop_is_asked_again_at_temperature_06_and_both_tries_are_kept(tmp_path, monkeypatch):
    sent = _script(monkeypatch, LOOP, OK)
    d = tmp_path / "P1" / "S_src"
    assert adapter.call("p", [], d, _cfg()) == '{"ok": true}'
    assert [s["temperature"] for s in sent] == [0, 0.6]
    assert (d / "attempt1" / "reasoning.txt").read_text(encoding="utf-8") == "loop loop"
    assert json.loads((d / "attempt1" / "retry.json").read_text(encoding="utf-8"))["cause"] == "repeating"
    meta = json.loads((d / "call_meta.json").read_text(encoding="utf-8"))
    assert meta["temperature"] == 0.6 and meta["recovery"]["after"] == ["repeating"]
    events = [json.loads(l) for l in (tmp_path / "calls.jsonl").read_text(encoding="utf-8").splitlines()]
    assert [e["event"] for e in events] == ["start", "end", "retry", "start", "end"]
    assert events[2]["cause"] == "repeating" and events[-1]["recovery"] == ["repeating"]


def test_cut_while_thinking_and_cut_answer_get_different_fixes(tmp_path, monkeypatch):
    effort = {"chat_template_kwargs": {"enable_thinking": True, "reasoning_effort": "high"}}
    cfg = _cfg(extra_body=effort)
    cfg["generation"]["recovery"]["thinking_too_long"] = {
        "temperature": 0.6, "extra_body": {"chat_template_kwargs": {"reasoning_effort": "medium"}}}
    sent = _script(monkeypatch, THINK, OK, LONG, OK)
    adapter.call("p", [], tmp_path / "P1" / "A", cfg)
    adapter.call("p", [], tmp_path / "P1" / "B", cfg)
    think_retry, long_retry = sent[1], sent[3]
    assert think_retry["temperature"] == 0.6 and think_retry["max_tokens"] == 16000
    assert think_retry["extra_body"] == {"chat_template_kwargs": {"enable_thinking": True, "reasoning_effort": "medium"}}
    assert long_retry == {"temperature": 0, "max_tokens": 32000, "extra_body": effort}
    assert cfg["openai_compatible"]["extra_body"] == effort           # the run's own config is untouched


def test_inline_thinking_counts_as_thinking():
    assert not adapter._answer_started("<think>still going")
    assert adapter._answer_started("<think>done</think>{\"a\": ")
    assert not adapter._answer_started("")


def test_fixes_add_up_and_tries_are_capped(tmp_path, monkeypatch, capsys):
    sent = _script(monkeypatch, LOOP, LONG, LONG)
    d = tmp_path / "P1" / "S_src"
    for _ in range(2):                                   # second time: resumed, nothing asked again
        with pytest.raises(adapter.ResponseTruncated, match="max_tokens"):
            adapter.call("p", [], d, _cfg(tries=2))
    assert [(s["temperature"], s["max_tokens"]) for s in sent] == [(0, 16000), (0.6, 16000), (0.6, 32000)]
    assert (d / "attempt1").is_dir() and (d / "attempt2").is_dir() and (d / "response.truncated.txt").is_file()
    out = capsys.readouterr().out
    assert "RETRY 1/2 after repeating: temperature 0.6" in out and "RETRY 2/2 after answer_too_long: max_tokens x2" in out


def test_no_retry_when_turned_off(tmp_path, monkeypatch):
    sent = _script(monkeypatch, LOOP)
    with pytest.raises(adapter.ResponseTruncated, match="repeating"):
        adapter.call("p", [], tmp_path / "P1" / "S", _cfg(tries=0))
    cfg = _cfg()
    cfg["generation"]["recovery"]["repeating"] = None
    sent = _script(monkeypatch, LOOP)
    with pytest.raises(adapter.ResponseTruncated):
        adapter.call("p", [], tmp_path / "P1" / "T", cfg)
    assert len(sent) == 1


def test_timeout_waits_and_asks_again_with_the_same_settings(tmp_path, monkeypatch, no_retry_wait):
    sent = _script(monkeypatch, adapter.ApiError("http://x/v1/chat/completions unreachable: TimeoutError"), OK)
    d = tmp_path / "P1" / "S_src"
    assert adapter.call("p", [], d, _cfg()) == '{"ok": true}'
    assert sent[0] == sent[1] and no_retry_wait == [60]
    assert (d / "attempt1" / "error.txt").is_file() and not (d / "error.txt").exists()


def test_server_errors_are_retried_but_refused_requests_are_not(tmp_path, monkeypatch):
    sent = _script(monkeypatch, adapter.ApiError("overloaded", 503), OK)
    adapter.call("p", [], tmp_path / "P1" / "A", _cfg())
    assert len(sent) == 2
    sent = _script(monkeypatch, adapter.ApiError("maximum context length is 65536 tokens", 400))
    with pytest.raises(adapter.ApiError, match="maximum context length"):
        adapter.call("p", [], tmp_path / "P1" / "B", _cfg())
    assert len(sent) == 1


def test_resumed_run_continues_with_the_retry_settings(tmp_path, monkeypatch):
    d = tmp_path / "P1" / "S_src"
    _script(monkeypatch, LOOP, KeyboardInterrupt())      # the run is stopped during the retry
    with pytest.raises(KeyboardInterrupt):
        adapter.call("p", [], d, _cfg())
    sent = _script(monkeypatch, OK)
    assert adapter.call("p", [], d, _cfg()) == '{"ok": true}'
    assert sent[0]["temperature"] == 0.6
    assert json.loads((d / "call_meta.json").read_text(encoding="utf-8"))["recovery"]["after"] == ["repeating"]


def test_bad_format_is_asked_again_at_another_temperature(tmp_path, monkeypatch):
    sent = _script(monkeypatch, ("bad", "not json", "", "stop"), OK)
    d = tmp_path / "P1" / "S_src"
    got = stages.answer(d, "p", [], _cfg(), lambda a: a, retries=1)
    assert got == {"ok": True} and [s["temperature"] for s in sent] == [0, 0.6]
    assert (d / "response.rejected1.txt").read_text(encoding="utf-8") == "not json"
    meta = json.loads((d / "call_meta.json").read_text(encoding="utf-8"))
    assert meta["recovery"]["after"] == ["bad_format"]


def test_bad_format_after_a_recovered_try_starts_afresh(tmp_path, monkeypatch):
    sent = _script(monkeypatch, LOOP, ("bad", "not json", "", "stop"), OK)
    d = tmp_path / "P1" / "S_src"
    assert stages.answer(d, "p", [], _cfg(), lambda a: a, retries=1) == {"ok": True}
    assert [s["temperature"] for s in sent] == [0, 0.6, 0.6]
    assert (d / "rejected1_attempt1" / "retry.json").is_file() and not (d / "attempt1").exists()


def test_recovery_settings_are_checked(tmp_path):
    for bad in ('{"generation": {"recovery": {"loops": {"temperature": 0.6}}}}',
                '{"generation": {"recovery": {"repeating": {"temp": 0.6}}}}',
                '{"generation": {"recovery": {"tries": -1}}}'):
        f = tmp_path / "c.json"
        f.write_text(bad, encoding="utf-8")
        with pytest.raises(ValueError, match="recovery"):
            C.load(f)
    f.write_text('{"generation": {"recovery": {"tries": 1, "repeating": null}}}', encoding="utf-8")
    assert C.load(f)["generation"]["recovery"] == {"tries": 1, "repeating": None}
