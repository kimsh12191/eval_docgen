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


# --- settings (pipelines/config.json) --------------------------------------------------------
from pipelines.common import config as C  # noqa: E402


def _clear_env(monkeypatch):
    for name in C.ENV_KEYS:
        monkeypatch.delenv(f"DOCGEN_{name}", raising=False)
        monkeypatch.delenv(f"M1_{name}", raising=False)


def test_config_file_overrides_only_its_keys(tmp_path, monkeypatch):
    _clear_env(monkeypatch)
    f = tmp_path / "internal.json"
    f.write_text('{"backend": "openai_compatible", "openai_compatible": {"model": "deepseek"}}', encoding="utf-8")
    cfg = C.load(f)
    assert cfg["backend"] == "openai_compatible" and cfg["openai_compatible"]["model"] == "deepseek"
    assert cfg["openai_compatible"]["timeout_s"] == 600 and cfg["generation"]["temperature"] == 0


def test_config_rejects_unknown_keys_and_backends(tmp_path, monkeypatch):
    _clear_env(monkeypatch)
    f = tmp_path / "bad.json"
    f.write_text('{"generation": {"temprature": 0}}', encoding="utf-8")
    with pytest.raises(ValueError, match="generation.temprature"):
        C.load(f)
    with pytest.raises(ValueError):
        C.load(backend="gpt")


def test_precedence_command_line_then_env_then_file(tmp_path, monkeypatch):
    _clear_env(monkeypatch)
    f = tmp_path / "c.json"
    f.write_text('{"backend": "anthropic_api", "openai_compatible": {"model": "from_file"}}', encoding="utf-8")
    monkeypatch.setenv("DOCGEN_VLLM_MODEL", "from_env")
    cfg = C.load(f, backend="openai_compatible")
    assert cfg["backend"] == "openai_compatible" and cfg["openai_compatible"]["model"] == "from_env"


def test_resume_refuses_result_affecting_changes(tmp_path, monkeypatch):
    _clear_env(monkeypatch)
    cfg = C.load()
    C.record(tmp_path, cfg)
    slower = C.load()
    slower["openai_compatible"]["timeout_s"] = 1200          # cannot change a result: allowed
    C.record(tmp_path, slower)
    warmer = C.load()
    warmer["generation"]["temperature"] = 0.7                # can change a result: refused
    with pytest.raises(ValueError, match="different settings"):
        C.record(tmp_path, warmer)


def test_openai_call_uses_config_and_bearer_key(tmp_path, monkeypatch):
    import io
    import json
    import urllib.request
    _clear_env(monkeypatch)
    cfg = C.load(backend="openai_compatible")
    cfg["openai_compatible"].update(base_url="http://vllm/v1", model="ds")
    cfg["generation"]["max_tokens"] = 123
    monkeypatch.setenv("DOCGEN_VLLM_API_KEY", "secret")
    sent = {}

    def fake_urlopen(rq, timeout):
        sent.update(url=rq.full_url, body=json.loads(rq.data), auth=rq.get_header("Authorization"),
                    timeout=timeout)
        return io.BytesIO(json.dumps({"choices": [{"message": {"content": '{"ok": 1}'}}]}).encode())

    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)
    img = _file(tmp_path / "p.png")
    assert adapter.call("hi", [str(img)], tmp_path / "call", cfg) == '{"ok": 1}'
    assert sent["url"] == "http://vllm/v1/chat/completions" and sent["auth"] == "Bearer secret"
    assert sent["body"]["model"] == "ds" and sent["body"]["max_tokens"] == 123 and sent["timeout"] == 600
    meta = json.loads((tmp_path / "call" / "call_meta.json").read_text(encoding="utf-8"))
    assert "secret" not in json.dumps(meta) and meta["auth"] is True


def test_extra_body_is_sent_and_reasoning_is_dropped(tmp_path, monkeypatch):
    import io
    import json
    import urllib.request
    _clear_env(monkeypatch)
    f = tmp_path / "c.json"
    f.write_text('{"backend": "openai_compatible", "openai_compatible": {"base_url": "http://v/v1", '
                 '"model": "ds", "extra_body": {"reasoning_effort": "xhigh"}}}', encoding="utf-8")
    cfg = C.load(f)
    sent = {}

    def fake_urlopen(rq, timeout):
        sent.update(json.loads(rq.data))
        answer = '<think>try {"wrong": 1}</think>{"right": 2}'
        return io.BytesIO(json.dumps({"choices": [{"message": {"content": answer}}]}).encode())

    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)
    text = adapter.call("hi", [str(_file(tmp_path / "p.png"))], tmp_path / "call", cfg)
    assert sent["reasoning_effort"] == "xhigh"
    assert adapter.parse_json(text) == {"right": 2}
