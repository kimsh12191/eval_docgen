"""Ask one stage of a pipeline: one call, or several independent calls at once.

answer()       one call; an answer that fails its check is asked again up to
               `retries` times (rejected answers are kept as response.rejected<N>.txt).
answer_many()  independent calls of one stage, sent in parallel (run.max_concurrent_requests).
               Every call that is still waiting is requested before the single
               PendingCall is raised, so the subagent relay stops once per stage.

A check function takes the parsed JSON and returns the cleaned answer, or raises
CheckError. A failed check is asked again with generation.recovery.bad_format (e.g. another
temperature: at temperature 0 the same request gives the same answer). Cut answers and
timeouts are asked again inside adapter.call(), by cause; one that stays cut
(ResponseTruncated) makes the job an error.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .adapter import PendingCall, ResponseTruncated, call, parse_json, reject


class CheckError(ValueError):
    pass


def answer(d: Path, prompt: str, images: list[str], cfg: dict, check, retries: int):
    while True:
        used = len(list(d.glob("response.rejected*.txt")))
        text = call(prompt, images, d, cfg, retry_of="bad_format" if used else None)   # may raise PendingCall
        try:
            return check(parse_json(text))
        except (ValueError, TypeError, KeyError) as e:      # CheckError is a ValueError
            if used >= retries:
                raise CheckError(f"{d.name}: {e}") from None
            reject(d, used + 1)


def answer_many(jobs: dict, cfg: dict, retries: int):
    """jobs: name -> (dir, prompt, images, check). Returns (answers, errors): errors maps a
    job to the reason its answer is unusable (failed check or truncated). Raises one
    PendingCall after every waiting job has been requested."""
    got, errors, pending = {}, {}, None

    def one(item):
        name, (d, prompt, images, check) = item
        try:
            return name, "ok", answer(d, prompt, images, cfg, check, retries)
        except PendingCall as p:
            return name, "pending", p
        except (CheckError, ResponseTruncated) as e:
            return name, "error", str(e)

    workers = max(1, min(len(jobs), cfg["run"]["max_concurrent_requests"]))
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for name, kind, value in pool.map(one, jobs.items()):
            if kind == "ok":
                got[name] = value
            elif kind == "pending":
                pending = pending or value
            else:
                errors[name] = value
    if pending:
        raise pending
    return got, errors
