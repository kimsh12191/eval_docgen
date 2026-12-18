"""What each sub-score looked at in the source and the generated pages, for combined.html.

A "unit" is one thing a metric compared across the two documents: an M1 section, an M2 region pair,
an M3 block. For every unit the page gets its box on each side (when there is one) and, per
sub-score, a state and plain sentences:

  {"n": 1, "name": "...", "src": [[page, x0, y0, x1, y1], ...], "gen": [...],
   "parts": {"A": {"state": "defect", "lines": ["..."]}, ...}, "spots": [{"part", "src", "gen", "text"}]}

state: ok | defect | src_only | gen_only | unknown. A unit absent from a part's dict was not looked
at by that sub-score (e.g. an M3 block missing from the generated page has no B relation).

Only the result files the metrics already write are read (m1.json + trace/obs/align, m2.json +
trace.json, m3.json); results of older metric versions are accepted, and anything unexpected falls
back to no units (the page then shows the metric's plain item list).
"""
from __future__ import annotations

import re

from ..m1_semantic import report as m1_report
from ..m3_global.report import REL

OK, DEFECT, SRC_ONLY, GEN_ONLY, UNKNOWN = "ok", "defect", "src_only", "gen_only", "unknown"
EVENT = {"split": "칸 나뉨(분할)", "merge": "칸 합쳐짐(병합)", "repartition": "칸 경계 다시 그어짐(재구획)"}
PRED = {
    "belongs_to": "‘{a}’가 ‘{b}’에 속함",
    "qualified_by": "‘{a}’에 ‘{b}’(단위·조건)가 붙음",
    "paired_with": "‘{a}’와 ‘{b}’가 짝",
    "role_of": "‘{a}’가 ‘{b}’의 역할",
    "record_schema": "‘{a}’가 ‘{b}’ 기록의 항목",
}
REL_KIND = {"관계 누락": "생성본에서 끊긴 관계", "관계 추가": "생성본에만 있는 관계", "관계 변경": "바뀐 관계"}


def _box(page, bbox):
    return [page, *[round(float(v), 1) for v in bbox]] if page and bbox and len(bbox) == 4 else None


def _boxes(*pairs):
    return [b for b in (_box(p, bb) for p, bb in pairs) if b]


# ------------------------------------------------------------------ plain sentences
def _short(label: str) -> str:
    """'사업연도 (표준재무제표증명/사업연도)' -> '사업연도'."""
    return re.sub(r"\s*\([^)]*\)\s*$", "", str(label)).strip() or str(label)


def plain_edge(text: str) -> str:
    m = re.match(r"^(.*?) —(\w+)→ (.*)$", str(text))
    if not m:
        return str(text)
    a, pred, b = _short(m.group(1)), m.group(2), _short(m.group(3))
    return PRED.get(pred, "‘{a}’ —" + pred + "→ ‘{b}’").format(a=a, b=b)


def plain_m1(text: str) -> str:
    """M1 page_items text -> a plain Korean sentence; unknown shapes come back unchanged."""
    t = str(text).replace(" (정확한 위치를 받지 못해 섹션 위치로 표시)", "")
    m = re.match(r"^(관계 누락|관계 추가|관계 변경): (.*)$", t)
    if m:
        kind, body = m.groups()
        if kind == "관계 변경" and " → " in body:
            old, new = body.split(" → ", 1)
            return f"{REL_KIND[kind]}: {plain_edge(old)} → {plain_edge(new)}"
        return f"{REL_KIND[kind]}: {plain_edge(body)}"
    m = re.match(r"^(.*): (누락|추가)(?: \((.*)\))?$", t)
    if m:
        labels, final, why = m.groups()
        names = ", ".join(f"‘{_short(x)}’" for x in labels.split(", "))
        s = f"{names} 항목이 생성본에 없음" if final == "누락" else f"생성본에만 있는 항목 {names}"
        return s + (f" — {why}" if why else "")
    return t


# ------------------------------------------------------------------ geometry
def size_lines(src: list | None, gen: list | None) -> list[str]:
    """Box size and centre shift in % of the page (0-1000 coordinates)."""
    if not src or not gen:
        return []
    (sp, *s), (gp, *g) = src, gen
    sh, gh, sw, gw = (s[3] - s[1]) / 10, (g[3] - g[1]) / 10, (s[2] - s[0]) / 10, (g[2] - g[0]) / 10
    out = [f"박스 높이 원본 {sh:.1f}% · 생성 {gh:.1f}%, 폭 원본 {sw:.0f}% · 생성 {gw:.0f}%"]
    if sp != gp:
        out.append(f"쪽 바뀜: 원본 {sp}쪽 → 생성 {gp}쪽")
        return out
    dx, dy = ((g[0] + g[2]) - (s[0] + s[2])) / 20, ((g[1] + g[3]) - (s[1] + s[3])) / 20
    move = " ".join(x for x in (f"{'↓' if dy > 0 else '↑'}{abs(dy):.1f}%" if abs(dy) >= 0.05 else "",
                               f"{'→' if dx > 0 else '←'}{abs(dx):.1f}%" if abs(dx) >= 0.05 else "") if x)
    over = min(s[2], g[2]) > max(s[0], g[0]) and min(s[3], g[3]) > max(s[1], g[1])
    out.append(f"중심 이동 {move or '없음'} · 두 박스 {'겹침' if over else '안 겹침'}")
    ratio = max(sh, gh) / max(min(sh, gh), 0.1)
    if ratio >= 2 or max(sw, gw) / max(min(sw, gw), 0.1) >= 2:
        out.append("두 박스 크기가 2배 넘게 다름 (박스를 다르게 읽었을 수 있음)")
    if min(sh, gh) < 2:
        out.append("얇은 박스 (높이 2% 미만): 조금만 어긋나도 안 겹칠 수 있음")
    return out


def _flip(r: str) -> str:
    return {"before": "after", "after": "before", "near-before": "near-after", "near-after": "near-before"}.get(r, r)


def _rel_text(r: dict) -> str:
    return f"{REL['y'][r['y']]}·{REL['x'][r['x']]}"


# ------------------------------------------------------------------ M3
def m3_units(row: dict) -> list[dict] | None:
    m = row.get("m3")
    if not m or "chunks" not in m or m.get("status") == "no_regions":
        return None
    ooo = set((m.get("B") or {}).get("out_of_order", []))
    units, num = [], {}
    for c in m["chunks"]:
        num[c["id"]] = len(units) + 1
        src = _boxes((c.get("src_page"), c.get("src_bbox")))
        gen = _boxes((c.get("gen_page"), c.get("gen_bbox")))
        name = c.get("role") or c.get("evidence") or c["id"]
        sz = size_lines(src[0] if src else None, gen[0] if gen else None)
        if c.get("state") == "missing":
            a = {"state": SRC_ONLY, "lines": ["생성본에서 이 블록을 찾지 못함"]}
        elif c.get("state") == "unknown" or c.get("position_kept") is None:
            a = {"state": UNKNOWN, "lines": ["생성본에서 위치를 읽지 못함 (규칙상 결함으로 셈)"]
                 + ([f"이유: {c['reason']}"] if c.get("reason") else [])}
        elif not c.get("position_kept"):
            a = {"state": DEFECT, "lines": ["원본 자리와 생성 자리가 겹치지 않음 → 위치 바뀜"] + sz}
        else:
            a = {"state": OK, "lines": ["원본 자리와 겹침 (위치 유지)"] + sz}
        if c.get("state") == "merged":
            a["lines"].append(f"생성본에서 다른 블록과 합쳐짐{': ' + str(c['with']) if c.get('with') else ''}")
        u = {"n": len(units) + 1, "id": c["id"], "name": name, "src": src, "gen": gen, "parts": {"A": a}, "spots": []}
        if c.get("evidence") and c.get("evidence") != name:
            u["note"] = c["evidence"]
        if src and gen and c.get("state") in ("found", "merged") and a["state"] != UNKNOWN:
            u["parts"]["B"] = {"state": DEFECT if c["id"] in ooo else OK, "lines": []}
        units.append(u)
    for e in m.get("extra", []):
        num[e["id"]] = len(units) + 1
        units.append({"n": len(units) + 1, "id": e["id"], "name": e.get("role") or e.get("evidence") or e["id"],
                      "src": [], "gen": _boxes((e.get("page"), e.get("bbox"))), "spots": [],
                      "parts": {"A": {"state": GEN_ONLY, "lines": ["생성본에 같은 블록이 두 번 있음 (중복)"
                                                                   if e.get("kind") == "duplicate"
                                                                   else "생성본에만 있는 블록 (원본에서 다시 찾아도 없음)"]}}})
    by_id = {u["id"]: u for u in units}
    for d in m.get("disagreeing_pairs", []):
        a, b = d["pair"]
        for me, other, flip in ((a, b, False), (b, a, True)):
            u = by_id.get(me)
            if not u or "B" not in u["parts"]:
                continue
            rs, rg = d["source"], d["generated"]
            if flip:
                rs, rg = ({k: _flip(v) for k, v in r.items()} for r in (rs, rg))
            o = by_id.get(other, {})
            u["parts"]["B"]["lines"].append(
                f"{num.get(other, '?')}번 ‘{o.get('name', other)}’ 기준 위치: 원본 {_rel_text(rs)} → 생성 {_rel_text(rg)}")
    for u in units:
        b = u["parts"].get("B")
        if b is None:
            continue
        if b["state"] == DEFECT:
            b["lines"].insert(0, "다른 블록과의 위아래·좌우 관계가 바뀐 블록 (바뀐 관계를 모두 없애려면 빼야 하는 최소 블록)")
        elif b["lines"]:
            b["lines"].insert(0, "관계가 바뀐 짝이 있지만, 상대 블록 쪽을 결함으로 셈")
        else:
            b["lines"].append("다른 블록과의 위아래·좌우 관계 유지")
    return units


# ------------------------------------------------------------------ M2
def _region_boxes(trace: dict) -> dict:
    lay = trace.get("layouts", {}) or {}
    return {side: {r["id"]: (r.get("page"), r.get("bbox"), r.get("role", "")) for r in (lay.get(side) or {}).get("regions", [])}
            for side in ("src", "gen")}


def _label_lines(A: dict) -> list[str]:
    out = []
    cov = A.get("coverage") or {}
    if cov.get("source_total") is not None:
        out.append(f"라벨 짝 {cov.get('matched', 0)}개 (원본 {cov.get('source_total')} · 생성 {cov.get('candidate_total')})")
    if A.get("unjudged") or A.get("status") == "partial":
        out.append(f"판단 불가 (결함 1로 셈): {A.get('reason', '')}".rstrip(": "))
    checked = {}
    for c in A.get("label_checks", []) or []:
        checked[(c.get("side"), c.get("text"))] = c
    for side, key, other in (("src", "unpaired_src", "생성"), ("gen", "unpaired_gen", "원본")):
        own = "원본" if side == "src" else "생성"
        for x in A.get(key, []) or []:
            c = checked.get((side, x))
            if c is None:
                tail = "결함 (재확인 안 함)"
            elif c.get("defect"):
                tail = "결함 (재확인: 정말 없음)"
            else:
                tail = f"결함 아님 (재확인: {other}에도 있음)"
            out.append(f"{own} 라벨 ‘{x}’ — {other}에 짝 없음 · {tail}")
    for c in A.get("label_checks", []) or []:            # checked labels the lists above no longer hold
        if c.get("text") not in (A.get("unpaired_src", []) or []) + (A.get("unpaired_gen", []) or []):
            own, other = ("원본", "생성") if c.get("side") == "src" else ("생성", "원본")
            out.append(f"{own} 라벨 ‘{c.get('text')}’ — {other}에 짝 없음 · "
                       + ("결함 (재확인: 정말 없음)" if c.get("defect") else f"결함 아님 (재확인: {other}에도 있음)"))
    thr = A.get("shift_threshold")
    for x in A.get("shifted", []) or []:
        lab = (x.get("labels") or ["?"])[0]
        out.append(f"라벨 ‘{lab}’ 자리 이동 {x.get('displacement', 0):.3g}" + (f" (기준 {thr:g} 넘음)" if thr is not None else ""))
    for s, t in A.get("outside_frame", []) or []:
        out.append(f"라벨 ‘{s}’/‘{t}’ 영역 밖으로 나감")
    return out


def _cell_lines(B: dict) -> list[str]:
    out = []
    if B.get("reference_cells") is not None:
        out.append(f"칸 대응 {B.get('matched_cells', 0)}개 (원본 {B.get('reference_cells')} · 생성 {B.get('candidate_cells')})")
    if B.get("unjudged"):
        out.append(f"판단 불가 (결함 1로 셈): {B.get('reason', '')}".rstrip(": "))
    if B.get("status") == "representation_changed":
        out.append(f"표 ↔ 표 아닌 형태로 바뀜 (결함 {B.get('defects')})")
    for e in B.get("events", []) or []:
        v = ""
        if "answer" in e:
            v = " · 재확인 " + {"true": "맞음", "false": "아님", "unknown": "모름"}.get(e.get("answer"), str(e.get("answer")))
        mark = "" if e.get("defect", True) else " · 결함 아님 (재확인에서 반박)"
        out.append(f"{EVENT.get(e.get('kind'), e.get('kind'))}: 원본 칸 {', '.join(map(str, e.get('reference', [])))}"
                   f" → 생성 칸 {', '.join(map(str, e.get('candidate', [])))}{v}{mark}")
    return out


def m2_units(row: dict) -> list[dict] | None:
    m = row.get("m2")
    if not m or "regions" not in m or m.get("status") == "no_regions":
        return None
    box = _region_boxes(row.get("trace") or {})
    at = lambda side, i: _boxes(box[side][i][:2]) if i in box[side] else []
    units = []

    def add(name, src, gen, a, b):
        parts = {}
        if a:
            parts["A"] = a
        if b:
            parts["B"] = b
        units.append({"n": len(units) + 1, "name": name, "src": src, "gen": gen, "parts": parts, "spots": []})

    for g in m["regions"]:
        A, B = g.get("A", {}), g.get("B", {})
        st = lambda d: UNKNOWN if d.get("unjudged") and not _real(d) else (DEFECT if d.get("defects") else OK)
        add(g.get("role") or g.get("src"), at("src", g.get("src")), at("gen", g.get("gen")),
            {"state": st(A), "lines": _label_lines(A) or ["라벨 모두 짝 맞음"]},
            {"state": st(B), "lines": _cell_lines(B) or ["칸 구조 같음"]})
    for u in m.get("unmatched_src", []):
        line = [f"생성본에서 짝 영역을 못 찾음 → 영역 전체를 결함으로 셈 (라벨 {u.get('weight_A', '?')}개 · 칸 {u.get('weight_B', '?')}개)"]
        add(u.get("role") or u.get("src"), at("src", u.get("src")), [],
            {"state": SRC_ONLY, "lines": line}, {"state": SRC_ONLY, "lines": line})
    for u in m.get("unmatched_gen", []):
        if not isinstance(u, dict):
            continue
        line = [f"원본에서 짝 영역을 못 찾음 → 영역 전체를 결함으로 셈 (라벨 {u.get('weight_A', '?')}개 · 칸 {u.get('weight_B', '?')}개)"]
        add(u.get("role") or u.get("gen"), [], at("gen", u.get("gen")),
            {"state": GEN_ONLY, "lines": line}, {"state": GEN_ONLY, "lines": line})
    for u in m.get("ambiguous", []):
        line = ["생성본의 어느 영역과 짝인지 판단 불가 (결함으로 셈)"]
        add(u.get("role") or u.get("src"), at("src", u.get("src")), [p for x in u.get("gen", []) for p in at("gen", x)],
            {"state": UNKNOWN, "lines": line}, {"state": UNKNOWN, "lines": line})
    for u in m.get("generated_unreadable", []):
        add("생성본에서 읽을 수 없는 곳", [], _boxes((u.get("page"), u.get("bbox"))),
            {"state": DEFECT, "lines": [f"읽을 수 없음: {u.get('reason', '')}"]}, None)
    return units


def _real(d: dict) -> bool:
    """A sub-score block with a defect beyond the one counted for being unjudged."""
    return d.get("defects", 0) - (1 if d.get("unjudged") else 0) > 0


# ------------------------------------------------------------------ M1
def _part_of(sub: str, names: dict) -> str | None:
    inv = {v: k for k, v in names.items()}
    if sub in inv:
        return inv[sub]
    keys = list(names)
    if sub.startswith("A"):
        return keys[0]
    if sub in ("B 구조", "B 스키마"):
        return next((k for k in keys if k == "B_schema"), None)
    if sub == "B 기록":
        return next((k for k in keys if k == "B_instance"), next((k for k in keys if k == "B_schema"), None))
    return None


def m1_units(row: dict, names: dict) -> list[dict] | None:
    if not row.get("m1"):
        return None
    t = row.get("trace") or {}
    sections, states, extra = t.get("sections", []), t.get("section_states", {}), t.get("extra_blocks", [])
    if not sections:
        return None
    fields = m1_report._field_rows(row)
    grouped, singles = m1_report._group(fields)
    defects = m1_report._number(fields, grouped, singles, m1_report._relation_rows(row))
    units, by_sec = [], {}
    for s in sections:
        st = states.get(s["id"], {})
        gen = [b for b in (_box(o.get("page"), o.get("bbox")) for o in st.get("occurrences", [])) if b]
        n_fields = sum(1 for f in fields if f["section"] == s["id"] and f["final"] != "추가")
        state = st.get("state", "")
        where = {"found": "생성본에서 찾음", "merged": "생성본에서 다른 섹션과 합쳐져 있음",
                 "missing": "생성본에서 못 찾음", "unknown": "생성본 위치 불명"}.get(state, state)
        base = [f"섹션 필드 {n_fields}개 · {where}" + (f" ({st['reason']})" if st.get("reason") else "")]
        u = {"n": len(units) + 1, "id": s["id"], "name": s.get("role") or s["id"], "src": _boxes((s.get("page"), s.get("bbox"))),
             "gen": gen, "spots": [], "parts": {k: {"state": SRC_ONLY if state == "missing" else OK, "lines": list(base)}
                                                for k in names}}
        units.append(u)
        by_sec[s["id"]] = u
    for b in extra:
        u = {"n": len(units) + 1, "id": b["id"], "name": b.get("role") or b["id"], "src": [],
             "gen": _boxes((b.get("page"), b.get("bbox"))), "spots": [],
             "parts": {k: {"state": GEN_ONLY, "lines": ["원본 섹션에 대응되지 않는 생성 블록"]} for k in names}}
        units.append(u)
        by_sec[b["id"]] = u
    loose = None
    for d in defects:
        part = _part_of(d.get("sub", ""), names)
        if part is None:
            continue
        u = by_sec.get(d.get("section"))
        if u is None:
            if loose is None:
                loose = {"n": len(units) + 1, "name": "섹션을 알 수 없는 결함", "src": [], "gen": [], "spots": [],
                         "parts": {}}
                units.append(loose)
            u = loose
        p = u["parts"].setdefault(part, {"state": DEFECT, "lines": []})
        if p["state"] == OK:
            p["state"] = DEFECT
        p["lines"].append(f"[{d['num']}] {plain_m1(d.get('text') or d.get('label', ''))}")
        w = d.get("where") or {}
        if w.get("src") or w.get("gen"):
            u["spots"].append({"part": part, "num": d["num"],
                               "src": _boxes((w["src"]["page"], w["src"]["bbox"])) if w.get("src") else [],
                               "gen": _boxes((w["gen"]["page"], w["gen"]["bbox"])) if w.get("gen") else []})
    return units


# ------------------------------------------------------------------ errors
def summarize_error(text: str) -> str:
    """One readable line for an error.txt."""
    t = str(text or "")
    if "max_tokens" in t and ("cut" in t or "truncat" in t):
        stage = re.search(r"([A-Za-z]+_[\w-]+): answer cut", t)
        reason = re.search(r"'reasoning_tokens':\s*(\d+)", t)
        comp = re.search(r"'completion_tokens':\s*(\d+)", t)
        return ("평가 실패: 모델 응답이 최대 토큰에서 잘림"
                + (f" (단계 {stage.group(1)}" if stage else " (")
                + (f", 출력 {int(comp.group(1)):,}토큰" if comp else "")
                + (f" 중 추론 {int(reason.group(1)):,}" if reason else "") + ")").replace(" ()", "")
    first = t.strip().splitlines()[0] if t.strip() else "error.txt 확인"
    return "평가 실패: " + (first[:160] + "…" if len(first) > 160 else first)
