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
when the run is resumed. At most run.max_concurrent_requests requests are in flight at once.

openai_compatible requests are streamed. What has arrived so far is written to
response.partial.txt, which is removed when the call ends and kept when it fails (timeout,
lost connection), so a stuck call shows what the model was doing. With
openai_compatible.stop_on_repeat the adapter stops an answer whose text keeps repeating
(a thinking loop) and treats it like one cut at max_tokens (finish reason "repeating").
With openai_compatible.max_thinking_tokens > 0 it also stops a call whose thinking runs past that
many tokens (finish reason "thinking_cap"), which is then asked again as thinking_too_long. This
catches thinking that circles without repeating itself word for word, which the repeat check misses.
"""
from __future__ import annotations

import base64
import copy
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
    """The model used all max_tokens before finishing its answer, or was stopped for repeating itself.
    .cause: repeating, thinking_too_long or answer_too_long (None when read back from a resumed run)."""
    cause: str | None = None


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
        self.cause: str | None = None          # set by call(): "no_response" if asking again may help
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


REPEATING = "repeating"     # finish reason given by this adapter when it stopped a looping answer
THINKING_CAP = "thinking_cap"   # ... and when the thinking ran past openai_compatible.max_thinking_tokens
STOPPED = {REPEATING: "STOPPED: REPEATING", THINKING_CAP: "STOPPED: THINKING CAP"}


def _truncated(call_dir: Path, usage, finish=None) -> ResponseTruncated:
    why = {REPEATING: "stopped: the model kept repeating itself",
           THINKING_CAP: "stopped: thinking ran past max_thinking_tokens"}.get(finish, "answer cut at max_tokens")
    return ResponseTruncated(f"{call_dir.name}: {why} (usage {usage}); "
                             f"see {call_dir / 'response.truncated.txt'} and reasoning.txt")


def _settings(cfg: dict) -> dict:
    """The request settings a recovery may change."""
    return {"temperature": cfg["generation"]["temperature"], "max_tokens": cfg["generation"]["max_tokens"],
            "extra_body": copy.deepcopy(cfg["openai_compatible"].get("extra_body", {}))}


def _deep_merge(base: dict, over: dict) -> dict:
    out = copy.deepcopy(base)
    for k, v in over.items():
        out[k] = _deep_merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else copy.deepcopy(v)
    return out


def _apply(settings: dict, fix: dict) -> dict:
    """Settings for the next try: one cause's changes on top of the settings that failed."""
    out = copy.deepcopy(settings)
    if "temperature" in fix:
        out["temperature"] = fix["temperature"]
    if "max_tokens_factor" in fix:
        out["max_tokens"] = int(round(out["max_tokens"] * fix["max_tokens_factor"]))
    if "extra_body" in fix:
        out["extra_body"] = _deep_merge(out["extra_body"], fix["extra_body"])
    return out


def _with(cfg: dict, settings: dict) -> dict:
    out = copy.deepcopy(cfg)
    out["generation"].update(temperature=settings["temperature"], max_tokens=settings["max_tokens"])
    out["openai_compatible"]["extra_body"] = settings["extra_body"]
    return out


def _describe(fix: dict) -> str:
    parts = [f"temperature {fix['temperature']}"] if "temperature" in fix else []
    parts += [f"max_tokens x{fix['max_tokens_factor']}"] if "max_tokens_factor" in fix else []
    parts += [f"extra_body {json.dumps(fix['extra_body'], ensure_ascii=False)}"] if "extra_body" in fix else []
    parts += [f"after {fix['wait_s']}s"] if fix.get("wait_s") else []
    return ", ".join(parts) or "same settings"


def _answer_started(text: str) -> bool:
    """Did the model finish thinking and begin its answer? (thinking inline as <think>…</think> or separate)"""
    if "<think>" in text:
        text = text.split("</think>", 1)[1] if "</think>" in text else ""
    return bool(text.strip())


_sleep = time.sleep          # replaced in tests
ATTEMPT_FILES = ("call_meta.json", "reasoning.txt", "response.truncated.txt", "response.partial.txt", "error.txt")


def _attempts(call_dir: Path) -> list[dict]:
    """The earlier tries of this call that were set aside, oldest first."""
    dirs = sorted((d for d in call_dir.glob("attempt*") if (d / "retry.json").is_file()),
                  key=lambda d: int(d.name[len("attempt"):] or 0))
    return [json.loads((d / "retry.json").read_text(encoding="utf-8")) for d in dirs]


def _set_aside(call_dir: Path, n: int, cause: str, fix: dict, next_settings: dict) -> Path:
    """Move try n's files to attempt<n>/ and note why the call is asked again and with what."""
    d = call_dir / f"attempt{n}"
    d.mkdir(exist_ok=True)
    for name in ATTEMPT_FILES:
        if (call_dir / name).exists():
            (call_dir / name).replace(d / name)
    (d / "retry.json").write_text(json.dumps({"cause": cause, "fix": fix, "next_settings": next_settings,
                                              "time": time.strftime("%Y-%m-%dT%H:%M:%S")},
                                             ensure_ascii=False, indent=2), encoding="utf-8")
    return d


def reject(call_dir: Path, n: int) -> None:
    """An answer failed its format check (stages.answer): keep it as response.rejected<n>.txt, its
    earlier tries as rejected<n>_attempt*/, and note the retry. The next call() starts afresh
    with generation.recovery.bad_format."""
    (call_dir / "response.txt").rename(call_dir / f"response.rejected{n}.txt")
    for d in call_dir.glob("attempt*"):
        d.rename(call_dir / f"rejected{n}_{d.name}")
    progress.record(call_dir, {"event": "retry", "cause": "bad_format", "attempt": n + 1})


def call(prompt: str, images: list[str], call_dir: Path, cfg, retry_of: str | None = None) -> str:
    """cfg: the pipeline config (or, for older callers, a backend name).

    A try that fails is asked again with what generation.recovery gives for its cause, at most
    recovery.tries times; changes add up over tries. Causes: repeating, thinking_too_long,
    answer_too_long (cut answers), no_response (timeout, lost connection, HTTP 5xx/429). A
    request the server refuses (other HTTP 4xx) is not asked again. retry_of="bad_format" is
    given by stages.answer when it asks again after an answer that failed its check.
    """
    cfg = ensure(cfg)
    backend = cfg["backend"]
    call_dir.mkdir(parents=True, exist_ok=True)
    resp = call_dir / "response.txt"
    if resp.exists():
        return resp.read_text(encoding="utf-8")
    cut = call_dir / "response.truncated.txt"
    if cut.exists():
        meta = json.loads((call_dir / "call_meta.json").read_text(encoding="utf-8"))
        raise _truncated(call_dir, meta.get("usage"), meta.get("finish_reason"))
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
    rec = cfg["generation"].get("recovery") or {}
    tries = rec.get("tries", 0)
    history = [retry_of] if retry_of else []
    settings = _settings(cfg)
    if retry_of and rec.get(retry_of):
        settings = _apply(settings, rec[retry_of])
    earlier = _attempts(call_dir)                       # a resumed run continues where it stopped
    if earlier:
        settings = earlier[-1]["next_settings"]
        history += [a["cause"] for a in earlier]
    used = len(earlier)
    name = progress.call_name(call_dir)
    while True:
        try:
            return _attempt(prompt, images, call_dir, _with(cfg, settings), history, settings)
        except (ResponseTruncated, ApiError) as e:
            cause = getattr(e, "cause", None)
            fix = rec.get(cause) if cause else None
            if fix is None or used >= tries:
                raise
            used += 1
            settings = _apply(settings, fix)
            _set_aside(call_dir, used, cause, fix, settings)
            history.append(cause)
            progress.say(f"{name}: RETRY {used}/{tries} after {cause}: {_describe(fix)} "
                         f"(first try kept in {call_dir.name}/attempt{used})")
            progress.record(call_dir, {"event": "retry", "cause": cause, "attempt": used + 1,
                                       "settings": settings})
            if fix.get("wait_s"):
                _sleep(fix["wait_s"])


def _attempt(prompt: str, images: list[str], call_dir: Path, cfg: dict, history: list[str], settings: dict) -> str:
    """One request. Writes response.txt, or response.truncated.txt / error.txt and raises with .cause set."""
    backend, gen = cfg["backend"], cfg["generation"]
    resp, cut = call_dir / "response.txt", call_dir / "response.truncated.txt"
    name = progress.call_name(call_dir)
    partial = call_dir / "response.partial.txt"     # what has streamed in so far; kept only if the call fails
    with _slot(cfg["run"]["max_concurrent_requests"]):
        started = time.monotonic()
        progress.say(f"{name}: start ({len(images)} image{'s' if len(images) != 1 else ''})")
        progress.started(name)
        progress.record(call_dir, {"event": "start", "images": len(images)})
        try:
            if backend == "anthropic_api":
                text, finish, usage, meta = _anthropic(prompt, images, cfg)
            elif backend == "openai_compatible":
                text, finish, usage, meta = _openai_compatible(prompt, images, cfg, partial)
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
                e.cause = "no_response" if e.status is None or e.status >= 500 or e.status == 429 else None
            reason = e.message if isinstance(e, ApiError) else f"{type(e).__name__}: {e}"
            status = f"HTTP {e.status} " if isinstance(e, ApiError) and e.status else ""
            progress.say(f"{name}: ERROR {status}after {elapsed}s: {reason}")
            progress.say(f"{name}:   sent {'; '.join(request['images']) or 'no image'}; prompt {len(prompt)} chars, "
                         f"max_tokens {request['max_tokens']}"
                         + (f", extra_body {json.dumps(request['extra_body'], ensure_ascii=False)}"
                            if "extra_body" in request else ""))
            progress.say(f"{name}:   details: {path}")
            if partial.exists():
                progress.say(f"{name}:   streamed before the error: {partial}")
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
    partial.unlink(missing_ok=True)                          # answer and reasoning are kept above and below
    if history:
        meta["recovery"] = {"after": history, "settings": settings}
    _meta(call_dir, backend, **meta, temperature=gen["temperature"], max_tokens=gen["max_tokens"],
          finish_reason=finish, usage=usage, elapsed_s=elapsed)
    cut_off = finish in ("length", "max_tokens", REPEATING, THINKING_CAP)
    head = STOPPED.get(finish, "CUT AT MAX_TOKENS") if cut_off else "done"
    progress.say(f"{name}: {head} {elapsed}s, {progress.tokens(usage)}, finish {finish}")
    progress.record(call_dir, {"event": "end", "elapsed_s": elapsed, "finish_reason": finish, "usage": usage,
                               **({"recovery": history} if history else {})})
    if cut_off:
        cut.write_text(text, encoding="utf-8")
        e = _truncated(call_dir, usage, finish)
        e.cause = ("repeating" if finish == REPEATING
                   else "thinking_too_long" if finish == THINKING_CAP
                   else "answer_too_long" if _answer_started(text) else "thinking_too_long")
        raise e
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


# A looping answer: the last REPEAT_WINDOW characters occur REPEAT_TIMES times in the last
# REPEAT_SPAN characters (catches loops up to REPEAT_SPAN / REPEAT_TIMES characters long).
REPEAT_WINDOW, REPEAT_TIMES, REPEAT_SPAN = 256, 10, 50_000
REPEAT_EVERY = 2_000          # characters streamed between two checks


def repeating(text: str) -> bool:
    if len(text) < REPEAT_WINDOW * REPEAT_TIMES:
        return False
    return text[-REPEAT_SPAN:].count(text[-REPEAT_WINDOW:]) >= REPEAT_TIMES


def _read_stream(r, first: bytes, partial: Path | None, stop_on_repeat: bool, max_thinking: int = 0):
    """Read a server-sent-event chat completion; returns the same shape as a whole response.

    Everything streamed so far is written to `partial` as it arrives (thinking, then the answer),
    so a call that times out or is stopped still shows what the model was doing.

    max_thinking > 0: stop once the thinking has run past that many tokens. vLLM streams one piece
    per generated token, so thinking pieces are counted as tokens (a piece holding several tokens
    counts once: the cap can only come late, never early). Thinking is what arrives as
    reasoning_content, or answer text inside an opening <think> not yet closed.
    """
    content, reasoning, finish, usage = [], [], None, None
    log = partial.open("w", encoding="utf-8") if partial else None
    seen, checked, section, last_flush = 0, 0, None, time.monotonic()
    tail = ""                                   # the last REPEAT_SPAN characters, thinking and answer together
    thought = 0                                 # thinking pieces so far
    inline = None                               # answer opened with <think>: True until </think> arrives
    head = ""                                   # the answer's last characters, to see </think> across pieces
    try:
        line = first
        while line:
            line = line.strip()
            if line.startswith(b"data:"):
                data = line[5:].strip()
                if data == b"[DONE]":
                    break
                chunk = json.loads(data)
                if chunk.get("error"):                  # the server failed after the stream began
                    msg = data.decode("utf-8", "replace")
                    raise ApiError(_server_message(msg), (chunk["error"] or {}).get("code")
                                   if isinstance(chunk["error"], dict) else None, msg)
                usage = chunk.get("usage") or usage
                for choice in chunk.get("choices") or []:
                    delta = choice.get("delta") or {}
                    for kind, piece, parts in (("thinking", delta.get("reasoning_content") or delta.get("reasoning"), reasoning),
                                               ("answer", delta.get("content"), content)):
                        if not piece:
                            continue
                        parts.append(piece)
                        seen += len(piece)
                        tail = (tail + piece)[-REPEAT_SPAN:]
                        if kind == "thinking":
                            thought += 1
                        elif inline is None:                 # does the answer open with <think>?
                            start = "".join(content).lstrip()
                            if len(start) >= len("<think>"):
                                inline = start.startswith("<think>") and "</think>" not in start
                                thought += inline
                                head = start[-8:]
                        elif inline:
                            head = head[-8:] + piece
                            if "</think>" in head:
                                inline = False
                            else:
                                thought += 1
                        if log:
                            if section != kind:
                                log.write(f"\n===== {kind} =====\n")
                                section = kind
                            log.write(piece)
                    finish = choice.get("finish_reason") or finish
                if log and time.monotonic() - last_flush > 2:
                    log.flush()
                    last_flush = time.monotonic()
                if max_thinking and thought > max_thinking:
                    finish = THINKING_CAP           # closing the connection makes vLLM drop the request
                    break
                if stop_on_repeat and seen - checked >= REPEAT_EVERY:
                    checked = seen
                    if repeating(tail):
                        finish = REPEATING          # closing the connection makes vLLM drop the request
                        break
            line = r.readline()
    finally:
        if log:
            log.close()
    if finish in (REPEATING, THINKING_CAP) and not usage:
        usage = {"completion_tokens": None, "streamed_chars": seen, "thinking_pieces": thought}
    return "".join(content), "".join(reasoning), finish, usage


def _openai_compatible(prompt: str, images: list[str], cfg: dict, partial: Path | None = None):
    """One chat completion, streamed. openai_compatible.timeout_s is how long the server may stay
    silent (waiting in its queue, or between two streamed pieces), not the length of the whole answer:
    max_tokens and the repeat check bound that."""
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
            "stream": True, "stream_options": {"include_usage": True},
            **oc.get("extra_body", {})}
    headers = {"Content-Type": "application/json"}
    key = os.environ.get(oc["api_key_env"]) if oc.get("api_key_env") else None
    if key:
        headers["Authorization"] = f"Bearer {key}"
    payload = json.dumps(body).encode()
    rq = urllib.request.Request(base + "/chat/completions", payload, headers)
    try:
        with urllib.request.urlopen(rq, timeout=oc["timeout_s"]) as r:
            first = r.readline()
            while first and not first.strip():
                first = r.readline()
            if first.lstrip().startswith(b"data:"):
                text, reasoning, finish, usage = _read_stream(r, first, partial, oc.get("stop_on_repeat", True),
                                                              oc.get("max_thinking_tokens") or 0)
                data = None
            else:                                    # a server that ignores "stream" sends one JSON body
                data = json.loads(first + r.read())
    except urllib.error.HTTPError as e:           # the server says why in the body (e.g. context length)
        try:
            detail = e.read().decode("utf-8", "replace")
        except Exception:  # noqa: BLE001 - body unreadable: keep the status
            detail = ""
        raise ApiError(_server_message(detail) if detail else str(e.reason), e.code, detail, len(payload)) from None
    except (urllib.error.URLError, TimeoutError, ConnectionError) as e:   # no answer from the server
        why = getattr(e, "reason", None) or e
        silent = f" (nothing received for timeout_s {oc['timeout_s']}s)" if isinstance(why, TimeoutError) else ""
        raise ApiError(f"{base}/chat/completions unreachable: {type(why).__name__}: {why}{silent}",
                       request_bytes=len(payload)) from None
    if data is None:
        return text, finish, usage, {"_reasoning": reasoning, "model": model, "base_url": base,
                                     "seed": gen["seed"], "extra_body": oc.get("extra_body", {}),
                                     "auth": bool(key), "streamed": True}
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
