"""Stage instructions for the M2 pipeline, filled from the templates in templates/*.md.

PROMPT_VERSION is derived from the template contents, so editing any template
changes the version recorded in every result.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

DIR = Path(__file__).resolve().parent / "templates"
NAMES = ("layout", "region", "pair_regions", "align_region", "verify")
_TEMPLATES = {n: (DIR / f"{n}.md").read_text(encoding="utf-8") for n in NAMES}
PROMPT_VERSION = "m2p-" + hashlib.sha256(
    "".join(_TEMPLATES[n] for n in NAMES).encode("utf-8")).hexdigest()[:10]


def _fill(name: str, **values) -> str:
    text = _TEMPLATES[name]
    for key, value in values.items():
        text = text.replace("{{" + key + "}}", str(value))
    if "{{" in text:
        raise ValueError(f"unfilled placeholder in {name}: {text[text.index('{{'):][:40]}")
    return text


def _compact(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"))


def layout() -> str:
    return _fill("layout")


def region(role: str, kind: str) -> str:
    return _fill("region", ROLE=role or "(no role given)", KIND=kind)


def _region_lines(layout_read: dict, reads: dict) -> str:
    """One line per region: id, page, kind, role, bbox, label texts and grid shape."""
    lines = []
    for r in layout_read.get("regions", []):
        read = reads.get(r["id"]) or {}
        grid = read.get("grid") or {}
        shape = (f"{len(grid['grid'])}x{len(grid['grid'][0])} grid" if grid.get("kind") == "grid"
                 else grid.get("kind", "not read"))
        lines.append(_compact({"id": r["id"], "page": r["page"], "kind": r["kind"], "role": r.get("role", ""),
                               "bbox": r["bbox"], "labels": [l["text"] for l in read.get("labels", [])],
                               "structure": shape}))
    return "\n".join(lines) or "(none)"


def pair_regions(src_layout: dict, src_reads: dict, gen_layout: dict, gen_reads: dict) -> str:
    """Text only: the regions of both documents with roles, labels and grid shapes (no images)."""
    return _fill("pair_regions",
                 SRC_REGIONS=_region_lines(src_layout, src_reads),
                 GEN_REGIONS=_region_lines(gen_layout, gen_reads))


def _read_view(read: dict) -> str:
    grid = read.get("grid") or {}
    view = {"frame": read.get("frame"), "labels": read.get("labels", []), "grid": grid}
    return _compact(view)


def align_region(role: str, src_read: dict, gen_read: dict) -> str:
    return _fill("align_region", ROLE=role or "(no role given)",
                 SRC_READ=_read_view(src_read), GEN_READ=_read_view(gen_read))


def verify(images: list[str], statements: list[tuple[str, str]]) -> str:
    """images: one line per image in the order they are sent; statements: (qid, text)."""
    return _fill("verify", IMAGES="\n".join(f"- image {i}: {d}" for i, d in enumerate(images, 1)),
                 STATEMENTS="\n".join(f"- {q}: {t}" for q, t in statements))
