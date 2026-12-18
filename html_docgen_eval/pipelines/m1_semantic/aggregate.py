"""Deterministic M1 aggregation (stage G).

Pure functions only. Rules are listed in README.md ("집계 규칙").
No model calls, no I/O.

Scoring (common/scoring.py): each component's score comes from its defect count alone,
score = 1/(1+alpha*n). raw (F1) is kept as a diagnostic. Nothing stays unknown:
whatever the readers could not settle becomes a proposed defect, verification decides it, and an
unsettled verification keeps the defect.
"""
from __future__ import annotations

import random
from collections import Counter

from ..common.scoring import DEFAULT_FIRST, POLICY, defect_score, summary

METRIC_ID = "M1_extraction_schema_v7"


# ---------------------------------------------------------------- formulas
def f1_component(tp: int, fp: int, fn: int, first: float = DEFAULT_FIRST) -> dict:
    """A / B_schema: defects = FP+FN, score = defect_score(defects); raw = 2TP/(2TP+FP+FN)."""
    den = 2 * tp + fp + fn
    ops = fp + fn
    out = {"tp": tp, "fp": fp, "fn": fn, "edit_ops": ops, "raw": 2 * tp / den if den else None,
           "score": defect_score(ops, first)}
    if den == 0:
        out["status"] = "not_applicable"       # nothing on either side: no defect, nothing compared
    return out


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
                | {g["id"] for g in obs.get("groups", [])})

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
            missing.append(e["id"])  # verify before excluding dependent edges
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


# ---------------------------------------------------------------- unknown -> proposed defect
def unknowns_to_claims(a: dict, b: dict) -> dict:
    """What the readers left unsettled becomes a proposed defect for verification to decide:
    an unsettled source field or relation is proposed missing, an unsettled candidate field or
    relation extra. Returns what was moved (for the trace)."""
    moved = {"A_missing": list(a["unknown_src"]), "A_extra": list(a["unknown_cand"]),
             "B_missing": list(b["unknown_src"]), "B_extra": list(b["unknown_cand"])}
    a["missing"] = sorted(set(a["missing"]) | set(a["unknown_src"]))
    a["extra"] = sorted(set(a["extra"]) | set(a["unknown_cand"]))
    b["missing"] = b["missing"] + [e for e in b["unknown_src"] if e not in b["missing"]]
    b["extra"] = b["extra"] + [e for e in b["unknown_cand"] if e not in b["extra"]]
    a["unknown_src"], a["unknown_cand"], b["unknown_src"], b["unknown_cand"] = [], [], [], []
    return moved


# ---------------------------------------------------------------- verification
def select_propositions(a: dict, b: dict, seed: int, n_controls: int = 3):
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
    rng = random.Random(seed)
    pool = sorted(a["matched"])
    for s, c in rng.sample(pool, min(n_controls, len(pool))):
        props.append({"qid": f"CTRL:{s}|{c}", "kind": "control_match",
                      "target": [s, c], "expected": "true"})
    return props


def _answer(raw) -> tuple[str, str]:
    if isinstance(raw, dict):
        return str(raw.get("answer", "unknown")).strip().lower(), str(raw.get("evidence") or "")
    return str(raw if raw is not None else "unknown").strip().lower(), ""


def apply_verification(a: dict, b: dict, props: list[dict], answers: dict):
    """Verification is the final judge of each proposition.

    A proposed defect that verification confirms, or cannot settle ("unknown"), stays a defect.
    A refuted one is not a defect: a field proposed missing is matched to the candidate field
    "g:<id>", a relation proposed missing is matched, and a
    proposed extra is dropped. A refuted control removes the match and counts the source field
    missing. answers: qid -> "true"|"false"|"unknown" or {"answer", "evidence"}. Returns the log."""
    log = []
    for p in props:
        ans, evidence = _answer(answers.get(p["qid"]))
        k, t = p["kind"], p["target"]
        refuted = ans in ("true", "false") and ans != p["expected"]
        if k == "control_match":
            final = "defect" if ans != "true" else "match"
        else:
            final = "not_defect" if refuted else "defect"
        raw = answers.get(p["qid"])
        log.append({"qid": p["qid"], "kind": k, "target": t, "text": p.get("text", ""),
                    "expected": p["expected"], "answer": ans, "evidence": evidence, "final": final,
                    "where": raw.get("where") if isinstance(raw, dict) else None})
        if k == "control_match":
            pair = tuple(t)
            if final == "defect" and pair in a["matched"]:
                a["matched"].remove(pair)
                a["missing"].append(pair[0])
            continue
        if not refuted:
            continue
        if k == "field_missing":
            a["missing"].remove(t); a["matched"].append((t, f"g:{t}"))
        elif k == "field_extra":
            a["extra"].remove(t)
        elif k == "edge_missing":
            b["missing"].remove(t); b["matched"].append((t, f"g:{t}"))
        elif k == "edge_extra":
            b["extra"].remove(t)
    return log


# ---------------------------------------------------------------- final result
def reconcile_schema(a: dict, b: dict, src: dict, cand: dict) -> None:
    """After verification, score relations on shared fields only. Keep the original edge IDs."""
    source = {e["id"]: e for e in src["schema_edges"]}
    target = {e["id"]: e for e in cand["schema_edges"]}
    missing = set(a["missing"])
    extra = set(a["extra"])
    # A control can be overturned even when its candidate edge was initially matched.
    extra.update(c for s, c in b["node_map"] if s in missing)
    def dependent(edge, ids):
        return edge["source"] in ids or edge["target"] in ids

    b["dependent_missing"] = [i for i in b["missing"] if dependent(source[i], missing)]
    b["dependent_extra"] = [i for i in b["extra"] if dependent(target[i], extra)]
    b["missing"] = [i for i in b["missing"] if i not in b["dependent_missing"]]
    b["extra"] = [i for i in b["extra"] if i not in b["dependent_extra"]]
    b["matched"] = [(s, c) for s, c in b["matched"] if not dependent(source[s], missing)]
    mapping = dict(a["matched"])
    b["changed"] = []
    # Only collapse unambiguous substitutions of one owner/qualifier for another.
    for i in list(b["missing"]):
        edge = source[i]
        if edge["predicate"] not in ("belongs_to", "qualified_by") or edge["source"] not in mapping:
            continue
        def same(e, node):
            return e["source"] == node and e["predicate"] == edge["predicate"]
        candidates = [j for j in b["extra"] if same(target[j], mapping[edge["source"]])]
        if len(candidates) == 1 and sum(same(source[j], edge["source"]) for j in b["missing"]) == 1:
            b["changed"].append((i, candidates[0]))
            b["missing"].remove(i)
            b["extra"].remove(candidates[0])


def finalize(a: dict, b: dict, first: float = DEFAULT_FIRST) -> dict:
    """Scores from the defect counts left after verification; verdict pass only with no defect."""
    leftover = [key for part in (a, b) for key in ("unknown_src", "unknown_cand") if part.get(key)]
    if leftover:
        raise ValueError(f"unsettled items left after verification: {leftover}")
    A = f1_component(len(a["matched"]), len(a["extra"]), len(a["missing"]), first)
    BS = f1_component(len(b["matched"]), len(b["extra"]), len(b["missing"]), first)
    A["extensions"] = len(a["extra"])
    A["score"] = defect_score(A["fn"], first)
    changes = len(b.get("changed", []))
    BS["changes"] = changes
    BS["edit_ops"] += changes
    BS["score"] = defect_score(BS["edit_ops"], first)
    if changes:
        BS.pop("status", None)
        BS["raw"] = 2 * BS["tp"] / (2 * BS["tp"] + BS["fp"] + BS["fn"] + 2 * changes)
    overall = summary({"A": A["fn"], "B_schema": BS["edit_ops"]}, first)
    return {"metric_id": METRIC_ID, "scoring_policy": POLICY, "first_defect_score": first,
            "defects": overall["defects"], "overall": overall, "M1_A": A,
            "M1_B": {"schema": BS},
            "status": "fail" if overall["defects"] else "pass"}
