"""Ask one stage of a pipeline: one call, or several independent calls at once.

answer()       one call; an answer that fails its check is asked again up to
               `retries` times (rejected answers are kept as response.rejected<N>.txt).
answer_many()  independent calls of one stage, sent in parallel (run.concurrency).
               Every call that is still waiting is requested before the single
               PendingCall is raised, so the subagent relay stops once per stage.

A check function takes the parsed JSON and returns the cleaned answer, or raises
CheckError. A call that ran out of tokens (ResponseTruncated) is not retried:
the same request would be cut again.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .adapter import PendingCall, ResponseTruncated, call, parse_json


class CheckError(ValueError):
    pass


def answer(d: Path, prompt: str, images: list[str], cfg: dict, check, retries: int):
    while True:
        text = call(prompt, images, d, cfg)                   # may raise PendingCall
        try:
            return check(parse_json(text))
        except (ValueError, TypeError, KeyError) as e:      # CheckError is a ValueError
            used = len(list(d.glob("response.rejected*.txt")))
            if used >= retries:
                raise CheckError(f"{d.name}: {e}") from None
            (d / "response.txt").rename(d / f"response.rejected{used + 1}.txt")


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

    workers = max(1, min(len(jobs), cfg["run"]["concurrency"]))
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
