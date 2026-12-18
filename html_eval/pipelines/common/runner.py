"""Run one metric over a list of pairs (one pair is a list of length 1).

Layout: <out>/<pair_id>/{run.json, rendered/, <stage dirs>, <result_file>, ...}.
Re-running with the same <out> resumes; pairs whose result file exists are
skipped. <out>/inputs.jsonl records the inputs of the run.

The metric supplies `measure(run_dir, cfg) -> dict` (it reads run_dir/run.json,
writes run_dir/<result_file> and returns the result with a "status" key). The
settings used are written to <out>/config.json; resuming with settings that
could change a result is refused. Inputs are rendered one pair at a time; pairs
are then measured in parallel (run.max_concurrent_requests).
"""
from __future__ import annotations

import json
import time
import traceback
import zlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Callable

from . import config as C
from . import progress
from .adapter import PendingCall
from .pairs import Pair
from .render import to_images


def _seed(pair_id: str) -> int:
    return zlib.crc32(pair_id.encode()) % 100000  # stable control sampling per pair


def _prepare(pair: Pair, run_dir: Path, render: dict) -> None:
    path = run_dir / "run.json"
    inputs = {"src_inputs": list(pair.src), "cand_inputs": list(pair.gen)}
    if path.exists():
        saved = json.loads(path.read_text(encoding="utf-8"))
        if {k: saved.get(k) for k in inputs} != inputs:
            raise ValueError(f"{run_dir} holds different inputs; use a fresh --out")
        return
    run_dir.mkdir(parents=True, exist_ok=True)
    cfg = {**inputs,
           "src_images": to_images(list(pair.src), run_dir / "rendered" / "src", render),
           "cand_images": to_images(list(pair.gen), run_dir / "rendered" / "cand", render),
           "seed": _seed(pair.pair_id)}
    path.write_text(json.dumps(cfg, indent=2), encoding="utf-8")


def run_pairs(pairs: list[Pair], out: Path, cfg: dict,
              measure: Callable[[Path, dict], dict], result_file: str, log=progress.say) -> dict:
    out = Path(out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    if result_file == "m1.json":
        from ..m1_semantic.aggregate import METRIC_ID
        from ..m1_semantic.anchored_prompts import PROMPT_VERSION
        cfg = {**cfg, "m1_version": [METRIC_ID, PROMPT_VERSION]}
    C.record(out, cfg)
    backend = cfg["backend"]
    model = {"openai_compatible": cfg["openai_compatible"]["model"],
             "anthropic_api": cfg["anthropic_api"]["model"]}.get(backend, "")
    log(f"backend {backend}" + (f" | model {model}" if model else "") + f" | {len(pairs)} pairs"
        f" | max_concurrent_requests {cfg['run']['max_concurrent_requests']} | {out}")
    with (out / "inputs.jsonl").open("w", encoding="utf-8") as f:
        for p in pairs:
            f.write(json.dumps({"pair_id": p.pair_id, "src": list(p.src), "gen": list(p.gen)},
                               ensure_ascii=False) + "\n")
    done, pending, failed = [], [], []

    def fail(pair_id: str, e: Exception) -> None:
        failed.append(pair_id)
        run_dir = out / pair_id
        run_dir.mkdir(parents=True, exist_ok=True)
        # first line: what went wrong; the call's own error.txt (adapter) has the request and server answer
        trace = "".join(traceback.format_exception(type(e), e, e.__traceback__)).rstrip()
        (run_dir / "error.txt").write_text(f"{type(e).__name__}: {e}\n\n{trace}\n", encoding="utf-8")
        log(f"{pair_id}: ERROR {type(e).__name__}: {e}")

    todo = []
    for pair in pairs:                       # rendering uses a browser: one pair at a time
        run_dir = out / pair.pair_id
        try:
            _prepare(pair, run_dir, cfg["render"])
        except Exception as e:  # noqa: BLE001 - keep going, record the failure
            fail(pair.pair_id, e)
            continue
        if (run_dir / result_file).is_file():
            done.append(pair.pair_id)
        else:
            todo.append(pair.pair_id)

    def tally() -> str:
        return (f"[{len(done) + len(pending) + len(failed)}/{len(pairs)} pairs: done {len(done)}, "
                f"pending {len(pending)}, failed {len(failed)}]")

    def measure_one(pair_id: str) -> None:
        run_dir = out / pair_id
        (run_dir / "error.txt").unlink(missing_ok=True)
        started = time.monotonic()
        log(f"{pair_id}: measuring")
        try:
            result = measure(run_dir, cfg)
            done.append(pair_id)
            log(f"{pair_id}: {result['status']} in {time.monotonic() - started:.0f}s {tally()}")
        except PendingCall as p:
            pending.append(pair_id)
            log(f"{pair_id}: PENDING {p.request_path} {tally()}")
        except Exception as e:  # noqa: BLE001 - keep going, record the failure
            fail(pair_id, e)
            log(tally())

    if done:
        log(f"{len(done)} pairs already measured, {len(todo)} to go")
    # pairs run in parallel; the adapter caps the requests in flight at run.max_concurrent_requests
    label = progress.tag_of(out)             # set when metrics run side by side (combined)
    beat = progress.heartbeat(tally, log=log, only=f"{label} " if label else None) if todo else None
    try:
        with ThreadPoolExecutor(max_workers=max(1, cfg["run"]["max_concurrent_requests"])) as pool:
            list(pool.map(measure_one, todo))
    finally:
        if beat:
            beat.set()
    summary = {"backend": backend, "out": str(out), "pairs": len(pairs),
               "done": len(done), "pending": len(pending), "failed": sorted(failed)}
    log(json.dumps(summary, ensure_ascii=False))
    return summary
