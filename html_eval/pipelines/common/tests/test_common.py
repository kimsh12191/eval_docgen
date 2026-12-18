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


def test_local_example_has_every_setting_of_config_json():
    """config.local.example.json is a full copy of config.json with the server fields to fill in."""
    import json

    def shape(x):
        return {k: shape(v) for k, v in x.items()} if isinstance(x, dict) else type(x).__name__

    base = json.loads((C.DEFAULT_PATH).read_text(encoding="utf-8"))
    example = json.loads((C.DEFAULT_PATH.parent / "config.local.example.json").read_text(encoding="utf-8"))
    assert shape(example) == shape(base)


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


def test_run_recorded_before_the_thinking_cap_resumes_only_without_a_cap(tmp_path, monkeypatch):
    import json
    _clear_env(monkeypatch)
    old = C.load()
    del old["openai_compatible"]["max_thinking_tokens"]          # written before the setting existed
    (tmp_path / "config.json").write_text(json.dumps(old), encoding="utf-8")
    C.record(tmp_path, C.load())                                   # cap 0 behaves as before: allowed
    (tmp_path / "config.json").write_text(json.dumps(old), encoding="utf-8")
    capped = C.load()
    capped["openai_compatible"]["max_thinking_tokens"] = 16000
    with pytest.raises(ValueError, match="different settings"):
        C.record(tmp_path, capped)


def test_old_name_concurrency_is_read_as_max_concurrent_requests(tmp_path, monkeypatch, capsys):
    import json
    _clear_env(monkeypatch)
    f = tmp_path / "old.json"
    f.write_text('{"run": {"concurrency": 3}}', encoding="utf-8")
    cfg = C.load(f)
    assert cfg["run"] == {"max_concurrent_requests": 3}
    assert "run.concurrency is now called run.max_concurrent_requests" in capsys.readouterr().out
    f.write_text('{"run": {"concurrency": 3, "max_concurrent_requests": 5}}', encoding="utf-8")
    with pytest.raises(ValueError, match="keep only run.max_concurrent_requests"):
        C.load(f)
    old = C.load()                                                 # a run folder recorded before the rename
    old["run"] = {"concurrency": 1}
    out = tmp_path / "run"
    out.mkdir()
    (out / "config.json").write_text(json.dumps(old), encoding="utf-8")
    C.record(out, cfg)                                             # resumes: the limit cannot change a result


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


def test_http_error_keeps_server_reason_and_request(tmp_path, monkeypatch, capsys):
    import io
    import json
    import urllib.error
    import urllib.request
    _clear_env(monkeypatch)
    cfg = C.load(backend="openai_compatible")
    cfg["openai_compatible"].update(base_url="http://vllm/v1", model="ds",
                                    extra_body={"chat_template_kwargs": {"enable_thinking": True}})
    body = json.dumps({"object": "error", "type": "BadRequestError", "code": 400,
                       "message": "This model's maximum context length is 65536 tokens."})

    def fake_urlopen(rq, timeout):
        raise urllib.error.HTTPError(rq.full_url, 400, "Bad Request", {}, io.BytesIO(body.encode()))

    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)
    call_dir = tmp_path / "P1" / "R_src_p1-R1"
    with pytest.raises(adapter.ApiError) as err:
        adapter.call("hi", [str(_file(tmp_path / "p.png"))], call_dir, cfg)
    e = err.value
    assert e.status == 400 and "maximum context length" in str(e) and "R_src_p1-R1" in str(e)
    printed = capsys.readouterr().out
    assert "ERROR HTTP 400" in printed and "maximum context length" in printed
    assert 'extra_body {"chat_template_kwargs": {"enable_thinking": true}}' in printed
    saved = (call_dir / "error.txt").read_text(encoding="utf-8")
    assert '"type": "BadRequestError"' in saved and "enable_thinking" in saved and "p.png" in saved
    rec = json.loads((tmp_path / "calls.jsonl").read_text(encoding="utf-8").splitlines()[-1])
    assert rec["event"] == "error" and rec["status"] == 400 and "maximum context length" in rec["error"]
    assert rec["request"]["extra_body"] == {"chat_template_kwargs": {"enable_thinking": True}}
    assert "reasoning_effort" not in rec["request"]


def test_unreachable_server_is_an_api_error(tmp_path, monkeypatch):
    import urllib.error
    import urllib.request
    _clear_env(monkeypatch)
    cfg = C.load(backend="openai_compatible")
    cfg["openai_compatible"].update(base_url="http://vllm/v1", model="ds")

    def fake_urlopen(rq, timeout):
        raise urllib.error.URLError(ConnectionRefusedError(111, "Connection refused"))

    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)
    with pytest.raises(adapter.ApiError, match="unreachable.*Connection refused"):
        adapter.call("hi", [], tmp_path / "P1" / "L_src_p1", cfg)
    assert (tmp_path / "P1" / "L_src_p1" / "error.txt").is_file()


def test_summary_sums_sub_score_defects():
    from pipelines.common.scoring import defect_score, summary
    s = summary({"A": 1, "B": 1})
    assert s["defects"] == 2 and abs(s["score"] - defect_score(2)) < 1e-12
    assert s["parts"]["A"] == {"defects": 1, "score": defect_score(1)}
    assert summary({"A": 0, "B": 0})["score"] == 1.0


def test_pixel_diff_boxes(tmp_path):
    from PIL import Image, ImageDraw
    from pipelines.common.htmlkit import pixel_diff_boxes
    a = Image.new("RGB", (400, 500), "white")
    a.save(tmp_path / "a.png")
    b = a.copy()
    ImageDraw.Draw(b).rectangle([40, 50, 120, 70], fill="black")
    b.save(tmp_path / "b.png")
    boxes = pixel_diff_boxes(str(tmp_path / "a.png"), str(tmp_path / "b.png"))
    assert len(boxes) == 1
    x0, y0, x1, y1 = boxes[0]
    assert x0 <= 100 and y0 <= 100 and x1 >= 300 and y1 >= 140          # 0-1000 of the page
    assert pixel_diff_boxes(str(tmp_path / "a.png"), str(tmp_path / "a.png")) == []
    Image.new("RGB", (400, 500), "black").save(tmp_path / "c.png")
    assert pixel_diff_boxes(str(tmp_path / "a.png"), str(tmp_path / "c.png")) is None   # differs everywhere
    Image.new("RGB", (300, 500), "white").save(tmp_path / "d.png")
    assert pixel_diff_boxes(str(tmp_path / "a.png"), str(tmp_path / "d.png")) is None   # other size


def test_page_overview(tmp_path):
    from PIL import Image
    from pipelines.common.htmlkit import page_overview, relpath
    Image.new("RGB", (400, 500), "white").save(tmp_path / "a.png")
    a = str(tmp_path / "a.png")
    rel = relpath(tmp_path)
    assert "결함 없음" in page_overview([a], [a], [], rel) and "<svg" not in page_overview([a], [a], [], rel)
    items = [{"num": 1, "kind": "defect", "sub": "A 위치", "text": "표 위치 바뀜", "src": [(1, [0, 0, 500, 500])],
              "gen": [(1, [500, 500, 1000, 1000])]},
             {"num": 2, "kind": "unjudged", "sub": "A 위치", "text": "위치 못 읽음", "src": [(1, [0, 600, 100, 700])],
              "gen": []},
             {"num": 3, "kind": "defect", "sub": "A 위치", "text": "추가 블록", "src": [], "gen": [(1, [0, 0, 10, 10])],
              "only": "gen"}]
    out = page_overview([a], [a], items, rel)
    assert out.count("<span class='ovn x'") == 3 and out.count("<span class='ovn u'") == 1    # 1 on both sides
    assert "원본 1쪽 ↔ 생성 1쪽 · 표 위치 바뀜" in out and "생성 1쪽에만 (원본에 없음) · 추가 블록" in out
    assert "원본 1쪽 ↔ 생성 위치 표시 없음 · 위치 못 읽음" in out      # one-sided place, but not "only"
    ctx = {"src": {1: [([0, 0, 900, 300], "c-s", "S1 인적사항", "S1")]}, "gen": {1: [([0, 0, 900, 320], "c-m", "S1", "S1")]}}
    quiet = page_overview([a], [a], [], rel, context=ctx)                 # no defect, but the sections are drawn
    assert "결함 없음" in quiet and "<rect class='c-s'" in quiet and "<span class='ovn c-m'" in quiet
    both = page_overview([a], [a], items, rel, context=ctx)
    assert both.index("<rect class='c-s'") < both.index("<rect class='x'")   # sections drawn under the defects
    assert "<span class='dno u'>2</span>" in out and "판단 불가, 결함으로 셈" in out


def test_validate_table(tmp_path):
    import json as _json
    from pipelines.common import validate as V
    (tmp_path / "m.csv").write_text(
        "pair_id,form_id,mutation,M1_A,M1_B_schema,M1_B_instance,M2_A,M2_B,M3_A,M3_B\n"
        "P1,F,region_missing,down,down,stable,down,down,down,down\n"
        "P2,F,identity,stable,stable,stable,stable,stable,stable,stable\n", encoding="utf-8")
    m3 = tmp_path / "m3"
    for pid, a, b in (("P1", 2, 0), ("P2", 0, 1)):
        (m3 / pid).mkdir(parents=True)
        (m3 / pid / "m3.json").write_text(_json.dumps({"defects": a + b, "A": {"defects": a}, "B": {"defects": b}}),
                                          encoding="utf-8")
    data = V.build(V.load_matrix(tmp_path / "m.csv"), {"M1": None, "M2": None, "M3": m3})
    c1, c2 = data["rows"][0]["cells"], data["rows"][1]["cells"]
    assert c1["M3_A"]["verdict"] == "hit" and c1["M3_B"]["expected"] == "stable" and c1["M3_B"]["verdict"] == "hit"
    assert c2["M3_B"]["verdict"] == "excess" and c2["M1_A"]["verdict"] == "no_result"
    assert "놓침" in V.render(data, tmp_path).read_text(encoding="utf-8")
