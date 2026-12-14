"""Shared scoring rule for M1, M2 and M3: a defect count becomes a score.

score = 1 / (1 + alpha * n), alpha = 1 / first - 1, where `first` is the score of a document with one
defect (config: scoring.first_defect_score). The first defect costs the most and each further defect
costs less: with first = 0.7, n = 0, 1, 2, 3, 5, 10 give 1.00, 0.70, 0.54, 0.44, 0.32, 0.19. The
score never reaches 0, so documents with many defects stay ordered.

There is no "unknown" score. What the evaluator could not settle from the document is counted as a
defect; an evaluator call that failed (API error, malformed answer after retries, truncation) makes
the pair an evaluation error to run again, never a score.
"""
from __future__ import annotations

POLICY = "defect_curve_v1"
DEFAULT_FIRST = 0.7


def alpha(first: float = DEFAULT_FIRST) -> float:
    if not 0 < first < 1:
        raise ValueError(f"scoring.first_defect_score must be between 0 and 1, got {first!r}")
    return 1 / first - 1


def defect_score(n: int, first: float = DEFAULT_FIRST) -> float:
    if n < 0:
        raise ValueError(f"defect count must be >= 0, got {n}")
    return 1 / (1 + alpha(first) * n)


def first_of(cfg: dict | None) -> float:
    """The configured score of one defect (older configs without a scoring section use the default)."""
    return float(((cfg or {}).get("scoring") or {}).get("first_defect_score", DEFAULT_FIRST))


def describe(first: float = DEFAULT_FIRST) -> str:
    """One line for reports: how a defect count maps to a score."""
    pts = ", ".join(f"{n}개 {defect_score(n, first):.2f}" for n in (1, 2, 3, 5, 10))
    return f"점수 = 1/(1+α·결함 수), α={alpha(first):.3f}: 결함 0개 1.00, {pts}"


def summary(parts: dict, first: float = DEFAULT_FIRST) -> dict:
    """Overall score of one metric from its sub-scores' defect counts.

    parts: {sub-score name: defect count}. The overall score is the curve of the summed count; one
    mistake that shows in two sub-scores is counted in both (each sub-score measures its own aspect).
    """
    total = sum(int(n) for n in parts.values())
    return {"score": defect_score(total, first), "defects": total,
            "parts": {k: {"defects": int(n), "score": defect_score(int(n), first)} for k, n in parts.items()}}
