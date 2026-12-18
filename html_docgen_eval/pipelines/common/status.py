"""`python -m pipelines.<metric> status --out <out>`: where a run stands, from another terminal.

Reads only <out>: inputs.jsonl, <pair>/<result_file>, <pair>/error.txt and calls.jsonl (written by
progress.py). Shows pairs done / failed / in progress (with the last stage reached), calls in flight
with their age, per stage the calls finished, mean seconds and output tokens, answers cut at
max_tokens or stopped for repeating, calls asked again (by stage and by cause; pairs done first time
vs after asking a call again), overall output tokens per second, a rough time left, and, for openai_compatible runs,
the vLLM server's load from its /metrics endpoint (requests running and waiting, KV cache use).
"""
from __future__ import annotations

import json
import os
import re
import time
import urllib.request
from collections import defaultdict
from datetime import datetime
from pathlib import Path

from .progress import age, stage_group  # noqa: F401 - stage_group re-exported


def _events(out: Path) -> list[dict]:
    path = out / "calls.jsonl"
    if not path.is_file():
        return []
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            rows.append(json.loads(line))
        except ValueError:
            continue
    return rows


def _out_tokens(usage) -> int:
    if not isinstance(usage, dict):
        return 0
    return int(usage.get("completion_tokens", usage.get("output_tokens")) or 0)


def server_load(cfg: dict, timeout: float = 5.0) -> str:
    """One line from vLLM /metrics: requests running / waiting and KV cache use."""
    oc = cfg.get("openai_compatible", {})
    base = (oc.get("base_url") or "").rstrip("/")
    if cfg.get("backend") != "openai_compatible" or not base:
        return ""
    url = re.sub(r"/v1$", "", base) + "/metrics"
    headers = {}
    key = os.environ.get(oc.get("api_key_env") or "")
    if key:
        headers["Authorization"] = f"Bearer {key}"
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=timeout) as r:
            text = r.read().decode("utf-8", "replace")
    except Exception as e:  # noqa: BLE001 - the server may not expose metrics
        return f"server: metrics unavailable ({url}: {e})"
    sums = defaultdict(float)
    for line in text.splitlines():
        m = re.match(r"^(vllm:[a-z_]+)(?:\{[^}]*\})?\s+([0-9.eE+-]+)$", line)
        if m:
            sums[m.group(1)] += float(m.group(2))
    cache = sums.get("vllm:gpu_cache_usage_perc", sums.get("vllm:kv_cache_usage_perc"))
    parts = [f"running {sums['vllm:num_requests_running']:.0f}" if "vllm:num_requests_running" in sums else "",
             f"waiting {sums['vllm:num_requests_waiting']:.0f}" if "vllm:num_requests_waiting" in sums else "",
             f"KV cache {cache * 100:.0f}%" if cache is not None else ""]
    shown = ", ".join(p for p in parts if p)
    return f"server: {shown}" if shown else f"server: no vLLM metrics found at {url}"


def summarize(out: Path, result_file: str, server: bool = True) -> str:
    out = Path(out).resolve()
    ids = [json.loads(l)["pair_id"] for l in (out / "inputs.jsonl").read_text(encoding="utf-8").splitlines()
           if l.strip()] if (out / "inputs.jsonl").is_file() else []
    events = _events(out)
    open_calls, last_stage, groups = {}, {}, defaultdict(lambda: {"n": 0, "sec": 0.0, "tok": 0, "cut": 0, "err": 0,
                                                                  "retry": 0})
    causes, retried_pairs = defaultdict(int), set()
    first = last = None
    total_tok = 0
    for e in events:
        t = datetime.fromisoformat(e["time"]).timestamp()
        first = t if first is None else min(first, t)
        last = t if last is None else max(last, t)
        key = (e["pair"], e["stage"])
        last_stage[e["pair"]] = e["stage"]
        kind = e.get("event", "end")
        if kind == "start":
            open_calls[key] = t
            continue
        if kind == "retry":                                   # adapter / stages asked a failed call again
            groups[stage_group(e["stage"])]["retry"] += 1
            causes[e.get("cause", "?")] += 1
            retried_pairs.add(e["pair"])
            continue
        open_calls.pop(key, None)
        g = groups[stage_group(e["stage"])]
        if kind == "error":
            g["err"] += 1
            continue
        g["n"] += 1
        g["sec"] += e.get("elapsed_s") or 0
        tok = _out_tokens(e.get("usage"))
        g["tok"] += tok
        total_tok += tok
        g["cut"] += e.get("finish_reason") in ("length", "max_tokens", "repeating", "thinking_cap")
    done = [p for p in ids if (out / p / result_file).is_file()]
    failed = [p for p in ids if p not in done and (out / p / "error.txt").is_file()]
    busy = sorted({p for p, _ in open_calls} - set(done) - set(failed))
    done_retried = [p for p in done if p in retried_pairs]
    lines = [f"{out}",
             f"pairs {len(ids)}: done {len(done)} ({len(done) - len(done_retried)} first time, "
             f"{len(done_retried)} after asking a call again), failed {len(failed)}, in progress {len(busy)}, "
             f"not finished {len(ids) - len(done) - len(failed)}"]
    if causes:
        lines.append("calls asked again, by cause: " + ", ".join(f"{c} {n}" for c, n in sorted(causes.items())))
    now = time.time()
    if open_calls:
        lines.append(f"calls in flight {len(open_calls)} (a call still open after the run stopped shows here too):")
        for (p, s), t in sorted(open_calls.items(), key=lambda kv: kv[1])[:12]:
            lines.append(f"  {p} {s}  {age(now - t)}")
    if groups:
        lines.append("stage        calls  mean s  mean out tok  cut or stopped  errors  retries")
        for name, g in sorted(groups.items()):
            mean_s = g["sec"] / g["n"] if g["n"] else 0
            mean_t = g["tok"] / g["n"] if g["n"] else 0
            lines.append(f"  {name:<11}{g['n']:>5}  {mean_s:>6.0f}  {mean_t:>12.0f}  {g['cut']:>14}  {g['err']:>6}"
                         f"  {g['retry']:>7}")
    if first is not None and last and last > first:
        lines.append(f"output tokens {total_tok} in {age(last - first)} wall time: {total_tok / (last - first):.1f} tok/s")
        finished = len(done) + len(failed)
        if 0 < finished < len(ids):
            left = (now - first) / finished * (len(ids) - finished)
            lines.append(f"rough time left at this pace: {age(left)}")
    if failed:
        lines.append("failed: " + ", ".join(failed[:20]) + (f" +{len(failed) - 20}" if len(failed) > 20 else ""))
        for p in failed[:10]:                                 # first line of error.txt is the reason
            first_line = (out / p / "error.txt").read_text(encoding="utf-8", errors="replace").split("\n", 1)[0]
            lines.append(f"  {p}: {first_line[:300]}")
    if server and (out / "config.json").is_file():
        load = server_load(json.loads((out / "config.json").read_text(encoding="utf-8")))
        if load:
            lines.append(load)
    if busy:
        lines.append("last stage per pair in progress: " + ", ".join(f"{p} {last_stage.get(p, '?')}" for p in busy[:12]))
    return "\n".join(lines)
