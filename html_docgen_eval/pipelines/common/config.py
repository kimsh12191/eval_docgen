"""Pipeline settings: pipelines/config.json, optionally overlaid by --config FILE.

Precedence (highest first): command line (--backend), environment variables,
the --config file, pipelines/config.json. A --config file needs only the keys
it changes. Secrets never go in a config file: openai_compatible.api_key_env
names the environment variable that holds the key.

Environment variables (DOCGEN_<name>, or the older M1_<name>):
  VLLM_BASE_URL, VLLM_MODEL   -> openai_compatible.base_url / .model
  ANTHROPIC_MODEL             -> anthropic_api.model
  CHROMIUM_PATH               -> render.chromium_path
"""
from __future__ import annotations

import copy
import json
import os
from pathlib import Path

DEFAULT_PATH = Path(__file__).resolve().parents[1] / "config.json"
BACKENDS = ("subagent_relay", "anthropic_api", "openai_compatible")
ENV_KEYS = {"VLLM_BASE_URL": ("openai_compatible", "base_url"),
            "VLLM_MODEL": ("openai_compatible", "model"),
            "ANTHROPIC_MODEL": ("anthropic_api", "model"),
            "CHROMIUM_PATH": ("render", "chromium_path")}
# Objects taken as given from a --config file (their keys are not checked against config.json).
FREE_FORM = {"extra_body", "recovery"}
# generation.recovery: what to change before asking a failed call again, per cause (adapter.py).
RECOVERY_CAUSES = ("repeating", "thinking_too_long", "answer_too_long", "bad_format", "no_response")
RECOVERY_KEYS = {"temperature", "max_tokens_factor", "extra_body", "wait_s"}
# Settings that cannot change a result; a resumed run may differ in these.
NOT_RESULT_AFFECTING = {("openai_compatible", "timeout_s"), ("openai_compatible", "api_key_env"),
                        ("render", "chromium_path"), ("run", "max_concurrent_requests"),
                        ("run", "concurrency")}   # the old name, still in run folders recorded before the rename
# Settings renamed: (section, old key) -> new key. A --config file may still use the old name.
RENAMED = {("run", "concurrency"): "max_concurrent_requests"}
# Settings added after runs were made, with the value that behaves as before they existed: a run
# recorded without one is taken to have had that value, so it can be resumed while the setting is left so.
ADDED_LATER = {("openai_compatible", "max_thinking_tokens"): 0}


def env(name: str, default: str | None = None) -> str | None:
    """DOCGEN_<name>, falling back to the older M1_<name>."""
    return os.environ.get(f"DOCGEN_{name}") or os.environ.get(f"M1_{name}") or default


def require_env(name: str) -> str:
    value = env(name)
    if not value:
        raise RuntimeError(f"set DOCGEN_{name}")
    return value


def _merge(base: dict, over: dict, where: str = "") -> None:
    for k, v in over.items():
        if k not in base:
            raise ValueError(f"unknown config key: {where}{k}")
        if isinstance(base[k], dict) and k in FREE_FORM:
            if not isinstance(v, dict):
                raise ValueError(f"config key {where}{k} must be an object")
            base[k] = dict(v)              # free-form request parameters: taken as given
        elif isinstance(base[k], dict):
            if not isinstance(v, dict):
                raise ValueError(f"config key {where}{k} must be an object")
            _merge(base[k], v, f"{where}{k}.")
        else:
            base[k] = v


def _rename_old_keys(over: dict, source: str) -> None:
    """Move settings written under an old name to their new name (in place)."""
    from .progress import say
    for (section, old), new in RENAMED.items():
        part = over.get(section)
        if not isinstance(part, dict) or old not in part:
            continue
        if new in part:
            raise ValueError(f"{source}: {section}.{old} is the old name of {section}.{new}; keep only {section}.{new}")
        part[new] = part.pop(old)
        say(f"{source}: {section}.{old} is now called {section}.{new}; read as {section}.{new} = {part[new]}")


def load(path: Path | None = None, backend: str | None = None) -> dict:
    cfg = json.loads(DEFAULT_PATH.read_text(encoding="utf-8"))
    if path:
        over = json.loads(Path(path).read_text(encoding="utf-8"))
        _rename_old_keys(over, str(path))
        _merge(cfg, over)
    for name, (section, key) in ENV_KEYS.items():
        value = env(name)
        if value:
            cfg[section][key] = value
    if backend:
        cfg["backend"] = backend
    if cfg["backend"] not in BACKENDS:
        raise ValueError(f"backend must be one of {BACKENDS}, got {cfg['backend']!r}")
    check_recovery(cfg["generation"].get("recovery"))
    return cfg


def check_recovery(rec) -> None:
    """generation.recovery: {"tries": n, <cause>: {<change>: value} or null}."""
    if rec is None:
        return
    if not isinstance(rec, dict):
        raise ValueError("generation.recovery must be an object")
    for k, v in rec.items():
        if k == "tries":
            if not isinstance(v, int) or v < 0:
                raise ValueError("generation.recovery.tries must be a whole number >= 0")
        elif k not in RECOVERY_CAUSES:
            raise ValueError(f"unknown config key: generation.recovery.{k} (causes: {', '.join(RECOVERY_CAUSES)})")
        elif v is not None:
            if not isinstance(v, dict) or set(v) - RECOVERY_KEYS:
                raise ValueError(f"generation.recovery.{k} must be null or an object with keys from "
                                 f"{sorted(RECOVERY_KEYS)}")
            if "extra_body" in v and not isinstance(v["extra_body"], dict):
                raise ValueError(f"generation.recovery.{k}.extra_body must be an object")


def ensure(cfg_or_backend) -> dict:
    """Accept a loaded config, or a backend name (older callers), and return a config."""
    return cfg_or_backend if isinstance(cfg_or_backend, dict) else load(backend=cfg_or_backend)


def result_affecting(cfg: dict) -> dict:
    out = copy.deepcopy(cfg)
    for section, key in NOT_RESULT_AFFECTING:
        out.get(section, {}).pop(key, None)
        if out.get(section) == {}:
            del out[section]
    return out


def record(out: Path, cfg: dict) -> None:
    """Write <out>/config.json; refuse to resume a run whose results came from other settings."""
    path = Path(out) / "config.json"
    if path.exists():
        saved = json.loads(path.read_text(encoding="utf-8"))
        for (section, key), before in ADDED_LATER.items():
            if isinstance(saved.get(section), dict):
                saved[section].setdefault(key, before)
        if result_affecting(saved) != result_affecting(cfg):
            raise ValueError(f"{out} was run with different settings ({path}); use a fresh --out")
    path.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
