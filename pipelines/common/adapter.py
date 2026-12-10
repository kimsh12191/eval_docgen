"""VLM adapter. Every model call in the pipeline goes through `call()`.

Backends:
  anthropic_api      ANTHROPIC_API_KEY present; uses the anthropic SDK.
                     Model: DOCGEN_ANTHROPIC_MODEL.
  openai_compatible  vLLM (e.g. internal DeepSeek V4.1 Flash). Set
                     DOCGEN_VLLM_BASE_URL (…/v1) and DOCGEN_VLLM_MODEL.
Older M1_* names (M1_VLLM_BASE_URL, M1_VLLM_MODEL, M1_ANTHROPIC_MODEL) still work.
  subagent_relay     No key (this experiment). Writes request.md and raises
                     PendingCall; an orchestrator hands the request file to one
                     fresh Sonnet subagent which writes response.txt verbatim.
The backend name and controllable parameters are written to call_meta.json.
"""
from __future__ import annotations

import base64
import json
import os
from pathlib import Path


def env(name: str, default: str | None = None) -> str | None:
    """DOCGEN_<name>, falling back to the older M1_<name>."""
    return os.environ.get(f"DOCGEN_{name}") or os.environ.get(f"M1_{name}") or default


def require_env(name: str) -> str:
    value = env(name)
    if not value:
        raise RuntimeError(f"set DOCGEN_{name}")
    return value


class PendingCall(Exception):
    def __init__(self, request_path: Path):
        super().__init__(str(request_path))
        self.request_path = request_path


def _meta(call_dir: Path, backend: str, **kw):
    (call_dir / "call_meta.json").write_text(
        json.dumps({"backend": backend, **kw}, ensure_ascii=False, indent=2), encoding="utf-8")


def call(prompt: str, images: list[str], call_dir: Path, backend: str) -> str:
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
        model = env("ANTHROPIC_MODEL", "claude-sonnet-5-5")
        content = [{"type": "image", "source": {"type": "base64", "media_type": "image/png",
                    "data": base64.b64encode(Path(p).read_bytes()).decode()}} for p in images]
        content.append({"type": "text", "text": prompt})
        msg = anthropic.Anthropic().messages.create(
            model=model, max_tokens=16000, temperature=0,
            messages=[{"role": "user", "content": content}])
        text = "".join(b.text for b in msg.content if b.type == "text")
        _meta(call_dir, backend, model=model, temperature=0, seed="not supported", max_tokens=16000)
    elif backend == "openai_compatible":
        import urllib.request
        base, model = require_env("VLLM_BASE_URL").rstrip("/"), require_env("VLLM_MODEL")
        content = [{"type": "text", "text": prompt}] + [
            {"type": "image_url", "image_url": {"url": "data:image/png;base64,"
             + base64.b64encode(Path(p).read_bytes()).decode()}} for p in images]
        body = {"model": model, "messages": [{"role": "user", "content": content}],
                "temperature": 0, "seed": 0, "max_tokens": 16000}
        rq = urllib.request.Request(base + "/chat/completions", json.dumps(body).encode(),
                                    {"Content-Type": "application/json"})
        with urllib.request.urlopen(rq, timeout=600) as r:
            text = json.load(r)["choices"][0]["message"]["content"]
        _meta(call_dir, backend, model=model, temperature=0, seed=0, max_tokens=16000)
    else:
        raise ValueError(backend)
    resp.write_text(text, encoding="utf-8")
    return text


def parse_json(text: str) -> dict:
    t = text.strip()
    if t.startswith("```"):
        t = t.split("\n", 1)[1].rsplit("```", 1)[0]
    s, e = t.find("{"), t.rfind("}")
    return json.loads(t[s:e + 1])
