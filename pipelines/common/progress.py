"""Progress lines while a run is going, and a per-call record for later analysis.

say()      one timestamped line on stdout, flushed (visible under nohup / tee); thread-safe.
record()   appends one JSON line per finished model call to <out>/calls.jsonl
           (pair, stage, elapsed, tokens, finish reason), so token use per stage can be summed.
"""
from __future__ import annotations

import json
import sys
import threading
import time
from pathlib import Path

_LOCK = threading.Lock()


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


def record(call_dir: Path, entry: dict) -> None:
    """call_dir is <out>/<pair_id>/<stage>; the record goes to <out>/calls.jsonl."""
    path = Path(call_dir).parent.parent / "calls.jsonl"
    line = json.dumps({"time": time.strftime("%Y-%m-%dT%H:%M:%S"), "pair": Path(call_dir).parent.name,
                       "stage": Path(call_dir).name, **entry}, ensure_ascii=False)
    with _LOCK:
        with path.open("a", encoding="utf-8") as f:
            f.write(line + "\n")
