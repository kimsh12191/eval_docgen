"""Build <out>/report.html: per-pair M1 defects, scores, and the evidence behind each defect.

Per pair, in reading order:
  1. one line: verdict, defect count, scores (score = defect curve, common/scoring.py)
  2. page summary: how the source was cut into sections and where each was found in the generated
     pages (thin boxes and one line), and every defect drawn on both pages with its number (where
     verification placed it, else its section's box) and listed
  then the details:
  3. field ledger: one row per source field (and per extra generated field) with the compare answer,
     the verification answer and its evidence, and small crops; defects first, defects with the same
     section-level cause folded into one row
  4. relation and record defects with the verification answer
  5. folded links to every stage's request.md / response.txt

Reads only what the pipeline wrote under <out> (inputs.jsonl, <pair_id>/run.json, m1.json,
trace.json, obs_src.json, obs_cand.json, align.json). No ground truth is involved.
"""
from __future__ import annotations

import html
from collections import Counter
from datetime import date
from pathlib import Path

from ..common.adapter import parse_json
from ..common.htmlkit import (CSS, JS, example_links, fmt, load_json as _load, overall_line, page_overview, pair_ids,
                              relpath, score_cells, stage_links, thumb)
from ..common.scoring import describe, first_of, summary

ESC = html.escape
STATUS = ["all", "fail", "pass", "eval_error", "pending"]
C_STATUS = {"present": "있음", "absent": "없음", "unsure": "판단 못 함"}
ONLY = {"누락": "src", "추가": "gen"}          # a missing field exists in the source only, an added one in the generated
NO_GEN_CROP = "<span class='mut'>생성본 위치 없음 (V는 페이지 전체를 봄)</span>"
V_ANSWER = {"true": "참", "false": "거짓", "unknown": "판단 못 함"}
NAMES = {"A": "A 필드", "B_schema": "B 스키마"}


def overall_of(m1: dict) -> dict | None:
    """The result's overall block; results written before it existed get one from their counts."""
    if m1.get("overall"):
        return m1["overall"]
    if "defects" not in m1:
        return None
    A, B = m1["M1_A"], m1["M1_B"]
    return summary({"A": A.get("fn", 0), "B_schema": B["schema"].get("edit_ops", 0)},
                   m1.get("first_defect_score", 0.7))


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


def _first_line(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8").splitlines()[0]
    except (OSError, IndexError):
        return ""


def _merged(run_dir: Path, name: str, stage: str) -> dict:
    """The aggregation input the driver saved, or the whole-mode stage answer of an older run."""
    got = _load(run_dir / name)
    if got is None and (run_dir / stage / "response.txt").is_file():
        try:
            got = parse_json((run_dir / stage / "response.txt").read_text(encoding="utf-8"))
        except ValueError:
            got = None
    return got if isinstance(got, dict) else {}


def collect(out: Path) -> list[dict]:
    rows = []
    for pid in pair_ids(out):
        d = out / pid
        cfg = _load(d / "run.json") or {}
        m1 = _load(d / "m1.json")
        state = "done" if m1 else ("eval_error" if (d / "error.txt").exists() else "pending")
        rows.append({"pair_id": pid, "dir": d, "src": cfg.get("src_images", []), "cand": cfg.get("cand_images", []),
                     "state": state, "m1": m1, "trace": _load(d / "trace.json") or {},
                     "obs_src": _merged(d, "obs_src.json", "R1_source"),
                     "obs_cand": _merged(d, "obs_cand.json", "R2_candidate"),
                     "align": _merged(d, "align.json", "L_align")})
    return rows


def _meta(out: Path, rows: list[dict]) -> dict:
    for r in rows:
        if r["m1"]:
            meta = _load(r["dir"] / "S_src_p1" / "call_meta.json") or {}
            return {"backend": meta.get("backend", r["m1"].get("backend")), "model": meta.get("model"),
                    "temperature": meta.get("temperature"), "prompt_version": r["m1"].get("prompt_version")}
    return {}


def _defects(m1: dict) -> int:
    if "defects" in m1:
        return m1["defects"]
    A, B = m1["M1_A"], m1["M1_B"]          # results written before the defect curve
    return (A.get("fn") or 0) + (B["schema"].get("edit_ops") or 0)


def _status(r) -> str:
    return r["m1"]["status"] if r["m1"] else r["state"]


# ---------------------------------------------------------------- per-pair pieces
def _v_cell(v: dict | None) -> str:
    if not v:
        return "<span class='mut'>검증 안 함</span>"
    ans = V_ANSWER.get(v.get("answer"), v.get("answer"))
    verdict = {"defect": "결함 유지", "not_defect": "결함 아님", "match": "일치 확인"}.get(v.get("final"), "")
    ev = f"<br><span class='mut'>{ESC(v['evidence'])}</span>" if v.get("evidence") else ""
    question = (f"<details><summary>재확인 질문</summary>{ESC(v['text'])}</details>"
                if v.get("text") else "")
    return f"{ESC(str(ans))} → {verdict}{ev}{question}"


def _defect_items(r: dict, defects: list[dict]) -> list[dict]:
    """Page summary items: each defect where verification placed it, else its section's box (source)
    and where that section was found (generated) or its generated-only block."""
    t = r["trace"]
    sec_box = {s["id"]: (s["page"], s["bbox"]) for s in t.get("sections", [])}
    states, extra = t.get("section_states", {}), t.get("extra_blocks", [])
    items = []
    for d in defects:
        w = d.get("where") or {}
        it = {"num": d["num"], "kind": "defect", "sub": d.get("sub", ""), "text": d.get("text") or d["label"],
              "src": [], "gen": [], "only": d.get("only")}
        if w.get("src") or w.get("gen"):
            for side in ("src", "gen"):
                if w.get(side):
                    it[side].append((w[side]["page"], w[side]["bbox"]))
        else:
            sid = d.get("section")
            if sid in sec_box:
                it["src"].append(sec_box[sid])
            it["gen"] += [(o["page"], o["bbox"]) for o in states.get(sid, {}).get("occurrences", [])]
            it["gen"] += [(b["page"], b["bbox"]) for b in extra if b.get("id") == sid]
            if it["src"] or it["gen"]:
                it["text"] += " (정확한 위치를 받지 못해 섹션 위치로 표시)"
        items.append(it)
    return items


def page_items(r: dict) -> list[dict]:
    """One collected row's page summary items (htmlkit.page_overview format), numbered as in this report."""
    if not r.get("m1"):
        return []
    fields = _field_rows(r)
    grouped, singles = _group(fields)
    return _defect_items(r, _number(fields, grouped, singles, _relation_rows(r)))


STATE_KO = {"found": "찾음", "merged": "합쳐짐", "missing": "못 찾음", "unknown": "위치 불명"}


def _section_context(r: dict) -> tuple[dict | None, str]:
    """How the source was cut into sections and where each was found in the generated pages: thin boxes
    for the page summary (blue source section, green where found, amber dashed not found / a generated
    block matching no section) and one line listing the sections."""
    t = r["trace"]
    sections, states, extra = t.get("sections", []), t.get("section_states", {}), t.get("extra_blocks", [])
    if not sections:
        return None, ""
    ctx = {"src": {}, "gen": {}}
    names = []
    for s in sections:
        st = states.get(s["id"], {})
        state = st.get("state", "")
        ok = state in ("found", "merged")
        ctx["src"].setdefault(s["page"], []).append((s["bbox"], "c-s" if ok else "c-u",
                                                    f"{s['id']} {s.get('role', '')} ({STATE_KO.get(state, state)})", s["id"]))
        for o in st.get("occurrences", []):
            ctx["gen"].setdefault(o["page"], []).append((o["bbox"], "c-m", f"{s['id']} {s.get('role', '')}", s["id"]))
        names.append(f"<b>{ESC(s['id'])}</b> {ESC(s.get('role', ''))}"
                     + (f" ({STATE_KO.get(state, state)})" if ok else
                        f" <span class='unknown'>({STATE_KO.get(state, state)}"
                        + (f": {ESC(st['reason'])}" if st.get("reason") else "") + ")</span>"))
    for b in extra:
        ctx["gen"].setdefault(b["page"], []).append((b["bbox"], "c-u", f"{b['id']} 원본 섹션에 대응 안 됨: {b.get('role', '')}",
                                                    b["id"]))
    line = (f"<p><b>섹션 구분</b> {len(sections)}개 — " + " · ".join(names)
            + (f" · 원본 섹션에 대응 안 된 생성 블록 {len(extra)}개" if extra else "") + "</p>"
            "<p class='mut'>가는 파랑 = 원본 섹션, 가는 초록 = 생성에서 찾은 위치, 주황 점선 = 못 찾은 섹션·대응 안 된 블록 "
            "(태그 = 섹션 id). 섹션은 대조 범위입니다. 결함은 별도 번호로 표시합니다. "
            "못 찾은 섹션의 필드는 결함 후보로 재확인에 보냈다.</p>")
    return ctx, line


def _field_rows(r: dict) -> list[dict]:
    t, src, cand = r["trace"], r["obs_src"], r["obs_cand"]
    a = t.get("A_detail", {})
    vlog = {v["qid"]: v for v in t.get("verification_log", [])}
    checks = t.get("field_checks", {})
    claimed = set((t.get("unsettled_proposed_as_defects") or {}).get("A_missing", []))
    matched = {s: c for s, c in a.get("matched", [])}
    missing = set(a.get("missing", []))
    crops = t.get("crops", {})
    rows = []
    for f in src.get("fields", []):
        fid, sec = f["id"], f.get("section", "")
        fc = checks.get(fid, {})
        v = vlog.get(f"A_FN:{fid}") or next((x for q, x in vlog.items() if q.startswith(f"CTRL:{fid}|")), None)
        final = "누락" if fid in missing else ("일치" if fid in matched else "–")
        where = fc.get("moved_to") or sec
        gen_crop = (crops.get("gen", {}).get(where) or [None])[0] or crops.get("blocks", {}).get(where)
        rows.append({"defect": fid in missing, "label": f.get("label") or fid, "role": f.get("role_path", ""),
                     "id": fid, "section": sec, "c": fc, "claimed": fid in claimed, "v": v, "final": final,
                     "why": fc.get("why", "") if fid in missing else "",
                     "src_crop": crops.get("src", {}).get(sec), "gen_crop": gen_crop})
    names = {x["id"]: x for x in cand.get("fields", [])}
    for cid in a.get("extra", []):
        x = names.get(cid, {})
        where = x.get("evidence") if isinstance(x.get("evidence"), str) else ""   # older runs: an object
        gen_crop = (crops.get("gen", {}).get(where) or [None])[0] or crops.get("blocks", {}).get(where)
        rows.append({"defect": "extensions" not in r["m1"]["M1_A"], "label": x.get("label") or cid, "role": "생성에만 있음", "id": cid,
                     "section": where, "c": {}, "claimed": False, "v": vlog.get(f"A_FP:{cid}"), "final": "추가",
                     "why": "", "src_crop": None, "gen_crop": gen_crop})
    return rows


def _group(rows: list[dict]) -> tuple[dict, list[dict]]:
    """Defect rows whose cause is the section (not found / not located) fold into one row per cause;
    a cause with one field stays a plain row. Returns ({(section, why): rows}, single rows)."""
    grouped, singles = {}, []
    for x in rows:
        if not x["defect"]:
            continue
        if x["why"]:
            grouped.setdefault((x["section"], x["why"]), []).append(x)
        else:
            singles.append(x)
    for key in [k for k, xs in grouped.items() if len(xs) == 1]:
        singles.extend(grouped.pop(key))
    return grouped, singles


def _tag(x: dict) -> str:
    return f"<span class='dno'>{x['num']}</span>" if x.get("num") else ""


def _ledger(r: dict, rel, rows: list[dict], grouped: dict, singles: list[dict]) -> str:
    if not rows:
        return ""
    bad = [x for x in rows if x["defect"]]
    extensions = [x for x in rows if not x["defect"] and x["final"] == "추가"]
    good = [x for x in rows if not x["defect"] and x["final"] != "추가"]

    def c_cell(x):
        c = x["c"]
        if not c:
            return "<span class='mut'>–</span>"
        s = C_STATUS.get(c.get("status"), c.get("status", ""))
        extra = (f" “{ESC(c['seen_label'])}”" if c.get("seen_label") else "") \
            + (f" <span class='mut'>→ {ESC(c['moved_to'])}로 이동</span>" if c.get("moved_to") else "") \
            + (f" <span class='mut'>{ESC(c['note'])}</span>" if c.get("note") else "")
        return ESC(s) + extra + (" <span class='mut'>(결함 후보로 재확인)</span>" if x["claimed"] else "")

    def row(x, label_html=None):
        cls = " class='bad'" if x["defect"] else ""
        return (f"<tr{cls}><td>{_tag(x)}<b>{label_html or ESC(x['label'])}</b><br><span class='mut'>{ESC(x['role'])}</span></td>"
                f"<td>{ESC(x['section'])}</td><td>{c_cell(x)}</td><td>{x.get('v_html') or _v_cell(x['v'])}</td>"
                f"<td class='st {'fail' if x['defect'] else 'pass'}'>{ESC(x['final'])}</td>"
                f"<td>{thumb(x['src_crop'], rel, '원본')}</td>"
                f"<td>{thumb(x['gen_crop'], rel, '생성') if x['gen_crop'] else NO_GEN_CROP}</td></tr>")

    head = ("<table class='ledger'><thead><tr><th>필드</th><th>섹션</th><th>대조(C)</th><th>재확인(V) 답과 근거</th>"
            "<th>최종</th><th>원본 crop</th><th>생성 crop</th></tr></thead><tbody>")
    H = [f"<h4>1. 필드 장부</h4><p class='mut'>결함 {len(bad)}개, 일치 {len(good)}개. 재확인(V)은 결함 후보와 "
         "일치 표본 몇 개만 보므로 나머지는 '검증 안 함'이다. 재확인 질문을 펼치면 답의 의미를 볼 수 있습니다.</p>"]
    if bad:
        H.append(head)
        for (sec, why), xs in grouped.items():
            first = dict(xs[0])
            first["label"] = ", ".join(x["label"] for x in xs)
            first["role"] = f"{len(xs)}개 필드, 같은 원인: {why}"
            first["v_html"] = "<br>".join(f"<b>{ESC(x['label'])}</b>: {_v_cell(x['v'])}" for x in xs)
            H.append(row(first, ESC(first["label"])))
        H.extend(row(x) for x in singles)
        H.append("</tbody></table>")
    if extensions:
        H.append(f"<details><summary>추가 필드 {len(extensions)}개 (감점 없음)</summary>{head}"
                 + "".join(row(x) for x in extensions) + "</tbody></table></details>")
    if good:
        H.append(f"<details><summary>일치 {len(good)}개</summary>{head}"
                 + "".join(row(x) for x in good) + "</tbody></table></details>")
    return "".join(H)


def _relation_rows(r: dict) -> list[dict]:
    """Relation and record defects: {kind, text, v, section}."""
    t = r["trace"]
    b, inst = t.get("B_schema_detail", {}), t.get("B_instance_detail", {})
    vlog = {v["qid"]: v for v in t.get("verification_log", [])}
    sn, cn = _labels(r["obs_src"]), _labels(r["obs_cand"])
    se, ce = _edges(r["obs_src"], sn), _edges(r["obs_cand"], cn)
    sec_of = {x["id"]: x.get("section") for k in ("fields", "groups", "records") for x in r["obs_src"].get(k, [])}
    src_edge = {e["id"]: e for e in r["obs_src"].get("schema_edges", []) if "id" in e}
    cand_edge = {e["id"]: e for e in r["obs_cand"].get("schema_edges", []) if "id" in e}
    checks = {c.get("id"): c for c in r["align"].get("instance_checks", [])}

    def cand_sec(nid):
        return sec_of.get(str(nid)[2:]) if str(nid).startswith("g:") else None

    rows = [{"kind": "관계 누락", "text": se.get(e, e), "v": vlog.get(f"B_FN:{e}"),
             "section": sec_of.get(src_edge.get(e, {}).get("source"))} for e in b.get("missing", [])]
    rows += [{"kind": "관계 추가", "text": ce.get(e, e), "v": vlog.get(f"B_FP:{e}"),
              "section": cand_sec(cand_edge.get(e, {}).get("source"))} for e in b.get("extra", [])]
    for old, new in b.get("changed", []):
        rows.append({"kind": "관계 변경", "text": f"{se.get(old, old)} → {ce.get(new, new)}",
                     "v": vlog.get(f"B_FN:{old}"), "section": sec_of.get(src_edge[old]["source"])})
    for c in inst.get("invalid", []):
        ck = checks.get(c, {})
        who = f"새 기록 “{ck.get('content') or '?'}”" if ck.get("new_row") else cn.get(ck.get("record_id"), c)
        rows.append({"kind": "새 기록 위반" if ck.get("new_row") else "기록 위반",
                     "text": f"{who}: {ck.get('constraint') or '제자리가 아님'}", "v": vlog.get(f"I_INV:{c}"),
                     "section": ck.get("evidence")})
    return rows


def _relations(rows: list[dict]) -> str:
    if not rows:
        return "<h4>2. 스키마</h4><p class='mut'>스키마 결함 없음</p>"
    return ("<h4>2. 스키마 결함</h4><table class='ledger'><thead><tr><th>종류</th><th>내용</th>"
            "<th>재확인(V) 답과 근거</th></tr></thead><tbody>"
            + "".join(f"<tr class='bad'><td>{_tag(x)}{x['kind']}</td><td>{ESC(str(x['text']))}</td><td>{_v_cell(x['v'])}</td></tr>"
                      for x in rows) + "</tbody></table>")


def _number(fields: list[dict], grouped: dict, singles: list[dict], rels: list[dict]) -> list[dict]:
    """Give every displayed defect row a number (a folded group shares one); returns the defects to draw."""
    out, n = [], 0
    for (sec, why), xs in grouped.items():
        n += 1
        for x in xs:
            x["num"] = n
        where = next(((x["v"] or {}).get("where") for x in xs if (x["v"] or {}).get("where")), None)
        out.append({"num": n, "label": ", ".join(x["label"] for x in xs), "section": sec, "where": where,
                    "sub": "A 필드", "text": f"{', '.join(x['label'] for x in xs)}: {xs[0]['final']} ({why})",
                    "only": ONLY.get(xs[0]["final"])})
    for x in singles:
        n += 1
        x["num"] = n
        out.append({"num": n, "label": x["label"], "section": x["section"], "where": (x["v"] or {}).get("where"),
                    "sub": "A 필드", "text": f"{x['label']}: {x['final']}", "only": ONLY.get(x["final"])})
    for x in rels:
        n += 1
        x["num"] = n
        out.append({"num": n, "label": f"{x['kind']}: {x['text']}", "section": x["section"],
                    "where": (x["v"] or {}).get("where"), "sub": "B 스키마" if x["kind"].startswith("관계") else "B 기록",
                    "text": f"{x['kind']}: {x['text']}"})
    return out


def _verification_summary(r: dict) -> str:
    vlog = r["trace"].get("verification_log", [])
    if not vlog:
        return ""
    by_kind = {"A 필드": ("field_missing", "field_extra"),
               "B 스키마": ("edge_missing", "edge_extra")}
    if any(v.get("kind") == "instance_invalid" for v in vlog):
        by_kind["이전 기록 검사"] = ("instance_invalid",)
    controls = [v for v in vlog if v.get("kind") == "control_match"]
    reversed_controls = sum(v.get("final") == "defect" for v in controls)
    unknown = sum(v.get("answer") == "unknown" and v.get("final") == "defect" for v in vlog)
    rows = []
    for label, kinds in by_kind.items():
        candidates = [v for v in vlog if v.get("kind") in kinds]
        removed = sum(v.get("final") == "not_defect" for v in candidates)
        added = reversed_controls if label == "A 필드" else 0
        part = "A" if label == "A 필드" else "B_schema" if label == "B 스키마" else "B_instance"
        final = (r.get("m1") or {}).get("overall", {}).get("parts", {}).get(part, {}).get("defects", len(candidates) - removed + added)
        rows.append(f"<tr><td>{label}</td><td>{len(candidates)}</td><td>{removed}</td>"
                    f"<td>{added}</td><td>{final}</td></tr>")
    excluded = [v for v in vlog if v.get("final") == "not_defect"]
    evidence = ""
    if excluded:
        evidence = (f"<details><summary>제외한 후보 {len(excluded)}건 · 질문과 근거</summary><ol>"
                    + "".join(f"<li><b>{ESC(v.get('text') or v.get('qid', ''))}</b><br>"
                              f"{ESC(V_ANSWER.get(v.get('answer'), '–'))} · {ESC(v.get('evidence') or '근거 없음')}</li>"
                              for v in excluded) + "</ol></details>")
    return ("<div class='explain'><b>재확인 전후</b><table><thead><tr><th>항목</th><th>최초 후보</th>"
            "<th>제외</th><th>일치 표본에서 추가</th><th>최종 결함</th></tr></thead><tbody>"
            + "".join(rows) + "</tbody></table>"
            f"<p>일치 표본 {len(controls)}건 중 {len(controls) - reversed_controls}건 유지 · "
            f"최종 결함 중 판단 못 함 {unknown}건</p>{evidence}</div>")


# ---------------------------------------------------------------- page
def render(out: Path) -> Path:
    out = Path(out).resolve()
    rows = collect(out)
    meta = _meta(out, rows)
    rel = relpath(out)
    first = first_of(_load(out / "config.json"))
    counts = Counter(_status(r) for r in rows)
    replay = any((r["m1"] or {}).get("replayed_from") for r in rows)
    H = ["<!doctype html><html lang='ko'><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>",
         f"<title>M1 결과 보고서</title><style>{CSS}</style><main>",
         "<h1>M1 추출 스키마 결과 보고서</h1>",
         "<p><b>이전 모델 응답을 v7 규칙으로 재집계한 예시입니다. 새 모델 실행 결과가 아닙니다.</b></p>" if replay else "",
         f"<p class='mut'>{date.today().isoformat()} · 쌍 {len(rows)}개 · 백엔드 {ESC(str(meta.get('backend')))} · "
         f"모델 {ESC(str(meta.get('model')))} · temperature {ESC(str(meta.get('temperature')))} · "
         f"프롬프트 {ESC(str(meta.get('prompt_version')))}</p>",
         "<p>" + " · ".join(f"<span class='st {k}'>{k} {v}</span>" for k, v in sorted(counts.items())) + "</p>",
         "<p class='intro'>원본 필드와 업무 관계를 비교합니다. 입력값과 행 수는 검사하지 않습니다. 추가 필드는 확장으로 표시합니다. 누락 필드의 관계는 따로 감점하지 않으며, 소속 변경은 한 건입니다. 재확인 후 미판단은 결함 후보로 유지합니다.</p>",
         "<details class='policy'><summary>판정과 계산 기준</summary>"
         "평가 대상이 있을 때 결함이 없으면 pass, 하나라도 있으면 fail입니다. "
         "eval_error는 점수가 없는 평가 실패입니다. error.txt에서 원인을 확인하세요.<br>"
         "각 항목의 결함 수를 더한 뒤 한 번에 점수로 바꿉니다. "
         f"{ESC(describe(first))}</details>",
         example_links(rows, "m1", overall_of, NAMES),
         "<div class='filters'>" + "".join(f"<button data-s='{s}'>{s}</button>" for s in STATUS) + "</div>",
         "<h2>전체 점수 (열 제목을 누르면 정렬)</h2><table><thead><tr>"
         "<th data-k>쌍</th><th data-k>판정</th><th data-k>종합 (결함)</th><th data-k>A 필드 (결함)</th>"
         "<th data-k>B 스키마 (결함)</th><th data-k>A 누락/추가</th>"
         "<th data-k>B 스키마 누락/추가/변경</th></tr></thead><tbody>"]
    for r in rows:
        st = _status(r)
        if r["m1"]:
            A, B = r["m1"]["M1_A"], r["m1"]["M1_B"]
            BS = B["schema"]
            sc = score_cells(overall_of(r["m1"]), ["A", "B_schema"])
            cells = [c for c, _ in sc] + [f"{A.get('fn')}/{A.get('fp')}", f"{BS.get('fn')}/{BS.get('fp')}/{BS.get('changes', 0)}"]
            sort = [v for _, v in sc] + [(A.get("fp") or 0) + (A.get("fn") or 0), BS.get("edit_ops", 0)]
        else:
            cells, sort = ["–"] * 5, [None] * 5
        tds = "".join(f"<td class='n' data-v='{'-1' if v is None else v}'>{ESC(str(c))}</td>" for c, v in zip(cells, sort))
        H.append(f"<tr data-status='{st}'><td><a href='#{ESC(r['pair_id'])}'>{ESC(r['pair_id'])}</a></td>"
                 f"<td class='st {st}'>{st}</td>{tds}</tr>")
    H.append("</tbody></table><h2>쌍별 상세</h2>")
    for r in rows:
        st = _status(r)
        H.append(f"<section class='card' id='{ESC(r['pair_id'])}' data-status='{st}'>"
                 f"<p class='summary-line'><b>{ESC(r['pair_id'])}</b> · <span class='st {st}'>{st}</span>")
        if r["m1"]:
            m, A, B = r["m1"], r["m1"]["M1_A"], r["m1"]["M1_B"]
            H.append(f" · <a href='{rel(r['dir'] / 'm1.json')}'>m1.json</a>"
                     f" · <a href='{rel(r['dir'] / 'trace.json')}'>trace.json</a></p>")
            ov = overall_of(m)
            if ov:
                H.append(overall_line(ov, NAMES, m.get("first_defect_score", 0.7), st))
            else:
                H.append(f"<p class='summary-line'>결함 {_defects(m)}개</p>")
            bs = B["schema"]
            H.append(f"<p class='mut'>A 필드 누락 {A.get('fn')}, 추가 {A.get('fp')} · B 스키마 누락 {bs.get('fn')}, "
                     f"추가 {bs.get('fp')}, 변경 {bs.get('changes', 0)}</p>")
            if "instance" in B:
                H.append("<p>이전 버전 결과입니다. 종합점수에 기록 검사가 포함될 수 있습니다. 새 실행과 비교하지 마세요.</p>")
            detail = r["trace"].get("B_schema_detail", {})
            excluded = len(detail.get("dependent_missing", [])) + len(detail.get("dependent_extra", []))
            if excluded:
                H.append(f"<p>비교 대상에서 제외한 종속 관계 {excluded}건</p>")
            if m.get("complete") is False:
                H.append("<p class='mut'>원본 판독 한계: 원본 일부를 끝까지 읽지 못했다(잘린 섹션 "
                         + ESC(", ".join(r["obs_src"].get("truncated_sections", [])) or "–")
                         + "). 생성의 결함으로 세지 않는다.</p>")
            if "defects" not in m:
                H.append("<p class='mut'>이 결과는 결함 곡선 이전 규칙으로 계산되었다. 다시 돌려야 같은 척도가 된다.</p>")
            empty = [name for name, part in (("필드", A), ("관계", B["schema"]))
                     if part.get("status") == "not_applicable"]
            if empty:
                H.append("<p class='unknown'>비교 대상 없음 · " + ", ".join(empty) + " (결함 0건으로 계산)</p>")
            H.append(_verification_summary(r))
            fields = _field_rows(r)
            grouped, singles = _group(fields)
            rels = _relation_rows(r)
            defects = _number(fields, grouped, singles, rels)
            ctx, sec_line = _section_context(r)
            H.append("<h3>페이지 요약</h3>" + sec_line
                     + page_overview(r["src"], r["cand"], _defect_items(r, defects), rel, context=ctx))
            H.append("<h3>세부</h3>")
            H.append(_ledger(r, rel, fields, grouped, singles))
            H.append(_relations(rels))
        elif st == "eval_error":
            H.append(f" · <a href='{rel(r['dir'] / 'error.txt')}'>error.txt</a></p>"
                     f"<p class='mut'>{ESC(_first_line(r['dir'] / 'error.txt'))}</p>")
        else:
            H.append("</p>")
        if r["dir"].is_dir():
            H.append(stage_links(r["dir"], rel))
        H.append("</section>")
    H.append(f"</main><script>{JS}</script></html>")
    path = out / "report.html"
    path.write_text("\n".join(H), encoding="utf-8")
    return path
