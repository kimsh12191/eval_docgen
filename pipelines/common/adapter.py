"""VLM adapter. Every model call in the pipeline goes through `call()`.

Settings come from the pipeline config (pipelines/config.json; see config.py).
Backends:
  anthropic_api      ANTHROPIC_API_KEY present; uses the anthropic SDK.
                     Model: anthropic_api.model.
  openai_compatible  vLLM (e.g. internal DeepSeek V4.1 Flash): openai_compatible.base_url
                     (…/v1) and .model. If the environment variable named by
                     .api_key_env is set, it is sent as a Bearer token.
                     .extra_body is merged into every request as given (e.g. thinking
                     switches such as chat_template_kwargs); all stages send the same.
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


class ApiError(RuntimeError):
    """The model server refused the request (HTTP status) or could not be reached.

    message: the server's own reason (from the error body) or the connection error.
    body:    the full error body as the server sent it.
    call / error_file are filled in by call(): which call failed and where its error.txt is.
    """

    def __init__(self, message: str, status: int | None = None, body: str = "", request_bytes: int | None = None):
        super().__init__(message)
        self.message, self.status, self.body, self.request_bytes = message, status, body, request_bytes
        self.call: str | None = None
        self.error_file: Path | None = None

    def __str__(self) -> str:
        head = f"HTTP {self.status}" if self.status else "no response"
        where = f"{self.call}: " if self.call else ""
        tail = f" (details: {self.error_file})" if self.error_file else ""
        return f"{where}{head}: {self.message}{tail}"


def _server_message(body: str) -> str:
    """The reason in an error body: vLLM/OpenAI send {"message": ...} or {"error": {"message": ...}}."""
    try:
        data = json.loads(body)
    except ValueError:
        return " ".join(body.split())[:1000] or "(empty error body)"
    err = data.get("error") if isinstance(data, dict) else None
    msg = (err.get("message") if isinstance(err, dict) else err) or (data.get("message") if isinstance(data, dict) else None)
    return " ".join(str(msg or body).split())[:1000]


def _image_info(path: str) -> str:
    """name, pixel size and file size of one request image (pixel size needs Pillow)."""
    p = Path(path)
    try:
        size = p.stat().st_size
    except OSError:
        return f"{p} (missing)"
    dims = "?x?"
    try:
        from PIL import Image
        with Image.open(p) as im:
            dims = f"{im.width}x{im.height}"
    except Exception:  # noqa: BLE001 - size only for the log
        pass
    return f"{p.name} {dims} px, {size / 1e6:.2f} MB"


def _request_summary(prompt: str, images: list[str], cfg: dict) -> dict:
    backend, gen = cfg["backend"], cfg["generation"]
    model = (cfg.get(backend) or {}).get("model")
    out = {"backend": backend, "model": model, "max_tokens": gen["max_tokens"], "temperature": gen["temperature"],
           "prompt_chars": len(prompt), "images": [_image_info(p) for p in images]}
    if backend == "openai_compatible":
        out["url"] = cfg["openai_compatible"]["base_url"].rstrip("/") + "/chat/completions"
        out["extra_body"] = cfg["openai_compatible"].get("extra_body", {})
    return out


def _write_error(call_dir: Path, name: str, e: BaseException, elapsed: float, request: dict) -> Path:
    """call_dir/error.txt: what failed, the server's full answer, what was sent, the traceback."""
    import traceback
    lines = [f"call:     {name}", f"time:     {time.strftime('%Y-%m-%dT%H:%M:%S')}",
             f"elapsed:  {elapsed}s", f"error:    {type(e).__name__}: {getattr(e, 'message', e)}"]
    if isinstance(e, ApiError):
        lines.append(f"status:   {e.status}")
        if e.request_bytes is not None:
            lines.append(f"request body size: {e.request_bytes / 1e6:.2f} MB")
    lines += ["", "request:"] + [f"  {k}: {v}" for k, v in request.items() if k != "images"]
    lines += [f"  image {i}: {v}" for i, v in enumerate(request["images"], 1)]
    if isinstance(e, ApiError) and e.body:
        lines += ["", "server response body (as sent):", e.body]
    lines += ["", "traceback:", "".join(traceback.format_exception(type(e), e, e.__traceback__)).rstrip()]
    path = call_dir / "error.txt"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


_SLOTS: dict[int, threading.BoundedSemaphore] = {}
_SLOTS_LOCK = threading.Lock()


def _slot(n: int) -> threading.BoundedSemaphore:
    with _SLOTS_LOCK:
        return _SLOTS.setdefault(n, threading.BoundedSemaphore(max(1, n)))


MEDIA_TYPES = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp"}


def _media_type(path: str) -> str:
    """The image's media type from its extension (sources may be JPEG or WebP; crops and renders are PNG)."""
    return MEDIA_TYPES.get(Path(path).suffix.lower(), "image/png")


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
    # the exact prompt and images, kept as evidence for the report (never sent anywhere)
    (call_dir / "request.md").write_text(
        f"{prompt}\n\n## Images\n" + "\n".join(f"- {p}" for p in images) + "\n", encoding="utf-8")
    name = f"{call_dir.parent.name} {call_dir.name}"
    with _slot(cfg["run"]["concurrency"]):
        started = time.monotonic()
        progress.say(f"{name}: start ({len(images)} image{'s' if len(images) != 1 else ''})")
        progress.started(name)
        progress.record(call_dir, {"event": "start", "images": len(images)})
        try:
            if backend == "anthropic_api":
                text, finish, usage, meta = _anthropic(prompt, images, cfg)
            elif backend == "openai_compatible":
                text, finish, usage, meta = _openai_compatible(prompt, images, cfg)
            else:
                raise ValueError(backend)
        except Exception as e:
            elapsed = round(time.monotonic() - started, 1)
            request = _request_summary(prompt, images, cfg)
            try:
                path = _write_error(call_dir, name, e, elapsed, request)
            except OSError as w:                          # never hide the real error behind this one
                path = f"(error.txt not written: {w})"
            if isinstance(e, ApiError):
                e.call, e.error_file = call_dir.name, path
            reason = e.message if isinstance(e, ApiError) else f"{type(e).__name__}: {e}"
            status = f"HTTP {e.status} " if isinstance(e, ApiError) and e.status else ""
            progress.say(f"{name}: ERROR {status}after {elapsed}s: {reason}")
            progress.say(f"{name}:   sent {'; '.join(request['images']) or 'no image'}; prompt {len(prompt)} chars, "
                         f"max_tokens {request['max_tokens']}"
                         + (f", extra_body {json.dumps(request['extra_body'], ensure_ascii=False)}"
                            if "extra_body" in request else ""))
            progress.say(f"{name}:   details: {path}")
            progress.record(call_dir, {"event": "error", "elapsed_s": elapsed, "error_type": type(e).__name__,
                                       "status": getattr(e, "status", None), "error": reason,
                                       "request": request, "error_file": str(path)})
            raise
        finally:
            progress.finished(name)
        elapsed = round(time.monotonic() - started, 1)
        (call_dir / "error.txt").unlink(missing_ok=True)     # an earlier failed try of this call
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
    content = [{"type": "image", "source": {"type": "base64", "media_type": _media_type(p),
                "data": base64.b64encode(Path(p).read_bytes()).decode()}} for p in images]
    content.append({"type": "text", "text": prompt})
    msg = anthropic.Anthropic().messages.create(
        model=model, max_tokens=gen["max_tokens"], temperature=gen["temperature"],
        messages=[{"role": "user", "content": content}])
    text = "".join(b.text for b in msg.content if b.type == "text")
    usage = {"input_tokens": msg.usage.input_tokens, "output_tokens": msg.usage.output_tokens}
    return text, msg.stop_reason, usage, {"model": model, "seed": "not supported"}


def _openai_compatible(prompt: str, images: list[str], cfg: dict):
    import urllib.error
    import urllib.request
    gen, oc = cfg["generation"], cfg["openai_compatible"]
    base, model = oc["base_url"].rstrip("/"), oc["model"]
    if not base or not model:
        raise RuntimeError("set openai_compatible.base_url and .model in the config "
                           "(or DOCGEN_VLLM_BASE_URL / DOCGEN_VLLM_MODEL)")
    content = [{"type": "text", "text": prompt}] + [
        {"type": "image_url", "image_url": {"url": f"data:{_media_type(p)};base64,"
         + base64.b64encode(Path(p).read_bytes()).decode()}} for p in images]
    body = {"model": model, "messages": [{"role": "user", "content": content}],
            "temperature": gen["temperature"], "seed": gen["seed"], "max_tokens": gen["max_tokens"],
            **oc.get("extra_body", {})}
    headers = {"Content-Type": "application/json"}
    key = os.environ.get(oc["api_key_env"]) if oc.get("api_key_env") else None
    if key:
        headers["Authorization"] = f"Bearer {key}"
    payload = json.dumps(body).encode()
    rq = urllib.request.Request(base + "/chat/completions", payload, headers)
    try:
        with urllib.request.urlopen(rq, timeout=oc["timeout_s"]) as r:
            data = json.load(r)
    except urllib.error.HTTPError as e:            # the server says why in the body (e.g. context length)
        try:
            detail = e.read().decode("utf-8", "replace")
        except Exception:  # noqa: BLE001 - body unreadable: keep the status
            detail = ""
        raise ApiError(_server_message(detail) if detail else str(e.reason), e.code, detail, len(payload)) from None
    except (urllib.error.URLError, TimeoutError, ConnectionError) as e:   # no answer from the server
        why = getattr(e, "reason", None) or e
        raise ApiError(f"{base}/chat/completions unreachable: {type(why).__name__}: {why}",
                       request_bytes=len(payload)) from None
    choice = data["choices"][0]
    # with a reasoning parser the thinking arrives in reasoning_content (newer vLLM: reasoning)
    # and content may be null; the thinking is kept in reasoning.txt by call()
    msg = choice["message"]
    text = msg.get("content") or ""
    reasoning = msg.get("reasoning_content") or msg.get("reasoning") or ""
    return text, choice.get("finish_reason"), data.get("usage"), {"_reasoning": reasoning,
        "model": model, "base_url": base, "seed": gen["seed"], "extra_body": oc.get("extra_body", {}),
        "auth": bool(key)}


def parse_json(text: str) -> dict:
    """The JSON object in a model answer; reasoning blocks (<think>...</think>) are dropped first."""
    t = re.sub(r"<think>.*?</think>", "", text, flags=re.S).strip()
    if t.startswith("```"):
        t = t.split("\n", 1)[1].rsplit("```", 1)[0]
    s, e = t.find("{"), t.rfind("}")
    return json.loads(t[s:e + 1])
