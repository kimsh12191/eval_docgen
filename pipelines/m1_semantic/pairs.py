"""Turn any input into a list of (source, generated) pairs.

Every way of giving input ends up as list[Pair]; the runner and the report
never know where the pairs came from.

  one pair     --src a.png [a_p2.png] --cand b.png [b.html]
  folders      --src-dir S --cand-dir C
  pair list    --pairs pairs.jsonl     {"pair_id", "src": [...], "cand": [...]} per line,
                                       paths relative to the file

Folder matching (--src-dir / --cand-dir): each entry of a folder is one
document, either a single image/HTML file or a sub-folder whose files are the
pages in name order. A generated entry is paired with the source entry of the
same name, or of the name before "__" (so S/F01 pairs with C/F01, C/F01__v1,
C/F01__v2, ...).
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

PAGE_EXT = {".png", ".jpg", ".jpeg", ".webp", ".html", ".htm"}


@dataclass(frozen=True)
class Pair:
    pair_id: str
    src: tuple[str, ...]   # absolute paths in page order (images, or HTML to render)
    cand: tuple[str, ...]


def _abs(paths) -> tuple[str, ...]:
    return tuple(str(Path(p).resolve()) for p in paths)


def single(src: list[str], cand: list[str], pair_id: str = "pair") -> list[Pair]:
    return [Pair(pair_id, _abs(src), _abs(cand))]


def from_jsonl(path: Path) -> list[Pair]:
    path = Path(path).resolve()
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            d = json.loads(line)
            out.append(Pair(d["pair_id"], _abs(path.parent / p for p in d["src"]),
                            _abs(path.parent / p for p in d["cand"])))
    return _unique(out)


def _documents(folder: Path) -> dict[str, tuple[str, ...]]:
    docs = {}
    for entry in sorted(Path(folder).iterdir()):
        if entry.is_dir():
            pages = sorted(p for p in entry.iterdir() if p.suffix.lower() in PAGE_EXT)
            if pages:
                docs[entry.name] = _abs(pages)
        elif entry.suffix.lower() in PAGE_EXT:
            docs[entry.stem] = _abs([entry])
    return docs


def from_dirs(src_dir: Path, cand_dir: Path) -> list[Pair]:
    sources, cands = _documents(src_dir), _documents(cand_dir)
    out, orphans = [], []
    for name, pages in cands.items():
        key = name if name in sources else name.split("__", 1)[0]
        if key in sources:
            out.append(Pair(name, sources[key], pages))
        else:
            orphans.append(name)
    if orphans:
        raise ValueError(f"no source document for: {orphans[:10]}")
    return _unique(out)


def select(pairs: list[Pair], ids: list[str]) -> list[Pair]:
    if not ids:
        return pairs
    known = {p.pair_id for p in pairs}
    unknown = sorted(set(ids) - known)
    if unknown:
        raise ValueError(f"unknown pair IDs: {unknown[:10]}")
    keep = set(ids)
    return [p for p in pairs if p.pair_id in keep]


def read_ids(path: Path) -> list[str]:
    return [l.strip() for l in Path(path).read_text(encoding="utf-8").splitlines()
            if l.strip() and not l.lstrip().startswith("#")]


def _unique(pairs: list[Pair]) -> list[Pair]:
    ids = [p.pair_id for p in pairs]
    dup = {i for i in ids if ids.count(i) > 1}
    if dup:
        raise ValueError(f"duplicate pair_id: {sorted(dup)[:10]}")
    return pairs
