"""Shared pipeline parts: input folders and adapter settings (no model calls)."""
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))
from pipelines.common import adapter  # noqa: E402
from pipelines.common import pairs as P  # noqa: E402

PNG_MAGIC = bytes([0x89]) + b"PNG" + bytes([0x0D, 0x0A, 0x1A, 0x0A])


def _file(path: Path, data: bytes = PNG_MAGIC):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return path


def test_same_name_pairs_files_and_folders(tmp_path):
    s1 = _file(tmp_path / "src" / "doc1" / "p01.png")
    s2 = _file(tmp_path / "src" / "doc1" / "p02.png")
    s3 = _file(tmp_path / "src" / "doc2.png")
    g1 = _file(tmp_path / "gen" / "doc1.png")
    g2 = _file(tmp_path / "gen" / "doc2" / "p01.png")
    pairs = P.from_dirs(tmp_path / "src", tmp_path / "gen")
    assert [(p.pair_id, p.src, p.gen) for p in pairs] == [
        ("doc1", (str(s1.resolve()), str(s2.resolve())), (str(g1.resolve()),)),
        ("doc2", (str(s3.resolve()),), (str(g2.resolve()),))]


def test_generated_image_wins_over_html(tmp_path):
    _file(tmp_path / "src" / "a.png")
    _file(tmp_path / "src" / "b.png")
    _file(tmp_path / "src" / "c.png")
    png = _file(tmp_path / "gen" / "a.png")
    _file(tmp_path / "gen" / "a.html", b"<html></html>")
    html = _file(tmp_path / "gen" / "b.html", b"<html></html>")
    page = _file(tmp_path / "gen" / "c" / "p01.png")
    _file(tmp_path / "gen" / "c" / "index.html", b"<html></html>")
    got = {p.pair_id: p.gen for p in P.from_dirs(tmp_path / "src", tmp_path / "gen")}
    assert got == {"a": (str(png.resolve()),), "b": (str(html.resolve()),),
                   "c": (str(page.resolve()),)}


def test_names_must_match_one_to_one(tmp_path):
    _file(tmp_path / "src" / "F01.png")
    _file(tmp_path / "gen" / "F02.png")
    with pytest.raises(ValueError) as e:
        P.from_dirs(tmp_path / "src", tmp_path / "gen")
    assert "F01" in str(e.value) and "F02" in str(e.value)


def test_env_prefers_docgen_names_and_keeps_m1_names(monkeypatch):
    monkeypatch.delenv("DOCGEN_VLLM_MODEL", raising=False)
    monkeypatch.setenv("M1_VLLM_MODEL", "old")
    assert adapter.env("VLLM_MODEL") == "old"
    monkeypatch.setenv("DOCGEN_VLLM_MODEL", "new")
    assert adapter.env("VLLM_MODEL") == "new"
    monkeypatch.delenv("DOCGEN_VLLM_MODEL")
    monkeypatch.delenv("M1_VLLM_MODEL")
    with pytest.raises(RuntimeError):
        adapter.require_env("VLLM_MODEL")
