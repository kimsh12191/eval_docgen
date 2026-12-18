"""Progress while a run is going, and a per-call record for later analysis.

say()        one timestamped line on stdout, flushed (visible under nohup / tee); thread-safe.
started() / finished()
             mark a model call in flight; the heartbeat lists the calls in flight with their age.
record()     appends one JSON line per call event to <out>/calls.jsonl: "start" when a request is
             sent, "end" when it returns (seconds, tokens, finish reason) or fails ("error").
             `python -m pipelines.<metric> status --out <out>` reads it (status.py).
heartbeat()  a background thread printing what is in flight every `every` seconds.
"""
from __future__ import annotations

import json
import sys
import threading
import time
from pathlib import Path

_LOCK = threading.Lock()
_ACTIVE: dict[str, float] = {}
_TAGS: dict[str, str] = {}          # metric output folder -> tag shown before its calls (combined runs)
GROUP_WORDS = {"src", "gen", "cont", "pair", "verify"}


def stage_group(stage: str) -> str:
    """The stage a call folder belongs to: R_src_p1-S3 -> R_src, V_verify_2 -> V_verify,
    C_p1-S1 -> C, A_R1__R2 -> A. Used for status."""
    parts = stage.split("_")
    return "_".join(parts[:2]) if len(parts) > 1 and parts[1] in GROUP_WORDS else parts[0]


def tag(out: Path, label: str) -> None:
    """Show `label` before the name of every call under <out> (metrics running side by side)."""
    with _LOCK:
        _TAGS[str(Path(out).resolve())] = label


def tag_of(out: Path) -> str | None:
    with _LOCK:
        return _TAGS.get(str(Path(out).resolve()))


def call_name(call_dir: Path) -> str:
    """'<pair> <stage>' for <out>/<pair>/<stage>, with the tag of <out> first when it has one."""
    call_dir = Path(call_dir)
    with _LOCK:
        label = _TAGS.get(str(call_dir.parent.parent))
    return f"{label + ' ' if label else ''}{call_dir.parent.name} {call_dir.name}"


def say(msg: str) -> None:
    with _LOCK:
        print(f"{time.strftime('%H:%M:%S')} {msg}", file=sys.stdout, flush=True)


def tokens(usage) -> str:
    """Short token summary from an OpenAI-compatible or Anthropic usage object."""
    if not isinstance(usage, dict):
        return "tokens ?"
    inp = usage.get("prompt_tokens", usage.get("input_tokens"))
    out = usage.get("completion_tokens", usage.get("output_tokens"))
    details = usage.get("completion_tokens_details") or {}
    reasoning = details.get("reasoning_tokens") if isinstance(details, dict) else None
    return f"in {inp} out {out}" + (f" (reasoning {reasoning})" if reasoning is not None else "")


def started(name: str) -> None:
    with _LOCK:
        _ACTIVE[name] = time.monotonic()


def finished(name: str) -> None:
    with _LOCK:
        _ACTIVE.pop(name, None)


def in_flight() -> list[tuple[str, float]]:
    now = time.monotonic()
    with _LOCK:
        return sorted(((n, now - t) for n, t in _ACTIVE.items()), key=lambda x: -x[1])


def age(seconds: float) -> str:
    s = int(seconds)
    return f"{s // 3600}h{s % 3600 // 60:02d}m" if s >= 3600 else f"{s // 60}m{s % 60:02d}s"


def record(call_dir: Path, entry: dict) -> None:
    """call_dir is <out>/<pair_id>/<stage>; the record goes to <out>/calls.jsonl."""
    path = Path(call_dir).parent.parent / "calls.jsonl"
    line = json.dumps({"time": time.strftime("%Y-%m-%dT%H:%M:%S"), "pair": Path(call_dir).parent.name,
                       "stage": Path(call_dir).name, **entry}, ensure_ascii=False)
    with _LOCK:
        with path.open("a", encoding="utf-8") as f:
            f.write(line + "\n")


def heartbeat(tally, every: float = 60.0, log=None, only: str | None = None) -> threading.Event:
    """Print the calls in flight and tally() every `every` seconds until the returned event is set.
    only: list just the calls whose name starts with this (one metric's tag, in a combined run)."""
    stop = threading.Event()
    log = log or say

    def loop():
        while not stop.wait(every):
            calls = [(n, a) for n, a in in_flight() if not only or n.startswith(only)]
            shown = ", ".join(f"{n} {age(a)}" for n, a in calls[:6]) + (f", +{len(calls) - 6}" if len(calls) > 6 else "")
            log(f"in flight {len(calls)}: {shown or '-'} {tally()}")

    threading.Thread(target=loop, daemon=True).start()
    return stop
