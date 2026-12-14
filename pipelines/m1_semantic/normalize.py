"""Extract a flat comparison row from an m1.json (pipeline output or skill output).

Missing fields become the string "missing_in_output", never 0.
"""
from __future__ import annotations

MISSING = "missing_in_output"


def _get(d, *keys):
    for k in keys:
        if isinstance(d, dict) and k in d:
            return d[k]
    return MISSING


def _count(v):
    if isinstance(v, list):
        return len(v)
    return v


def _f1(c):
    if not isinstance(c, dict):
        return {k: MISSING for k in ("tp", "fp", "fn", "edit_ops", "raw", "score")}
    return {"tp": _count(_get(c, "tp", "TP")), "fp": _count(_get(c, "fp", "FP")),
            "fn": _count(_get(c, "fn", "FN")), "edit_ops": _get(c, "edit_ops"),
            "raw": _get(c, "raw", "raw_score"), "score": _get(c, "score"),
            "unknown": _count(_get(c, "unknown"))}


def row(m1: dict) -> dict:
    A = _get(m1, "M1_A")
    B = _get(m1, "M1_B")
    BS = _get(B, "schema") if isinstance(B, dict) else MISSING
    BI = _get(B, "instance") if isinstance(B, dict) else MISSING
    inst = ({"valid": _count(_get(BI, "valid")), "invalid": _count(_get(BI, "invalid")),
             "unknown": _count(_get(BI, "unknown")), "edit_ops": _get(BI, "edit_ops"),
             "raw": _get(BI, "raw", "raw_score"), "score": _get(BI, "score")}
            if isinstance(BI, dict) else {k: MISSING for k in
                                          ("valid", "invalid", "unknown", "edit_ops", "raw", "score")})
    return {"A": _f1(A), "B_schema": _f1(BS), "B_instance": inst,
            "B": {"raw": _get(B, "raw", "raw_score"), "score": _get(B, "score")},
            "overall": {"score": _get(_get(m1, "overall"), "score"), "defects": _get(_get(m1, "overall"), "defects")},
            "status": _get(m1, "status")}
