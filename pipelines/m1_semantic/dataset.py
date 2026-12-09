"""A set of (source, candidate) image pairs, optionally with ground truth.

One pair given on the command line and a whole validation dataset are the
same object here, so running and validating share one code path.

Dataset folder layout (paths inside pairs.jsonl are relative to the folder):
    pairs.jsonl                 {"pair_id", "src": [png...], "cand": [png...]} per line   (required)
    sha256.json                 {relative png path: sha256}                              (optional)
    ground_truth/expected.jsonl {"pair_id", "expected": {...}} per line                   (optional)
    subsets/<name>.txt          one pair_id per line, '#' comments                       (optional)
    comparison.html             viewer; the report links pairs as comparison.html#<pair_id> (optional)
The pipeline never reads ground_truth/; only scoring does.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Pair:
    pair_id: str
    src: tuple[str, ...]   # absolute paths, page order
    cand: tuple[str, ...]


class Dataset:
    def __init__(self, name: str, pairs: list[Pair], root: Path | None = None):
        ids = [p.pair_id for p in pairs]
        if len(ids) != len(set(ids)):
            raise ValueError("duplicate pair_id")
        self.name, self.pairs, self.root = name, pairs, root

    # ---------------------------------------------------------------- build
    @classmethod
    def load(cls, root: Path) -> "Dataset":
        root = Path(root).resolve()
        pairs = []
        for line in (root / "pairs.jsonl").read_text(encoding="utf-8").splitlines():
            if line.strip():
                d = json.loads(line)
                pairs.append(Pair(d["pair_id"], tuple(str(root / p) for p in d["src"]),
                                  tuple(str(root / p) for p in d["cand"])))
        return cls(root.name, pairs, root)

    @classmethod
    def single(cls, src: list[str], cand: list[str], pair_id: str = "pair") -> "Dataset":
        return cls("adhoc", [Pair(pair_id, tuple(str(Path(p).resolve()) for p in src),
                                  tuple(str(Path(p).resolve()) for p in cand))])

    # ---------------------------------------------------------------- select
    def subset_names(self) -> list[str]:
        d = self.root / "subsets" if self.root else None
        return sorted(p.stem for p in d.glob("*.txt")) if d and d.is_dir() else []

    def select(self, ids: list[str] | None = None, subset: str | None = None) -> "Dataset":
        wanted = list(ids or [])
        if subset:
            path = (self.root / "subsets" / f"{subset}.txt") if self.root else None
            if not path or not path.is_file():
                raise ValueError(f"unknown subset {subset!r}; available: {self.subset_names()}")
            wanted += [l.strip() for l in path.read_text(encoding="utf-8").splitlines()
                       if l.strip() and not l.lstrip().startswith("#")]
        if not wanted:
            return self
        known = {p.pair_id for p in self.pairs}
        unknown = sorted(set(wanted) - known)
        if unknown:
            raise ValueError(f"unknown pair IDs: {unknown[:10]}")
        keep = set(wanted)
        return Dataset(self.name, [p for p in self.pairs if p.pair_id in keep], self.root)

    # ---------------------------------------------------------------- files
    def check(self) -> str:
        """Verify that every image exists and, if sha256.json exists, matches it."""
        paths = {p for pair in self.pairs for p in pair.src + pair.cand}
        missing = sorted(p for p in paths if not Path(p).is_file())
        if missing:
            raise FileNotFoundError(f"{len(missing)} image(s) missing, e.g. {missing[0]}")
        sha = self.root / "sha256.json" if self.root else None
        if sha and sha.is_file():
            hashes = {str(self.root / k): v for k, v in json.loads(sha.read_text(encoding="utf-8")).items()}
            for p in paths:
                if p not in hashes:
                    raise ValueError(f"no checksum for {p}")
                if hashlib.sha256(Path(p).read_bytes()).hexdigest() != hashes[p]:
                    raise ValueError(f"checksum mismatch: {p}")
            return f"OK: {len(self.pairs)} pairs, {len(paths)} images, checksums match"
        return f"OK: {len(self.pairs)} pairs, {len(paths)} images (no sha256.json)"

    def truth(self) -> dict | None:
        path = self.root / "ground_truth" / "expected.jsonl" if self.root else None
        if not path or not path.is_file():
            return None
        rows = [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]
        return {r["pair_id"]: r for r in rows}

    def viewer(self) -> Path | None:
        path = self.root / "comparison.html" if self.root else None
        return path if path and path.is_file() else None
