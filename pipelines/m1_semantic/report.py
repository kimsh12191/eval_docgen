"""Build <out>/report.html: per-pair M1 defects, scores, and the evidence behind each defect.

Per pair, in reading order:
  1. one line: verdict, defect count, scores (score = defect curve, common/scoring.py)
  2. section boxes: source sections on the source pages, where they were found on the generated pages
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
from ..common.htmlkit import (CSS, JS, diff_note, fmt, load_json as _load, overall_line, overlay, pair_ids,
                              pixel_diff_boxes, relpath, score_cells, stage_links, thumb)
from ..common.scoring import describe, first_of, summary

ESC = html.escape
STATUS = ["all", "fail", "pass", "eval_error", "pending"]
C_STATUS = {"present": "있음", "absent": "없음", "unsure": "판단 못 함"}
NO_GEN_CROP = "<span class='mut'>생성본 위치 없음 (V는 페이지 전체를 봄)</span>"
V_ANSWER = {"true": "참", "false": "거짓", "unknown": "판단 못 함"}
NAMES = {"A": "A 필드", "B_schema": "B 구조", "B_instance": "B 기록"}


def overall_of(m1: dict) -> dict | None:
    """The result's overall block; results written before it existed get one from their counts."""
    if m1.get("overall"):
        return m1["overall"]
    if "defects" not in m1:
        return None
    A, B = m1["M1_A"], m1["M1_B"]
    return summary({"A": A.get("edit_ops", 0), "B_schema": B["schema"].get("edit_ops", 0),
                    "B_instance": B["instance"].get("edit_ops", 0)}, m1.get("first_defect_score", 0.7))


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
    return (A.get("fp") or 0) + (A.get("fn") or 0) + (B["schema"].get("fp") or 0) + (B["schema"].get("fn") or 0) \
        + (B["instance"].get("invalid") or 0)


def _status(r) -> str:
    return r["m1"]["status"] if r["m1"] else r["state"]


# ---------------------------------------------------------------- per-pair pieces
def _v_cell(v: dict | None) -> str:
    if not v:
        return "<span class='mut'>검증 안 함</span>"
    ans = V_ANSWER.get(v.get("answer"), v.get("answer"))
    verdict = {"defect": "결함 유지", "not_defect": "결함 아님", "match": "일치 확인"}.get(v.get("final"), "")
    ev = f"<br><span class='mut'>{ESC(v['evidence'])}</span>" if v.get("evidence") else ""
    q = f" title='{ESC(v.get('text', ''))}'" if v.get("text") else ""
    return f"<span{q}>{ESC(str(ans))} → {verdict}</span>{ev}"


def _sections_view(r: dict, rel, defects: list[dict]) -> str:
    """Section boxes, plus every defect drawn where it is: the place verification gave, else its
    section's box, with the defect's number from the tables below."""
    t = r["trace"]
    sections, states, extra = t.get("sections", []), t.get("section_states", {}), t.get("extra_blocks", [])
    if not sections:
        return ""
    sec_box = {s["id"]: (s["page"], s["bbox"]) for s in sections}
    src_boxes, gen_boxes = {}, {}
    for s in sections:
        st = states.get(s["id"], {}).get("state", "")
        cls = "s" if st in ("found", "merged") else "x"
        src_boxes.setdefault(s["page"], []).append((s["bbox"], cls, f"{s['id']} {s.get('role', '')} ({st})"))
        for o in states.get(s["id"], {}).get("occurrences", []):
            gen_boxes.setdefault(o["page"], []).append((o["bbox"], "m", f"{s['id']} {s.get('role', '')}"))
    for b in extra:
        gen_boxes.setdefault(b["page"], []).append((b["bbox"], "x", f"{b['id']} 생성에만 있음: {b.get('role', '')}"))
    placed = fallback = 0
    for d in defects:
        tip = f"결함 {d['num']}: {d['label']}"
        w = d.get("where") or {}
        if w.get("src") or w.get("gen"):
            placed += 1
            for side, boxes in (("src", src_boxes), ("gen", gen_boxes)):
                if w.get(side):
                    boxes.setdefault(w[side]["page"], []).append((w[side]["bbox"], "x", tip, d["num"]))
            continue
        fallback += 1
        sid = d.get("section")
        if sid in sec_box:
            pg, bb = sec_box[sid]
            src_boxes.setdefault(pg, []).append((bb, "x", tip + " (섹션 위치)", d["num"]))
        for o in states.get(sid, {}).get("occurrences", []):
            gen_boxes.setdefault(o["page"], []).append((o["bbox"], "x", tip + " (섹션 위치)", d["num"]))
        for b in extra:
            if b.get("id") == sid:
                gen_boxes.setdefault(b["page"], []).append((b["bbox"], "x", tip + " (블록 위치)", d["num"]))
    diffs = {n: pixel_diff_boxes(a, b) for n, (a, b) in enumerate(zip(r["src"], r["cand"]), 1)}
    for n, v in diffs.items():
        for b in v or []:
            src_boxes.setdefault(n, []).insert(0, (b, "d", "이미지 차이(참고)"))
            gen_boxes.setdefault(n, []).insert(0, (b, "d", "이미지 차이(참고)"))
    known = [v for v in diffs.values() if v is not None]
    lost = [f"<li><b>{ESC(sid)}</b> {ESC(st.get('state', ''))}"
            + (f": {ESC(st['reason'])}" if st.get("reason") else "") + "</li>"
            for sid, st in states.items() if st.get("state") in ("missing", "unknown")]
    H = ["<h3>1. 섹션 상자와 결함 위치</h3><p class='mut'>원본: 파랑 = 생성본에서 찾은 섹션, 빨강 = 못 찾은 섹션 · "
         "생성: 초록 = 찾은 위치, 빨강 = 원본에 없는 블록. 번호 붙은 빨강 상자 = 아래 표의 결함 번호"
         + (" (" + ", ".join(x for x in (f"재확인(V)이 짚은 위치 {placed}개" if placed else "",
                                         f"위치를 받지 못해 섹션 상자로 표시 {fallback}개" if fallback else "") if x)
            + ")" if defects else " (결함 없음)")
         + ". 상자에 마우스를 올리면 이름이 보인다.</p>", diff_note(sum(len(v) for v in known) if known else None)]
    if lost:
        H.append("<p><b>생성본에서 못 찾은 섹션</b> (딸린 필드는 결함 후보로 재확인에 보냈다)</p><ul>" + "".join(lost) + "</ul>")
    H.append("<div class='overlay'>")
    for title, imgs, boxes in (("원본", r["src"], src_boxes), ("생성", r["cand"], gen_boxes)):
        H.append(f"<figure><figcaption class='mut'>{title} ({len(imgs)}쪽)</figcaption>"
                 + "".join(overlay(img, boxes.get(n, []), rel) for n, img in enumerate(imgs, 1)) + "</figure>")
    H.append("</div>")
    return "".join(H)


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
        rows.append({"defect": True, "label": x.get("label") or cid, "role": "생성에만 있음", "id": cid,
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
    good = [x for x in rows if not x["defect"]]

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
    H = [f"<h3>2. 필드 장부</h3><p class='mut'>결함 {len(bad)}개, 일치 {len(good)}개. 재확인(V)은 결함 후보와 "
         "일치 표본 몇 개만 보므로 나머지는 '검증 안 함'이다. V 답에 마우스를 올리면 물어본 명제가 보인다.</p>"]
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
    for c in inst.get("invalid", []):
        ck = checks.get(c, {})
        who = f"새 기록 “{ck.get('content') or '?'}”" if ck.get("new_row") else cn.get(ck.get("record_id"), c)
        rows.append({"kind": "새 기록 위반" if ck.get("new_row") else "기록 위반",
                     "text": f"{who}: {ck.get('constraint') or '제자리가 아님'}", "v": vlog.get(f"I_INV:{c}"),
                     "section": ck.get("evidence")})
    return rows


def _relations(rows: list[dict]) -> str:
    if not rows:
        return "<h3>3. 관계·기록</h3><p class='mut'>관계·기록 결함 없음</p>"
    return ("<h3>3. 관계·기록 결함</h3><table class='ledger'><thead><tr><th>종류</th><th>내용</th>"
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
        out.append({"num": n, "label": ", ".join(x["label"] for x in xs), "section": sec, "where": where})
    for x in singles:
        n += 1
        x["num"] = n
        out.append({"num": n, "label": x["label"], "section": x["section"], "where": (x["v"] or {}).get("where")})
    for x in rels:
        n += 1
        x["num"] = n
        out.append({"num": n, "label": f"{x['kind']}: {x['text']}", "section": x["section"],
                    "where": (x["v"] or {}).get("where")})
    return out


def _verification_summary(r: dict) -> str:
    vlog = r["trace"].get("verification_log", [])
    if not vlog:
        return ""
    c = Counter(v.get("final") for v in vlog)
    return (f"<p class='mut'>재확인(V) {len(vlog)}건: 결함 유지 {c.get('defect', 0)} · 결함 아님 {c.get('not_defect', 0)}"
            f" · 일치 확인 {c.get('match', 0)}. 결함 후보 중 V가 '판단 못 함'이라고 답한 것도 결함으로 남는다.</p>")


# ---------------------------------------------------------------- page
def render(out: Path) -> Path:
    out = Path(out).resolve()
    rows = collect(out)
    meta = _meta(out, rows)
    rel = relpath(out)
    first = first_of(_load(out / "config.json"))
    counts = Counter(_status(r) for r in rows)
    H = ["<!doctype html><html lang='ko'><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>",
         f"<title>M1 결과 보고서</title><style>{CSS}</style><main>",
         "<h1>M1 Semantic 결과 보고서</h1>",
         f"<p class='mut'>{date.today().isoformat()} · 쌍 {len(rows)}개 · 백엔드 {ESC(str(meta.get('backend')))} · "
         f"모델 {ESC(str(meta.get('model')))} · temperature {ESC(str(meta.get('temperature')))} · "
         f"프롬프트 {ESC(str(meta.get('prompt_version')))}</p>",
         "<p>" + " · ".join(f"<span class='st {k}'>{k} {v}</span>" for k, v in sorted(counts.items())) + "</p>",
         "<p class='mut'>종합점수 = 세 세부점수의 결함 합계의 곡선. 한 잘못이 여러 세부점수에 걸치면(필드 하나가 빠지면 "
         "그 필드의 관계도 빠짐) 합산한다. A 필드: 업무 필드가 보존됐는가. B 구조: 필드가 올바른 그룹·역할에 붙어 있는가. "
         "B 기록: 실제 기록(표의 행)이 올바른 곳에, 올바른 내용으로 있는가(생성본에 새로 생긴 행도 검사). 판정은 결함이 하나라도 있으면 fail, 없으면 pass. "
         "평가기가 판단하지 못한 것은 결함 후보로 재확인(V)에 보내고, V도 판단하지 못하면 결함으로 센다. "
         "eval_error는 모델 호출이 실패한 쌍으로, 점수 없이 다시 돌려야 한다.<br>"
         f"{ESC(describe(first))}</p>",
         "<div class='filters'>" + "".join(f"<button data-s='{s}'>{s}</button>" for s in STATUS) + "</div>",
         "<h2>전체 점수 (열 제목을 누르면 정렬)</h2><table><thead><tr>"
         "<th data-k>쌍</th><th data-k>판정</th><th data-k>종합 (결함)</th><th data-k>A 필드 (결함)</th>"
         "<th data-k>B 구조 (결함)</th><th data-k>B 기록 (결함)</th><th data-k>A 누락/추가</th>"
         "<th data-k>B 구조 누락/추가</th></tr></thead><tbody>"]
    for r in rows:
        st = _status(r)
        if r["m1"]:
            A, B = r["m1"]["M1_A"], r["m1"]["M1_B"]
            BS = B["schema"]
            sc = score_cells(overall_of(r["m1"]), ["A", "B_schema", "B_instance"])
            cells = [c for c, _ in sc] + [f"{A.get('fn')}/{A.get('fp')}", f"{BS.get('fn')}/{BS.get('fp')}"]
            sort = [v for _, v in sc] + [(A.get("fp") or 0) + (A.get("fn") or 0), (BS.get("fp") or 0) + (BS.get("fn") or 0)]
        else:
            cells, sort = ["–"] * 6, [None] * 6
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
                H.append(overall_line(ov, NAMES))
            else:
                H.append(f"<p class='summary-line'>결함 {_defects(m)}개</p>")
            H.append(f"<p class='mut'>A 필드: 누락 {A.get('fn')}, 추가 {A.get('fp')} · B 구조: 누락 {B['schema'].get('fn')}, "
                     f"추가 {B['schema'].get('fp')} · B 기록: 위반 {B['instance'].get('invalid')} / 검사 "
                     f"{(B['instance'].get('valid') or 0) + (B['instance'].get('invalid') or 0)}</p>")
            if m.get("complete") is False:
                H.append("<p class='mut'>원본 판독 한계: 원본 일부를 끝까지 읽지 못했다(잘린 섹션 "
                         + ESC(", ".join(r["obs_src"].get("truncated_sections", [])) or "–")
                         + "). 생성의 결함으로 세지 않는다.</p>")
            if "defects" not in m:
                H.append("<p class='mut'>이 결과는 결함 곡선 이전 규칙으로 계산되었다. 다시 돌려야 같은 척도가 된다.</p>")
            H.append(_verification_summary(r))
            fields = _field_rows(r)
            grouped, singles = _group(fields)
            rels = _relation_rows(r)
            defects = _number(fields, grouped, singles, rels)
            H.append(_sections_view(r, rel, defects))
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
