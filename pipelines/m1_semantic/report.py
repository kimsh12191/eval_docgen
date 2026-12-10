"""Build <out>/report.html: per-pair M1 scores next to the source and generated images.

Reads only what the pipeline wrote under <out> (inputs.jsonl, <pair_id>/run.json,
m1.json, trace.json, obs_src.json / obs_cand.json / align.json, or for runs made
before those files existed the whole-mode stage responses). No ground truth is involved.
"""
from __future__ import annotations

import html
from collections import Counter
from datetime import date
from pathlib import Path

from ..common.adapter import parse_json
from ..common.htmlkit import CSS, JS, fmt as _fmt, image_columns, load_json as _load, pair_ids, relpath


def _response(run_dir: Path, stage: str):
    p = run_dir / stage / "response.txt"
    try:
        return parse_json(p.read_text(encoding="utf-8")) if p.is_file() else None
    except ValueError:
        return None


def _merged(run_dir: Path, name: str, stage: str):
    """The aggregation input the driver saved, or the whole-mode stage answer of an older run."""
    return _load(run_dir / name) or _response(run_dir, stage)


def _labels(obs: dict | None) -> dict:
    out = {}
    for coll in ("fields", "groups", "records"):
        for x in (obs or {}).get(coll, []):
            lab = x.get("label") or x.get("role") or x.get("semantic_content_class") or x.get("id")
            role = x.get("role_path") or x.get("role") or ""
            out[x.get("id")] = f"{lab}" + (f" ({role})" if role and role != lab else "")
    return out


def _edges(obs: dict | None, names: dict) -> dict:
    return {e["id"]: f"{names.get(e.get('source'), e.get('source'))} —{e.get('predicate')}→ "
                     f"{names.get(e.get('target'), e.get('target'))}"
            for e in (obs or {}).get("schema_edges", []) if "id" in e}


def collect(out: Path) -> list[dict]:
    rows = []
    for pid in pair_ids(out):
        d = out / pid
        cfg = _load(d / "run.json") or {}
        m1, trace = _load(d / "m1.json"), _load(d / "trace.json") or {}
        row = {"pair_id": pid, "dir": d, "src": cfg.get("src_images", []), "cand": cfg.get("cand_images", []),
               "state": "done" if m1 else ("failed" if (d / "error.txt").exists() else "pending"), "m1": m1}
        if m1:
            src, cand, al = (_merged(d, "obs_src.json", "R1_source"), _merged(d, "obs_cand.json", "R2_candidate"),
                            _merged(d, "align.json", "L_align"))
            sn, cn = _labels(src), _labels(cand)
            se, ce = _edges(src, sn), _edges(cand, cn)
            a, b = trace.get("A_detail", {}), trace.get("B_schema_detail", {})
            checks = {c.get("id"): c for c in (al or {}).get("instance_checks", [])}
            inst = trace.get("B_instance_detail", {})
            row["findings"] = {
                "A 누락 (원본에만 있음)": [sn.get(i, i) for i in a.get("missing", [])],
                "A 추가 (생성에만 있음)": [cn.get(i, i) for i in a.get("extra", [])],
                "B 관계 누락": [se.get(i, i) for i in b.get("missing", [])],
                "B 관계 추가": [ce.get(i, i) for i in b.get("extra", [])],
                "B 기록 위반": [checks.get(i, {}).get("constraint", i) for i in inst.get("invalid", [])],
                "판단 보류 (unknown)": [sn.get(i, i) for i in a.get("unknown_src", [])]
                + [cn.get(i, i) for i in a.get("unknown_cand", [])]
                + [se.get(i, i) for i in b.get("unknown_src", [])]
                + [ce.get(i, i) for i in b.get("unknown_cand", [])],
            }
        rows.append(row)
    return rows


def _meta(rows: list[dict]) -> dict:
    for r in rows:
        if r["m1"]:
            meta = (_load(r["dir"] / "S_src_p1" / "call_meta.json") or _load(r["dir"] / "S_src" / "call_meta.json")
                    or _load(r["dir"] / "R1_source" / "call_meta.json") or {})
            return {"backend": meta.get("backend", r["m1"].get("backend")), "model": meta.get("model"),
                    "temperature": meta.get("temperature"), "prompt_version": r["m1"].get("prompt_version")}
    return {}


def render(out: Path) -> Path:
    out = Path(out).resolve()
    rows = collect(out)
    meta = _meta(rows)
    rel = relpath(out)
    esc = html.escape

    def status(r):
        return r["m1"]["status"] if r["m1"] else r["state"]

    counts = Counter(status(r) for r in rows)
    H = ["<!doctype html><html lang='ko'><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>",
         f"<title>M1 결과 보고서</title><style>{CSS}</style><main>",
         "<h1>M1 Semantic 결과 보고서</h1>",
         f"<p class='mut'>{date.today().isoformat()} · 쌍 {len(rows)}개 · 백엔드 {esc(str(meta.get('backend')))} · "
         f"모델 {esc(str(meta.get('model')))} · temperature {esc(str(meta.get('temperature')))} · "
         f"프롬프트 {esc(str(meta.get('prompt_version')))}</p>",
         "<p>" + " · ".join(f"<span class='st {k}'>{k} {v}</span>" for k, v in sorted(counts.items())) + "</p>",
         "<p class='mut'>A: 업무 필드가 보존됐는가. B schema: 필드가 올바른 그룹·역할에 붙어 있는가. "
         "B instance: 실제 기록이 올바른 곳에 있는가. score = min(raw, 0.95^결함 수). "
         "null은 판단을 보류한 성분이다. 판정은 확정 결함이 있으면 fail, 보류가 있으면 unknown, 아니면 pass.</p>",
         "<div class='filters'>" + "".join(f"<button data-s='{s}'>{s}</button>" for s in
                                           ["all", "fail", "unknown", "pass", "pending", "failed"]) + "</div>",
         "<h2>전체 점수 (열 제목을 누르면 정렬)</h2><table><thead><tr>"
         "<th data-k>쌍</th><th data-k>판정</th><th data-k>A score</th><th data-k>A raw</th><th data-k>A FP/FN</th>"
         "<th data-k>B schema score</th><th data-k>B schema FP/FN</th><th data-k>B instance 위반/보류</th><th data-k>B score</th>"
         "</tr></thead><tbody>"]
    for r in rows:
        st = status(r)
        if r["m1"]:
            A, B = r["m1"]["M1_A"], r["m1"]["M1_B"]
            BS, BI = B["schema"], B["instance"]
            cells = [_fmt(A.get("score")), _fmt(A.get("raw")), f"{A.get('fp')}/{A.get('fn')}",
                     _fmt(BS.get("score")), f"{BS.get('fp')}/{BS.get('fn')}",
                     f"{BI.get('invalid')}/{BI.get('unknown')}", _fmt(B.get("score"))]
            sort = [A.get("score"), A.get("raw"), (A.get("fp") or 0) + (A.get("fn") or 0), BS.get("score"),
                    (BS.get("fp") or 0) + (BS.get("fn") or 0), BI.get("invalid"), B.get("score")]
        else:
            cells, sort = ["–"] * 7, [None] * 7
        tds = "".join(f"<td class='n' data-v='{'-1' if v is None else v}'>{esc(c)}</td>" for c, v in zip(cells, sort))
        H.append(f"<tr data-status='{st}'><td><a href='#{esc(r['pair_id'])}'>{esc(r['pair_id'])}</a></td>"
                 f"<td class='st {st}'>{st}</td>{tds}</tr>")
    H.append("</tbody></table><h2>쌍별 상세</h2>")
    for r in rows:
        st = status(r)
        H.append(f"<section class='card' id='{esc(r['pair_id'])}' data-status='{st}'>"
                 f"<b>{esc(r['pair_id'])}</b> · <span class='st {st}'>{st}</span>")
        if r["m1"]:
            A, B = r["m1"]["M1_A"], r["m1"]["M1_B"]
            sens = A.get("sens_score")
            H.append(f" · A {_fmt(A.get('score'))} (raw {_fmt(A.get('raw'))}"
                     + (f", 보류 항목 제외 시 {_fmt(sens)}" if A.get('score') is None and sens is not None else "") + ") · "
                     f"B schema {_fmt(B['schema'].get('score'))} · B instance {_fmt(B['instance'].get('score'))} · "
                     f"B {_fmt(B.get('score'))} · <a href='{rel(r['dir'] / 'm1.json')}'>m1.json</a>")
            items = [(k, v) for k, v in r["findings"].items() if v]
            if items:
                H.append("<div class='find'>" + "".join(
                    f"<div><b>{esc(k)}</b> {len(v)}<ul>" + "".join(f"<li>{esc(str(x))}</li>" for x in v[:12])
                    + (f"<li class='mut'>… 외 {len(v) - 12}</li>" if len(v) > 12 else "") + "</ul></div>"
                    for k, v in items) + "</div>")
            else:
                H.append("<p class='mut'>확정 결함·보류 항목 없음</p>")
        elif st == "failed":
            H.append(f" · <a href='{rel(r['dir'] / 'error.txt')}'>error.txt</a>")
        H.append(image_columns([("원본", r["src"]), ("생성", r["cand"])], rel))
        H.append("</section>")
    H.append(f"</main><script>{JS}</script></html>")
    path = out / "report.html"
    path.write_text("\n".join(H), encoding="utf-8")
    return path
