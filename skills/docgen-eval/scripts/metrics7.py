"""Current document-generation evaluation (docs/metrics.md).
M1/M2/M3/M5/M7 retain their U2 formulas; M4/M6 use dedicated current calculators. Python stdlib (+numpy only for set-level Vendi).

Inputs are reader JSON (schema_version 1, see ../references/reader_prompt.md), an optional generator render manifest
({"fields":[{"id","value","page","bbox"}]}) and optional box reads ({"boxes":[{"id","text"}]}) produced by
../references/box_reader_prompt.md. Nothing here renders or executes HTML.
"""
import copy
import math
import re
import statistics
import unicodedata
from schema import index, validate

NEAR_CER = 0.2


# ---------------------------------------------------------------- value helpers
def norm(v):
    return " ".join(unicodedata.normalize("NFKC", v or "").split())


def fkey(v):
    """Format-insensitive key: drop spaces and separators used by numbers, dates and phones."""
    return re.sub(r"[\s,.\-/:()·~]", "", norm(v)).lower()


def lev(a, b):
    if a == b:
        return 0
    prev = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        cur = [i]
        for j, y in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (x != y)))
        prev = cur
    return prev[-1]


def cer(exp, got):
    return lev(exp, got) / max(1, len(exp))


def classify_value(exp, got, others):
    """exp: expected string, got: read field dict or None, others: expected values of the OTHER fields."""
    if got is None:
        return "missing_field"
    if got["state"] == "unreadable":
        return "unreadable"
    if got["state"] == "empty" or not norm(got.get("value")):
        return "value_missing"
    g, e = norm(got["value"]), norm(exp)
    if g == e:
        return "correct"
    if fkey(g) == fkey(e):
        return "format_equiv"
    if any(fkey(g) == fkey(o) and fkey(o) != fkey(e) for o in others):
        return "binding_error"
    if cer(fkey(e), fkey(g)) <= NEAR_CER:
        return "near"
    return "altered"


def center(b):
    return ((b[0] + b[2]) / 2, (b[1] + b[3]) / 2)


# ---------------------------------------------------------------- M1 field preservation
def _unknown_fields(ref, cand):
    a, b = index(ref["fields"]), index(cand["fields"])
    done = set(cand.get("complete_regions") or [])
    unk = set(cand["unknown_ids"]["fields"])
    if not cand["complete"]["fields"]:
        unk |= {i for i in a if i not in b and a[i].get("region") not in done}
    return unk


def field_preservation(ref, cand):
    a, b = index(ref["fields"]), index(cand["fields"])
    unk = _unknown_fields(ref, cand) & set(a)
    present = sorted(i for i in a if i in b and i not in unk)
    missing = sorted(i for i in a if i not in b and i not in unk)
    extra = sorted(i for i in b if i not in a)
    n = len(a)
    lower, upper = len(present) / n if n else None, (len(present) + len(unk)) / n if n else None
    if not n:
        score = None
    elif not unk:
        score = lower
    elif len(unk) / n <= 0.05:
        score = (lower + upper) / 2
    else:
        score = None
    precision = len(present) / (len(present) + len(extra)) if present or extra else None
    f1 = 2 * score * precision / (score + precision) if score and precision else (0.0 if score == 0 else None)
    return {"score": score, "recall_lower": lower, "recall_upper": upper, "precision": precision, "f1": f1,
            "expected": n, "present": len(present), "missing": missing, "unknown": sorted(unk), "extra": extra,
            "required_missing": [i for i in missing if a[i].get("required")]}


# ---------------------------------------------------------------- M2 field-value relation
OK_REL = ("correct", "format_equiv", "near")


def relation(ref, cand):
    a, b = index(ref["fields"]), index(cand["fields"])
    unk = _unknown_fields(ref, cand)
    filled = {i: x["value"] for i, x in a.items() if x["state"] == "filled"}
    if not filled:
        return {"status": "not_applicable", "score": None, "reason": "no filled reference values (blank form); "
                "measure on a value-injected instance"}
    cats, per = {}, {}
    for i, v in filled.items():
        if i in unk:
            c = "unknown"
        else:
            c = classify_value(v, b.get(i), [o for j, o in filled.items() if j != i])
        per[i] = c
        cats.setdefault(c, []).append(i)
    compared = [i for i, c in per.items() if c not in ("missing_field", "unreadable", "unknown")]
    ok = [i for i in compared if per[i] in OK_REL]
    usable = [i for i, c in per.items() if c in ("correct", "format_equiv")]
    return {"status": "compared", "score": len(ok) / len(compared) if compared else None,
            "compared": len(compared), "filled_expected": len(filled),
            "binding_errors": sorted(cats.get("binding_error", [])),
            "kie_usable_rate": len(usable) / len(filled),
            "categories": {k: len(v) for k, v in sorted(cats.items())},
            "failed": {i: c for i, c in per.items() if c in ("binding_error", "altered", "value_missing")}}


# ---------------------------------------------------------------- M7 annotation consistency
def box_class(value, text):
    v, t = fkey(value), fkey(text or "")
    if t == v:
        return "ok"
    if not t:
        return "hidden"
    if t in v or (len(t) >= 2 and v.startswith(t[:max(2, len(t) - 1)])) or cer(v, t) <= NEAR_CER and len(t) < len(v):
        return "partial"
    return "mismatch"


def iou(a, b):
    x = max(0, min(a[2], b[2]) - max(a[0], b[0])) * max(0, min(a[3], b[3]) - max(a[1], b[1]))
    u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - x
    return x / u if u > 0 else 0.0


def annotation(manifest, boxes, read=None):
    """(i) visibility: the annotated value is legible inside its annotated box (box read);
    (ii) semantics (if an independent full-page read is given): the reader, finding that field ID by its printed
    label, sees the same value (format-insensitive) or the same place (IoU>=0.3)."""
    reads = {x["id"]: x.get("text") for x in boxes["boxes"]} if boxes else {}
    rf = index(read["fields"]) if read else {}
    per = {}
    for f in manifest["fields"]:
        if not norm(f.get("value")):
            continue
        i = f["id"]
        c = "unread" if i not in reads else box_class(f["value"], reads[i])
        if c == "ok" and read is not None:
            y = rf.get(i)
            if y is None or y["state"] == "unreadable":
                c = "ok_unverified"
            elif not (fkey(y.get("value") or "") == fkey(f["value"]) or iou(y["bbox"], f["bbox"]) >= 0.3):
                c = "semantic_mismatch"
        per[i] = c
    judged = {i: c for i, c in per.items() if c != "unread"}
    cats = {}
    for i, c in judged.items():
        cats.setdefault(c, []).append(i)
    good = len(cats.get("ok", [])) + len(cats.get("ok_unverified", []))
    return {"score": good / len(judged) if judged else None, "annotated": len(per),
            "judged": len(judged), "categories": {k: len(v) for k, v in cats.items()},
            "failed": {i: c for i, c in judged.items() if not c.startswith("ok")}}


# ---------------------------------------------------------------- M3 robustness
def robustness(conditions):
    """conditions: [{"name", "baseline": (manifest, boxes), "stress": (manifest, boxes)}] for ONE template."""
    if not conditions:
        return {"status": "not_run", "score": None}
    out = []
    for c in conditions:
        base = annotation(*c["baseline"])
        st = annotation(*c["stress"])
        ok_base = {i for i in (set(base["failed"]) ^ set()) }
        base_ok = {f["id"] for f in c["baseline"][0]["fields"] if norm(f.get("value"))} - set(base["failed"])
        st_fail = set(st["failed"])
        stress_ids = {f["id"] for f in c["stress"][0]["fields"] if norm(f.get("value"))}
        surv_ids = base_ok & stress_ids
        survived = [i for i in surv_ids if i not in st_fail]
        out.append({"name": c["name"], "baseline_ok_rate": base["score"], "stress_ok_rate": st["score"],
                    "survival": len(survived) / len(surv_ids) if surv_ids else None,
                    "broken": sorted(surv_ids - set(survived)), "stress_failure_kinds": st["categories"]})
    vals = [x["survival"] for x in out if x["survival"] is not None]
    base_bad = any((x["baseline_ok_rate"] or 0) < 0.9 for x in out)
    return {"status": "baseline_failed" if base_bad else "compared", "score": min(vals) if vals else None,
            "mean": statistics.mean(vals) if vals else None, "conditions": out}


# ---------------------------------------------------------------- M5 layout helpers


def kendall_distance(ra, rb):
    """ra, rb: lists of the same ids in two orders."""
    pos = {k: i for i, k in enumerate(rb)}
    seq = [pos[k] for k in ra]
    n = len(seq)
    if n < 2:
        return None
    disc = sum(seq[i] > seq[j] for i in range(n) for j in range(i + 1, n))
    return disc / (n * (n - 1) / 2)


def fit_similarity(P, Q):
    """least-squares s, t with s*P + t ~ Q (uniform scale + translation)."""
    n = len(P)
    pm = (sum(p[0] for p in P) / n, sum(p[1] for p in P) / n)
    qm = (sum(q[0] for q in Q) / n, sum(q[1] for q in Q) / n)
    num = sum((p[0] - pm[0]) * (q[0] - qm[0]) + (p[1] - pm[1]) * (q[1] - qm[1]) for p, q in zip(P, Q))
    den = sum((p[0] - pm[0]) ** 2 + (p[1] - pm[1]) ** 2 for p in P)
    s = num / den if den > 1e-12 else 1.0
    return s, (qm[0] - s * pm[0], qm[1] - s * pm[1])


def residuals(P, Q):
    if len(P) < 2:
        return [0.0] * len(P)
    s, t = fit_similarity(P, Q)
    return [math.hypot(s * p[0] + t[0] - q[0], s * p[1] + t[1] - q[1]) for p, q in zip(P, Q)]


# ---------------------------------------------------------------- M5 diversity
def _coords(read, manifest):
    if manifest:
        return {f["id"]: (f["page"], center(f["bbox"])) for f in manifest["fields"]}, "manifest"
    return {f["id"]: (f["page"], center(f["bbox"])) for f in read["fields"]}, "reader_bbox"


def _reading_order(ids, co):
    return sorted(ids, key=lambda i: (co[i][0], round(co[i][1][1] / 0.012), co[i][1][0]))


def layout_distance(read_a, read_b, man_a=None, man_b=None, ref_ids=None):
    ca, src_a = _coords(read_a, man_a)
    cb, src_b = _coords(read_b, man_b)
    fa, fb = index(read_a["fields"]), index(read_b["fields"])
    common = sorted(i for i in fa if i in fb and i in ca and i in cb and (ref_ids is None or i in ref_ids)
                    and fa[i]["state"] != "unreadable" and fb[i]["state"] != "unreadable")
    if len(common) < 3:
        return {"status": "insufficient_common_fields", "score": None}
    region = {i: fa[i].get("region") for i in common}
    pages = sorted({ca[i][0] for i in common})
    glob, local, blocks = [], [], []
    for pg in pages:
        ids = [i for i in common if ca[i][0] == pg and cb[i][0] == pg]
        glob += [min(1, r / 0.25) for r in residuals([ca[i][1] for i in ids], [cb[i][1] for i in ids])]
        groups = {}
        for i in ids:
            groups.setdefault(region[i], []).append(i)
        for g, gi in groups.items():
            local += [min(1, r / 0.25) for r in residuals([ca[i][1] for i in gi], [cb[i][1] for i in gi])]
        cents = [(tuple(statistics.mean(ca[i][1][k] for i in gi) for k in (0, 1)),
                  tuple(statistics.mean(cb[i][1][k] for i in gi) for k in (0, 1))) for gi in groups.values()]
        if len(cents) >= 2:
            blocks += [min(1, r / 0.25) for r in residuals([c[0] for c in cents], [c[1] for c in cents])]
    moved_page = sum(ca[i][0] != cb[i][0] for i in common) / len(common)
    kd = kendall_distance(_reading_order(common, ca), _reading_order(common, cb))
    comp = {"field_local": statistics.mean(local) if local else 0.0, "field_global": statistics.mean(glob) if glob else 0.0,
            "block": statistics.mean(blocks) if blocks else 0.0, "order": kd or 0.0, "page_moves": moved_page}
    main = {k: comp[k] for k in ("field_local", "block", "order")}
    return {"status": "compared", "score": max(main.values()), "mean": statistics.mean(main.values()),
            "components": comp, "common_fields": len(common), "coord_source": [src_a, src_b]}


def diversity(ref, a, b, input_a, input_b, man_a=None, man_b=None, gate=0.95, annot_a=None, annot_b=None):
    if not input_a or input_a != input_b:
        return {"status": "different_or_missing_input", "score": None}
    # round 2: manifest coordinates are only trusted when the annotation agrees with the image (M7)
    if man_a is not None or man_b is not None:
        for name, sc in (("a", annot_a), ("b", annot_b)):
            if sc is not None and sc < gate:
                return {"status": f"annotation_gate_failed_{name}", "score": None, "M7": sc}
    for name, d in (("a", a), ("b", b)):
        fp, rel = field_preservation(ref, d), relation(ref, d)
        if (fp["score"] or 0) < gate or (rel.get("binding_errors") or []):
            return {"status": f"quality_gate_failed_{name}", "score": None, "field": fp["score"],
                    "binding_errors": rel.get("binding_errors")}
    out = layout_distance(a, b, man_a, man_b, ref_ids=set(index(ref["fields"])))
    if out["score"] is not None:
        out["coverage"] = out["common_fields"] / len(ref["fields"])
    return out


def set_diversity(dist_matrix):
    """dist_matrix: square list of pairwise layout distances among N same-input generations."""
    n = len(dist_matrix)
    if n < 2:
        return {"status": "need_two", "score": None}
    pairs = [dist_matrix[i][j] for i in range(n) for j in range(i + 1, n)]
    nn = [min(dist_matrix[i][j] for j in range(n) if j != i) for i in range(n)]
    try:
        import numpy as np
        K = 1 - np.array(dist_matrix, dtype=float)
        ev = np.clip(np.linalg.eigvalsh(K / n), 1e-12, None)
        vendi = float(np.exp(-(ev * np.log(ev)).sum()))
    except Exception:
        vendi = None
    return {"mean_pairwise": statistics.mean(pairs), "min_nearest": min(nn), "vendi": vendi, "n": n}


# ---------------------------------------------------------------- free-read alignment (no catalog)
def lkey(label):
    s = unicodedata.normalize("NFKC", label or "")
    s = re.sub(r"\(.*?\)|[A-Za-z]|[\s:·./]", "", s)
    return s


def align_free(ref, free):
    """Assign reference IDs to a catalog-free read by label key, in reading order (LCS); unmatched -> extra:."""
    ra = sorted(ref["fields"], key=lambda x: (x["page"], center(x["bbox"])[1], center(x["bbox"])[0]))
    fb = sorted(free["fields"], key=lambda x: (x["page"], center(x["bbox"])[1], center(x["bbox"])[0]))
    A, B = [lkey(x["label"]) for x in ra], [lkey(x.get("label")) for x in fb]
    n, m = len(A), len(B)
    L = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n - 1, -1, -1):
        for j in range(m - 1, -1, -1):
            L[i][j] = L[i + 1][j + 1] + 1 if A[i] and A[i] == B[j] else max(L[i + 1][j], L[i][j + 1])
    i = j = 0
    mapping = {}
    while i < n and j < m:
        if A[i] and A[i] == B[j]:
            mapping[j] = ra[i]["id"]; i += 1; j += 1
        elif L[i + 1][j] >= L[i][j + 1]:
            i += 1
        else:
            j += 1
    out = dict(free)
    out["fields"] = []
    for j, x in enumerate(fb):
        y = dict(x)
        y["id"] = mapping.get(j, "extra:" + str(x["id"]))
        out["fields"].append(y)
    return out


# ---------------------------------------------------------------- reconcile (u2 round 2, post hoc)
ROW = re.compile(r"^(.*?)\.(\d+)\.([^.#]+)$")


def reconcile(ref, cand):
    """Make a catalog read comparable before scoring. Added after round 1 (docs/u2_paper.md §5).
    (a) repeated rows (ids prefix.N.suffix): readers number surviving rows by position, so a deleted or inserted
        row shifts every later ID. Align candidate rows to reference rows by the number of equal cell values
        (ties keep the same index); a mis-bound cell still disagrees inside its aligned row.
    (b) composite slots: one visible slot holding two reference fields ("A / B"). If a read value equals the
        concatenation of its own expected value and that of a field the reader omitted, split it."""
    cand = copy.deepcopy(cand)
    a, b = index(ref["fields"]), index(cand["fields"])
    log = {"row_remap": {}, "composite": []}
    groups = {}
    for i in a:
        m = ROW.match(i)
        if m:
            groups.setdefault(m[1], {}).setdefault(m[2], {})[m[3]] = i
    rename = {}
    for prefix, rrows in groups.items():
        crows = {}
        for i in b:
            m = ROW.match(i)
            if m and m[1] == prefix:
                crows.setdefault(m[2], {})[m[3]] = i
        pairs = []
        for cn, cr in crows.items():
            for rn, rr in rrows.items():
                sc = sum(1 for suf, cid in cr.items() if suf in rr and fkey(b[cid].get("value") or "")
                         and fkey(b[cid]["value"]) == fkey(a[rr[suf]]["value"]))
                pairs.append((sc, cn == rn, cn, rn))
        pairs.sort(reverse=True)
        used_c, used_r, mapping = set(), set(), {}
        for sc, same, cn, rn in pairs:
            if cn in used_c or rn in used_r or (sc == 0 and not same):
                continue
            mapping[cn] = rn; used_c.add(cn); used_r.add(rn)
        for cn in crows:
            if cn not in mapping:
                mapping[cn] = cn if cn not in used_r else None
        for cn, rn in mapping.items():
            for suf, cid in crows[cn].items():
                new = f"{prefix}.{rn}.{suf}" if rn is not None else f"extra:{cid}"
                if new != cid:
                    rename[cid] = new
        if any(cn != rn for cn, rn in mapping.items()):
            log["row_remap"][prefix] = {cn: rn for cn, rn in mapping.items() if cn != rn}
    if rename:
        for f in cand["fields"]:
            f["id"] = rename.get(f["id"], f["id"])
        cand["unknown_ids"]["fields"] = [rename.get(i, i) for i in cand["unknown_ids"]["fields"]]
        b = index(cand["fields"])
    filled = {i: x["value"] for i, x in a.items() if x["state"] == "filled"}
    unk = set(cand["unknown_ids"]["fields"])
    for i, y in list(b.items()):
        if i not in filled or y["state"] != "filled" or fkey(y["value"]) == fkey(filled[i]):
            continue
        for j, vj in filled.items():
            if j == i or (j in b and j not in unk):
                continue
            if fkey(y["value"]) in (fkey(filled[i]) + fkey(vj), fkey(vj) + fkey(filled[i])):
                y["value"] = filled[i]
                cand["fields"].append(dict(y, id=j, value=vj, label=a[j].get("label", j)))
                cand["unknown_ids"]["fields"] = [u for u in cand["unknown_ids"]["fields"] if u != j]
                log["composite"].append([i, j])
                b = index(cand["fields"])
                break
    if log["composite"] and not cand["unknown_ids"]["fields"] and not cand["complete"]["fields"]:
        cand["complete"]["fields"] = True
        log["completed_by_composite"] = True
    return cand, log


# ---------------------------------------------------------------- all
def score_all(ref, cand, manifest=None, boxes=None, stress=None, *,
              m4_reference=None, m4_candidate=None, damage_evidence=None,
              m6_reference=None, m6_candidate=None):
    """Score current metrics. Missing independent structure reads remain unmeasured."""
    if (m4_reference is None) != (m4_candidate is None):
        raise ValueError("M4 requires both reference and candidate grid reads")
    if (m6_reference is None) != (m6_candidate is None):
        raise ValueError("M6 requires both reference and candidate layout reads")
    if damage_evidence is not None and m4_reference is None:
        raise ValueError("Damage evidence requires M4 grid reads")
    validate(ref, True)
    validate(cand)
    from m4_geometry import score_bundle
    from m6_layout import compare_documents
    m4 = (score_bundle(m4_reference, m4_candidate, damage_evidence)
          if m4_reference is not None else
          {"metric": "M4_topology_geometry_v1", "status": "not_run", "score": None,
           "validated": False, "reason": "Independent M4 grid reads required"})
    m6 = (compare_documents(m6_reference, m6_candidate)
          if m6_reference is not None else
          {"metric": "M6_typed_layout_iou_v1", "status": "not_run", "score": None,
           "validated": False, "reason": "Independent M6 layout reads required"})
    return {"M1_field_preservation": field_preservation(ref, cand), "M2_relation": relation(ref, cand),
            "M3_robustness": robustness(stress or []),
            "M4_table_structure": m4, "M6_document_structure": m6,
            "M7_annotation": annotation(manifest, boxes, cand) if manifest and boxes else {"status": "not_run", "score": None},
            "M5_diversity": {"status": "no_peer", "score": None}}
