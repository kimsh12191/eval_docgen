"""VLM adapter. Every model call in the pipeline goes through `call()`.

Settings come from the pipeline config (pipelines/config.json; see config.py).
Backends:
  anthropic_api      ANTHROPIC_API_KEY present; uses the anthropic SDK.
                     Model: anthropic_api.model.
  openai_compatible  vLLM (e.g. internal DeepSeek V4.1 Flash): openai_compatible.base_url
                     (…/v1) and .model. If the environment variable named by
                     .api_key_env is set, it is sent as a Bearer token.
                     .extra_body is merged into the request (e.g. reasoning_effort).
  subagent_relay     No key. Writes request.md and raises PendingCall; an
                     orchestrator hands the request file to one fresh subagent
                     which writes response.txt verbatim.
generation.temperature / seed / max_tokens apply to both API backends.

call_meta.json records the backend, the controllable parameters and, for the API
backends, token usage, finish reason and elapsed seconds.

Every API call prints a start and an end line (pair, stage, seconds, tokens, finish reason) and
is recorded in <out>/calls.jsonl (progress.py).

When the server returns the model's thinking separately (vLLM reasoning parser:
reasoning_content), it is kept in reasoning.txt next to the answer, also for cut answers.

An answer that stopped at max_tokens is not usable: it is kept as
response.truncated.txt (never response.txt) and ResponseTruncated is raised, also
when the run is resumed. At most run.concurrency requests are in flight at once.
"""
from __future__ import annotations

import base64
import json
import os
import re
import threading
import time
from pathlib import Path

from . import progress
from .config import ensure, env, require_env  # noqa: F401 - env helpers re-exported


class PendingCall(Exception):
    def __init__(self, request_path: Path):
        super().__init__(str(request_path))
        self.request_path = request_path


class ResponseTruncated(RuntimeError):
    """The model used all max_tokens before finishing its answer."""


_SLOTS: dict[int, threading.BoundedSemaphore] = {}
_SLOTS_LOCK = threading.Lock()


def _slot(n: int) -> threading.BoundedSemaphore:
    with _SLOTS_LOCK:
        return _SLOTS.setdefault(n, threading.BoundedSemaphore(max(1, n)))


def _meta(call_dir: Path, backend: str, **kw):
    (call_dir / "call_meta.json").write_text(
        json.dumps({"backend": backend, **kw}, ensure_ascii=False, indent=2), encoding="utf-8")


def _truncated(call_dir: Path, usage) -> ResponseTruncated:
    return ResponseTruncated(f"{call_dir.name}: answer cut at max_tokens (usage {usage}); "
                             f"see {call_dir / 'response.truncated.txt'}")


def call(prompt: str, images: list[str], call_dir: Path, cfg) -> str:
    """cfg: the pipeline config (or, for older callers, a backend name)."""
    cfg = ensure(cfg)
    backend, gen = cfg["backend"], cfg["generation"]
    call_dir.mkdir(parents=True, exist_ok=True)
    resp = call_dir / "response.txt"
    if resp.exists():
        return resp.read_text(encoding="utf-8")
    cut = call_dir / "response.truncated.txt"
    if cut.exists():
        meta = json.loads((call_dir / "call_meta.json").read_text(encoding="utf-8"))
        raise _truncated(call_dir, meta.get("usage"))
    if backend == "subagent_relay":
        req = call_dir / "request.md"
        img_lines = "\n".join(f"- {p}" for p in images)
        req.write_text(
            f"{prompt}\n\n## Images (open each with the Read tool)\n{img_lines}\n\n"
            f"## Output\nWrite ONLY your final answer (the JSON object, no prose, no code "
            f"fence) to this file with the Write tool:\n{resp}\n", encoding="utf-8")
        _meta(call_dir, backend, model="sonnet (Agent tool alias)", temperature="uncontrolled",
              seed="uncontrolled", max_tokens="uncontrolled", system_prompt="subagent default + agent def")
        raise PendingCall(req)
    name = f"{call_dir.parent.name} {call_dir.name}"
    # per-stage reasoning effort: the metric's "effort" table, keyed by stage (progress.stage_group)
    effort = (cfg.get("_effort") or {}).get(progress.stage_group(call_dir.name))
    with _slot(cfg["run"]["concurrency"]):
        started = time.monotonic()
        progress.say(f"{name}: start ({len(images)} image{'s' if len(images) != 1 else ''})")
        progress.started(name)
        progress.record(call_dir, {"event": "start", "images": len(images)})
        try:
            if backend == "anthropic_api":
                text, finish, usage, meta = _anthropic(prompt, images, cfg)
            elif backend == "openai_compatible":
                text, finish, usage, meta = _openai_compatible(prompt, images, cfg, effort)
            else:
                raise ValueError(backend)
        except Exception as e:
            elapsed = round(time.monotonic() - started, 1)
            progress.say(f"{name}: ERROR after {elapsed}s: {e!r}")
            progress.record(call_dir, {"event": "error", "elapsed_s": elapsed, "error": repr(e)})
            raise
        finally:
            progress.finished(name)
        elapsed = round(time.monotonic() - started, 1)
    reasoning = meta.pop("_reasoning", "")
    if reasoning:
        (call_dir / "reasoning.txt").write_text(reasoning, encoding="utf-8")
    _meta(call_dir, backend, **meta, temperature=gen["temperature"], max_tokens=gen["max_tokens"],
          finish_reason=finish, usage=usage, elapsed_s=elapsed)
    cut_off = finish in ("length", "max_tokens")
    progress.say(f"{name}: {'CUT AT MAX_TOKENS' if cut_off else 'done'} {elapsed}s, {progress.tokens(usage)}, "
                 f"finish {finish}")
    progress.record(call_dir, {"event": "end", "elapsed_s": elapsed, "finish_reason": finish, "usage": usage})
    if cut_off:
        cut.write_text(text, encoding="utf-8")
        raise _truncated(call_dir, usage)
    resp.write_text(text, encoding="utf-8")
    return text


def _anthropic(prompt: str, images: list[str], cfg: dict):
    import anthropic
    gen, model = cfg["generation"], cfg["anthropic_api"]["model"]
    content = [{"type": "image", "source": {"type": "base64", "media_type": "image/png",
                "data": base64.b64encode(Path(p).read_bytes()).decode()}} for p in images]
    content.append({"type": "text", "text": prompt})
    msg = anthropic.Anthropic().messages.create(
        model=model, max_tokens=gen["max_tokens"], temperature=gen["temperature"],
        messages=[{"role": "user", "content": content}])
    text = "".join(b.text for b in msg.content if b.type == "text")
    usage = {"input_tokens": msg.usage.input_tokens, "output_tokens": msg.usage.output_tokens}
    return text, msg.stop_reason, usage, {"model": model, "seed": "not supported"}


def _openai_compatible(prompt: str, images: list[str], cfg: dict, effort: str | None = None):
    import urllib.request
    gen, oc = cfg["generation"], cfg["openai_compatible"]
    base, model = oc["base_url"].rstrip("/"), oc["model"]
    if not base or not model:
        raise RuntimeError("set openai_compatible.base_url and .model in the config "
                           "(or DOCGEN_VLLM_BASE_URL / DOCGEN_VLLM_MODEL)")
    content = [{"type": "text", "text": prompt}] + [
        {"type": "image_url", "image_url": {"url": "data:image/png;base64,"
         + base64.b64encode(Path(p).read_bytes()).decode()}} for p in images]
    body = {"model": model, "messages": [{"role": "user", "content": content}],
            "temperature": gen["temperature"], "seed": gen["seed"], "max_tokens": gen["max_tokens"],
            **oc.get("extra_body", {})}
    if effort:
        body["reasoning_effort"] = effort
    headers = {"Content-Type": "application/json"}
    key = os.environ.get(oc["api_key_env"]) if oc.get("api_key_env") else None
    if key:
        headers["Authorization"] = f"Bearer {key}"
    rq = urllib.request.Request(base + "/chat/completions", json.dumps(body).encode(), headers)
    with urllib.request.urlopen(rq, timeout=oc["timeout_s"]) as r:
        data = json.load(r)
    choice = data["choices"][0]
    # with a reasoning parser the thinking arrives in reasoning_content (newer vLLM: reasoning)
    # and content may be null; the thinking is kept in reasoning.txt by call()
    msg = choice["message"]
    text = msg.get("content") or ""
    reasoning = msg.get("reasoning_content") or msg.get("reasoning") or ""
    return text, choice.get("finish_reason"), data.get("usage"), {"_reasoning": reasoning,
        "model": model, "base_url": base, "seed": gen["seed"], "extra_body": oc.get("extra_body", {}), "reasoning_effort": body.get("reasoning_effort"),
        "auth": bool(key)}


def parse_json(text: str) -> dict:
    """The JSON object in a model answer; reasoning blocks (<think>...</think>) are dropped first."""
    t = re.sub(r"<think>.*?</think>", "", text, flags=re.S).strip()
    if t.startswith("```"):
        t = t.split("\n", 1)[1].rsplit("```", 1)[0]
    s, e = t.find("{"), t.rfind("}")
    return json.loads(t[s:e + 1])
