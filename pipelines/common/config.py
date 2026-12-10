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
FREE_FORM = {"extra_body", "effort"}
# Settings that cannot change a result; a resumed run may differ in these.
NOT_RESULT_AFFECTING = {("openai_compatible", "timeout_s"), ("openai_compatible", "api_key_env"),
                        ("render", "chromium_path"), ("run", "concurrency")}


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


def load(path: Path | None = None, backend: str | None = None) -> dict:
    cfg = json.loads(DEFAULT_PATH.read_text(encoding="utf-8"))
    if path:
        _merge(cfg, json.loads(Path(path).read_text(encoding="utf-8")))
    for name, (section, key) in ENV_KEYS.items():
        value = env(name)
        if value:
            cfg[section][key] = value
    if backend:
        cfg["backend"] = backend
    if cfg["backend"] not in BACKENDS:
        raise ValueError(f"backend must be one of {BACKENDS}, got {cfg['backend']!r}")
    return cfg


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
        if result_affecting(saved) != result_affecting(cfg):
            raise ValueError(f"{out} was run with different settings ({path}); use a fresh --out")
    path.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
