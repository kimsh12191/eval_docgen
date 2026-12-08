"""Deterministic M1 v4.1 aggregation (stage G).

Pure functions only. Implements PREREGISTRATION.md section 3 "코드 규칙 (G)".
No model calls, no I/O.
"""
from __future__ import annotations

import random
from collections import Counter

PENALTY_BASE = 0.95


# ---------------------------------------------------------------- formulas
def capped(raw: float, edit_ops: int) -> float:
    return min(raw, PENALTY_BASE ** edit_ops)


def f1_component(tp: int, fp: int, fn: int) -> dict:
    """A / B_schema: raw=2TP/(2TP+FP+FN), score=min(raw, 0.95^(FP+FN))."""
    den = 2 * tp + fp + fn
    if den == 0:
        return {"tp": 0, "fp": 0, "fn": 0, "edit_ops": 0, "raw": None,
                "score": None, "status": "not_applicable"}
    raw = 2 * tp / den
    ops = fp + fn
    return {"tp": tp, "fp": fp, "fn": fn, "edit_ops": ops, "raw": raw,
            "score": capped(raw, ops)}


def instance_component(valid: int, invalid: int) -> dict:
    """B_instance: raw=valid/(valid+invalid), score=min(raw, 0.95^invalid)."""
    den = valid + invalid
    if den == 0:
        return {"valid": 0, "invalid": 0, "edit_ops": 0, "raw": None,
                "score": None, "status": "not_applicable"}
    raw = valid / den
    return {"valid": valid, "invalid": invalid, "edit_ops": invalid, "raw": raw,
            "score": capped(raw, invalid)}


# ---------------------------------------------------------------- matching
def one_to_one(pairs: list[dict], src_ids: set, cand_ids: set):
    """Split model-proposed correspondences into accepted / unknown.

    Accepted: verdict == equivalent, both ids exist, neither id reused.
    Unknown: verdict unknown, reused ids (D4: node reuse is not allowed, the
    conflict is unresolved), or references to ids that do not exist.
    Returns (accepted list[(s,c)], unknown_src set, unknown_cand set, log).
    """
    log = []
    eq = [p for p in pairs if str(p.get("verdict", "")).lower() == "equivalent"]
    src_use = Counter(p.get("src") for p in eq)
    cand_use = Counter(p.get("cand") for p in eq)
    accepted, unk_s, unk_c = [], set(), set()
    for p in pairs:
        s, c = p.get("src"), p.get("cand")
        v = str(p.get("verdict", "")).lower()
        if v == "incompatible":
            continue
        if s not in src_ids or c not in cand_ids:
            log.append({"pair": [s, c], "reason": "unknown_id"})
            if s in src_ids:
                unk_s.add(s)
            if c in cand_ids:
                unk_c.add(c)
            continue
        if v != "equivalent":
            unk_s.add(s)
            unk_c.add(c)
            continue
        if src_use[s] > 1 or cand_use[c] > 1:
            log.append({"pair": [s, c], "reason": "node_reuse"})
            unk_s.add(s)
            unk_c.add(c)
            continue
        accepted.append((s, c))
    # an id that is both accepted somewhere and unknown elsewhere stays unknown
    accepted = [(s, c) for s, c in accepted if s not in unk_s and c not in unk_c]
    return accepted, unk_s, unk_c, log


def score_A(src_obs: dict, cand_obs: dict, matches: list[dict]) -> dict:
    src_ids = {f["id"] for f in src_obs.get("fields", [])}
    cand_ids = {f["id"] for f in cand_obs.get("fields", [])}
    acc, unk_s, unk_c, log = one_to_one(matches, src_ids, cand_ids)
    ms = {s for s, _ in acc}
    mc = {c for _, c in acc}
    return {
        "matched": acc,
        "missing": sorted(src_ids - ms - unk_s),
        "extra": sorted(cand_ids - mc - unk_c),
        "unknown_src": sorted(unk_s),
        "unknown_cand": sorted(unk_c),
        "log": log,
    }


def _norm_pred(p):
    return str(p or "").strip().lower()


def score_B_schema(src_obs: dict, cand_obs: dict, node_map: list[dict]) -> dict:
    """Transport source edges through ONE consistent node map (prereg 3)."""
    def nodes(obs):
        return ({f["id"] for f in obs.get("fields", [])}
                | {g["id"] for g in obs.get("groups", [])}
                | {r["id"] for r in obs.get("records", [])})

    s_nodes, c_nodes = nodes(src_obs), nodes(cand_obs)
    acc, unk_s, unk_c, log = one_to_one(node_map, s_nodes, c_nodes)
    fmap = dict(acc)
    s_edges = src_obs.get("schema_edges", [])
    c_edges = cand_obs.get("schema_edges", [])
    used = set()
    matched, missing, unknown_e = [], [], []
    for e in s_edges:
        s, t = e.get("source"), e.get("target")
        if s in unk_s or t in unk_s:
            unknown_e.append(e["id"])
            continue
        if s not in fmap or t not in fmap:
            missing.append(e["id"])  # missing prerequisite never cancels edge
            continue
        hit = None
        for ce in c_edges:
            if ce["id"] in used:
                continue
            if (_norm_pred(ce.get("predicate")) == _norm_pred(e.get("predicate"))
                    and ce.get("source") == fmap[s] and ce.get("target") == fmap[t]):
                hit = ce
                break
        if hit is None:
            missing.append(e["id"])
        else:
            used.add(hit["id"])
            matched.append((e["id"], hit["id"]))
    extra, unknown_c = [], []
    for ce in c_edges:
        if ce["id"] in used:
            continue
        if ce.get("source") in unk_c or ce.get("target") in unk_c:
            unknown_c.append(ce["id"])
        else:
            extra.append(ce["id"])
    return {"matched": matched, "missing": missing, "extra": extra,
            "unknown_src": unknown_e, "unknown_cand": unknown_c,
            "node_map": acc, "log": log}


def score_instance(checks: list[dict]) -> dict:
    out = {"valid": [], "invalid": [], "unknown": []}
    for c in checks:
        st = str(c.get("status", "")).lower()
        out[st if st in out else "unknown"].append(c["id"])
    return out


# ---------------------------------------------------------------- verification
def select_propositions(a: dict, b: dict, inst: dict, seed: int, n_controls: int = 3):
    """D7: every proposed defect + n matched A controls (fixed seed)."""
    props = []
    for fid in a["missing"]:
        props.append({"qid": f"A_FN:{fid}", "kind": "field_missing", "target": fid,
                      "expected": "false"})
    for fid in a["extra"]:
        props.append({"qid": f"A_FP:{fid}", "kind": "field_extra", "target": fid,
                      "expected": "false"})
    for eid in b["missing"]:
        props.append({"qid": f"B_FN:{eid}", "kind": "edge_missing", "target": eid,
                      "expected": "false"})
    for eid in b["extra"]:
        props.append({"qid": f"B_FP:{eid}", "kind": "edge_extra", "target": eid,
                      "expected": "false"})
    for cid in inst["invalid"]:
        props.append({"qid": f"I_INV:{cid}", "kind": "instance_invalid", "target": cid,
                      "expected": "true"})
    rng = random.Random(seed)
    pool = sorted(a["matched"])
    for s, c in rng.sample(pool, min(n_controls, len(pool))):
        props.append({"qid": f"CTRL:{s}|{c}", "kind": "control_match",
                      "target": [s, c], "expected": "true"})
    return props


def apply_verification(a: dict, b: dict, inst: dict, props: list[dict], answers: dict):
    """Confirmed (answer == expected) keeps the item; anything else
    (refuted, unknown, missing answer) moves it to unknown. Returns log."""
    log = []
    for p in props:
        ans = str(answers.get(p["qid"], "missing")).lower()
        ok = ans == p["expected"]
        log.append({"qid": p["qid"], "expected": p["expected"], "answer": ans,
                    "final": "confirmed" if ok else "unknown"})
        if ok:
            continue
        k, t = p["kind"], p["target"]
        if k == "field_missing":
            a["missing"].remove(t); a["unknown_src"].append(t)
        elif k == "field_extra":
            a["extra"].remove(t); a["unknown_cand"].append(t)
        elif k == "edge_missing":
            b["missing"].remove(t); b["unknown_src"].append(t)
        elif k == "edge_extra":
            b["extra"].remove(t); b["unknown_cand"].append(t)
        elif k == "instance_invalid":
            inst["invalid"].remove(t); inst["unknown"].append(t)
        elif k == "control_match":
            pair = tuple(t)
            if pair in a["matched"]:
                a["matched"].remove(pair)
                a["unknown_src"].append(pair[0]); a["unknown_cand"].append(pair[1])
    return log


# ---------------------------------------------------------------- final result
def _component_with_null(core: dict, n_unknown: int, ambiguous: bool) -> dict:
    out = dict(core)
    out["unknown"] = n_unknown
    out["ambiguous"] = ambiguous
    # sensitivity: unknowns excluded (already excluded from counts)
    out["sens_raw"], out["sens_score"] = core.get("raw"), core.get("score")
    if core.get("status") == "not_applicable" and n_unknown == 0 and not ambiguous:
        return out
    if n_unknown > 0 or ambiguous:  # D8 main rule
        out["raw"], out["score"], out["status"] = None, None, "unknown"
    else:
        out.setdefault("status", "complete")
    return out


def finalize(a: dict, b: dict, inst: dict, ambiguous_components: set) -> dict:
    A = _component_with_null(
        f1_component(len(a["matched"]), len(a["extra"]), len(a["missing"])),
        len(a["unknown_src"]) + len(a["unknown_cand"]), "A" in ambiguous_components)
    BS = _component_with_null(
        f1_component(len(b["matched"]), len(b["extra"]), len(b["missing"])),
        len(b["unknown_src"]) + len(b["unknown_cand"]), "B_schema" in ambiguous_components)
    BI = _component_with_null(
        instance_component(len(inst["valid"]), len(inst["invalid"])),
        len(inst["unknown"]), "B_instance" in ambiguous_components)
    BI_na = BI.get("status") == "not_applicable"
    if BS.get("status") == "not_applicable":
        B_raw = B_score = None
    elif BI_na:
        B_raw, B_score = BS["raw"], BS["score"]
    elif BS["score"] is None or BI["score"] is None:
        B_raw = B_score = None
    else:
        B_raw, B_score = min(BS["raw"], BI["raw"]), min(BS["score"], BI["score"])
    defects = (A.get("fp", 0) + A.get("fn", 0) + BS.get("fp", 0) + BS.get("fn", 0)
               + BI.get("invalid", 0))
    nulls = any(c["score"] is None and c.get("status") != "not_applicable"
                for c in (A, BS, BI))
    status = "fail" if defects else ("unknown" if nulls else "pass")
    return {"metric_id": "M1_semantic_v4_1", "scoring_policy": "edit_cap_p05_v1",
            "penalty_base": PENALTY_BASE, "M1_A": A,
            "M1_B": {"raw": B_raw, "score": B_score, "schema": BS, "instance": BI},
            "status": status, "score": None}
