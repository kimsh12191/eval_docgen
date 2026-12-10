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
The backend name and controllable parameters are written to call_meta.json.
"""
from __future__ import annotations

import base64
import json
import os
import re
from pathlib import Path

from .config import ensure, env, require_env  # noqa: F401 - env helpers re-exported


class PendingCall(Exception):
    def __init__(self, request_path: Path):
        super().__init__(str(request_path))
        self.request_path = request_path


def _meta(call_dir: Path, backend: str, **kw):
    (call_dir / "call_meta.json").write_text(
        json.dumps({"backend": backend, **kw}, ensure_ascii=False, indent=2), encoding="utf-8")


def call(prompt: str, images: list[str], call_dir: Path, cfg) -> str:
    """cfg: the pipeline config (or, for older callers, a backend name)."""
    cfg = ensure(cfg)
    backend, gen = cfg["backend"], cfg["generation"]
    call_dir.mkdir(parents=True, exist_ok=True)
    resp = call_dir / "response.txt"
    if resp.exists():
        return resp.read_text(encoding="utf-8")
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
    if backend == "anthropic_api":
        import anthropic
        model = cfg["anthropic_api"]["model"]
        content = [{"type": "image", "source": {"type": "base64", "media_type": "image/png",
                    "data": base64.b64encode(Path(p).read_bytes()).decode()}} for p in images]
        content.append({"type": "text", "text": prompt})
        msg = anthropic.Anthropic().messages.create(
            model=model, max_tokens=gen["max_tokens"], temperature=gen["temperature"],
            messages=[{"role": "user", "content": content}])
        text = "".join(b.text for b in msg.content if b.type == "text")
        _meta(call_dir, backend, model=model, temperature=gen["temperature"], seed="not supported",
              max_tokens=gen["max_tokens"])
    elif backend == "openai_compatible":
        import urllib.request
        oc = cfg["openai_compatible"]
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
        headers = {"Content-Type": "application/json"}
        key = os.environ.get(oc["api_key_env"]) if oc.get("api_key_env") else None
        if key:
            headers["Authorization"] = f"Bearer {key}"
        rq = urllib.request.Request(base + "/chat/completions", json.dumps(body).encode(), headers)
        with urllib.request.urlopen(rq, timeout=oc["timeout_s"]) as r:
            text = json.load(r)["choices"][0]["message"]["content"]
        _meta(call_dir, backend, model=model, base_url=base, temperature=gen["temperature"],
              seed=gen["seed"], max_tokens=gen["max_tokens"], extra_body=oc.get("extra_body", {}),
              auth=bool(key))
    else:
        raise ValueError(backend)
    resp.write_text(text, encoding="utf-8")
    return text


def parse_json(text: str) -> dict:
    """The JSON object in a model answer; reasoning blocks (<think>...</think>) are dropped first."""
    t = re.sub(r"<think>.*?</think>", "", text, flags=re.S).strip()
    if t.startswith("```"):
        t = t.split("\n", 1)[1].rsplit("```", 1)[0]
    s, e = t.find("{"), t.rfind("}")
    return json.loads(t[s:e + 1])
