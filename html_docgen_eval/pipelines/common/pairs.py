"""Turn the two input folders into a list of (source, generated) pairs.

  --src-dir S --gen-dir G

Each entry of a folder is one document: a single file, or a sub-folder whose
files are the pages in name order. A generated document is paired with the
source document of the same name (S/doc001.png <-> G/doc001.html,
S/doc002/ <-> G/doc002/). Every generated document needs a source and every
source a generated document; otherwise the run stops before measuring.

Sources are PNG/JPEG/WebP images. Generated documents are images or HTML; when
a generated document has both, the images are used (they are what was
actually rendered) and HTML is rendered only when there is no image.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

IMAGE_EXT = {".png", ".jpg", ".jpeg", ".webp"}
HTML_EXT = {".html", ".htm"}


@dataclass(frozen=True)
class Pair:
    pair_id: str
    src: tuple[str, ...]   # absolute paths in page order
    gen: tuple[str, ...]   # absolute paths in page order (images, or HTML to render)


def _abs(paths) -> tuple[str, ...]:
    return tuple(str(Path(p).resolve()) for p in paths)


def _pages(files: list[Path], allow_html: bool) -> tuple[str, ...]:
    images = sorted(p for p in files if p.suffix.lower() in IMAGE_EXT)
    if images or not allow_html:
        return _abs(images)
    return _abs(sorted(p for p in files if p.suffix.lower() in HTML_EXT))


def _documents(folder: Path, allow_html: bool) -> dict[str, tuple[str, ...]]:
    folder = Path(folder)
    if not folder.is_dir():
        raise ValueError(f"not a folder: {folder}")
    single: dict[str, list[Path]] = {}
    docs = {}
    for entry in sorted(folder.iterdir()):
        if entry.is_dir():
            pages = _pages([p for p in entry.iterdir() if p.is_file()], allow_html)
            if pages:
                docs[entry.name] = pages
        elif entry.is_file():
            single.setdefault(entry.stem, []).append(entry)   # doc001.png + doc001.html
    for name, files in single.items():
        pages = _pages(files, allow_html)
        if pages:
            if name in docs:
                raise ValueError(f"{folder}: '{name}' is both a file and a folder")
            docs[name] = pages
    return docs


def from_dirs(src_dir: Path, gen_dir: Path) -> list[Pair]:
    sources = _documents(src_dir, allow_html=False)
    gens = _documents(gen_dir, allow_html=True)
    no_src = sorted(set(gens) - set(sources))
    no_gen = sorted(set(sources) - set(gens))
    if no_src or no_gen:
        raise ValueError("source and generated names must match one to one: "
                         f"no source for {no_src[:10]}, no generated document for {no_gen[:10]}")
    return [Pair(name, sources[name], gens[name]) for name in sorted(gens)]


def select(pairs: list[Pair], ids: list[str]) -> list[Pair]:
    if not ids:
        return pairs
    known = {p.pair_id for p in pairs}
    unknown = sorted(set(ids) - known)
    if unknown:
        raise ValueError(f"unknown document names: {unknown[:10]}")
    keep = set(ids)
    return [p for p in pairs if p.pair_id in keep]


def read_ids(path: Path) -> list[str]:
    return [l.strip() for l in Path(path).read_text(encoding="utf-8").splitlines()
            if l.strip() and not l.lstrip().startswith("#")]
