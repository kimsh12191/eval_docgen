"""Stage instructions for the M3 pipeline, filled from templates/*.md.

PROMPT_VERSION is derived from the template contents, so editing a template changes
the version recorded in every result.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

DIR = Path(__file__).resolve().parent / "templates"
NAMES = ("page", "correspond")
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
    return _fill("page", PAGE=n, N_PAGES=n_pages)


def _lines(regions: list[dict]) -> str:
    """One line per region: id, page, role, evidence, parent. No bbox (correspondence ignores geometry)."""
    return "\n".join(json.dumps({"id": r["id"], "page": r["page"], "role": r["role"], "evidence": r["evidence"],
                                 "parent": r["parent"]}, ensure_ascii=False, separators=(",", ":"))
                     for r in regions) or "(none)"


def correspond(src_regions: list[dict], gen_regions: list[dict]) -> str:
    return _fill("correspond", SRC_REGIONS=_lines(src_regions), GEN_REGIONS=_lines(gen_regions))
