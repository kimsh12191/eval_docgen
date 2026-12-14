"""Stage instructions for the M3 pipeline, filled from templates/*.md.

PROMPT_VERSION is derived from the template contents, so editing a template changes
the version recorded in every result.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

DIR = Path(__file__).resolve().parent / "templates"
NAMES = ("page", "locate", "backcheck")
_TEMPLATES = {n: (DIR / f"{n}.md").read_text(encoding="utf-8") for n in NAMES}
PROMPT_VERSION = "m3p-" + hashlib.sha256(
    "".join(_TEMPLATES[n] for n in NAMES).encode("utf-8")).hexdigest()[:10]


def _fill(name: str, **values) -> str:
    text = _TEMPLATES[name]
    for key, value in values.items():
        text = text.replace("{{" + key + "}}", str(value))
    if "{{" in text:
        raise ValueError(f"unfilled placeholder in {name}: {text[text.index('{{'):][:40]}")
    return text


def page(n: int, n_pages: int) -> str:
    """Source page: the reader decides the blocks."""
    return _fill("page", PAGE=n, N_PAGES=n_pages)


def locate(n: int, n_pages: int, blocks: list[dict]) -> str:
    """Generated page: find the source blocks (ids, roles, evidence; never their positions)."""
    lines = "\n".join(json.dumps({"id": b["id"], "role": b["role"], "evidence": b["evidence"]},
                                 ensure_ascii=False, separators=(",", ":")) for b in blocks) or "(none)"
    return _fill("locate", PAGE=n, N_PAGES=n_pages, BLOCKS=lines)


def backcheck(n: int, n_pages: int, blocks: list[dict]) -> str:
    """Source page: are the generated-only blocks (ids, roles, evidence; never their positions) here?"""
    lines = "\n".join(json.dumps({"id": b["id"], "role": b["role"], "evidence": b["evidence"]},
                                 ensure_ascii=False, separators=(",", ":")) for b in blocks) or "(none)"
    return _fill("backcheck", PAGE=n, N_PAGES=n_pages, BLOCKS=lines)
