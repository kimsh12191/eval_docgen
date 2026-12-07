"""Replay the scoped counts used in technical_report/v0/m1_report.md."""

import json
from pathlib import Path


PACK = (Path(__file__).resolve().parents[2] / "experiments" / "EVALUATION"
        / "m1_gpt_v4" / "validation_pack")


def ratio(numerator, denominator, edits):
    raw = numerator / denominator
    return {"raw": raw, "adjusted": min(raw, 0.95**edits), "edit_ops": edits}


def inventory(counts):
    tp, fp, fn = (counts[k] for k in ("tp", "fp", "fn"))
    raw = ratio(2 * tp, 2 * tp + fp + fn, fp + fn)
    historical = counts.get("f1", counts.get("score"))
    if historical is not None and abs(raw["raw"] - historical) > 1e-12:
        raise ValueError(f"Stored inventory score disagrees with {counts}")
    return {"tp": tp, "fp": fp, "fn": fn, **raw}


def closed_counts(bounds):
    if bounds["low"] != bounds["high"]:
        raise ValueError("Cannot replay an incomplete observation as a point score")
    return bounds["low"]


def main():
    key = json.loads((PACK / "reference_only/case_key.json").read_text(encoding="utf-8"))
    cases = {case["case_id"]: case["prior"] for case in key["cases"]}

    # Fresh visual inventory limited to the Remarks box in both invoice renders.
    remarks_e1 = {"delivery terms", "payment terms", "country of origin"}
    remarks_c0 = remarks_e1 | {"contract number"}
    rows = {}
    for label, source, candidate in (
        ("invoice_E1_to_C0", remarks_e1, remarks_c0),
        ("invoice_C0_to_E1", remarks_c0, remarks_e1),
    ):
        counts = {"tp": len(source & candidate), "fp": len(candidate - source),
                  "fn": len(source - candidate)}
        rows[label] = {"A": inventory(counts)}

    for case_id in ("C0044", "C0045", "C0043", "C0023", "C0014"):
        saved = cases[case_id]["scores"]
        rows[case_id] = {
            "A": inventory(closed_counts(saved["A"])),
            "B_schema": inventory(closed_counts(saved["B"])),
        }

    for case_id in ("C0036", "C0033", "C0027", "C0009"):
        rows[case_id] = {"A": inventory(cases[case_id]["A"])}

    for case_id in ("C0042", "C0001", "C0039", "C0026"):
        saved = cases[case_id]["B_instance"]
        valid, invalid = saved["valid"], saved["invalid"]
        if saved["unknown"]:
            raise ValueError("Cannot replay an incomplete instance observation")
        scores = ratio(valid, valid + invalid, invalid)
        if abs(scores["raw"] - saved["score"]) > 1e-12:
            raise ValueError(f"Stored instance score disagrees with {case_id}")
        rows[case_id] = {"B_instance": {"valid": valid, "invalid": invalid, **scores}}

    generated = [
        case for case in key["cases"]
        if case["cohort"] == "main" and case["kind"] == "model_generation"
    ]
    print(json.dumps({
        "scoped_replay": rows,
        "historical_generated_pairs": len(generated),
        "with_recorded_unknown": sum(bool(case["prior"].get("unknown")) for case in generated),
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
