"""Count each contrast by source document and omit scanned values from the exported JSON."""

import argparse
import json
from collections import Counter
from pathlib import Path

from fidelity import norm


def summarize(scans, stress, grids):
    stats = {
        name: Counter()
        for name in (
            "field_drop",
            "field_blank",
            "layout_translation",
            "layout_blocks",
            "swap_oracle",
            "swap_cropped",
            "swap_full_page",
        )
    }
    for doc in scans:
        layout = doc["layout"]
        for kind, lower, upper in (("translation", 0, 0.01), ("blocks", 0.15, 1)):
            value = (layout.get(kind) or {}).get("score")
            status = (
                "abstained"
                if value is None
                else "passed"
                if lower <= value <= upper
                else "failed"
            )
            stats["layout_" + kind][status] += 1
        cases = doc.get("cases", {})
        if not cases:
            stats["field_drop"]["no_eligible_pair"] += 1
            stats["field_blank"]["no_eligible_pair"] += 1
        else:
            target = doc["target"]
            for name, wanted in (("drop", False), ("blank", True)):
                if target not in cases["base"]["found"]:
                    status = "baseline_unread"
                else:
                    status = (
                        "passed"
                        if (target in cases[name]["found"]) == wanted
                        else "failed"
                    )
                stats["field_" + name][status] += 1
        if "swap" not in cases:
            for m in ("oracle", "cropped", "full_page"):
                stats["swap_" + m]["no_eligible_pair"] += 1
            continue
        ids = doc["swaps"]
        initial, shifted = cases["base"], cases["swap"]
        stats["swap_oracle"][
            "passed"
            if shifted["oracle_relation_counts"].get("wrong_value") == 2
            else "failed"
        ] += 1
        for method, field in (
            ("cropped", "located_read_values"),
            ("full_page", "read_values"),
        ):
            observed_start = [initial[field].get(k) for k in ids]
            observed_stop = [shifted[field].get(k) for k in ids]
            truth = [initial["expected_values"][k] for k in ids]
            expected_swap = [shifted["expected_values"][k] for k in ids]
            if None in observed_start + observed_stop or not all(
                observed_start + observed_stop
            ):
                status = "abstained"
            elif [norm(x) for x in observed_start] != [norm(x) for x in truth]:
                status = "baseline_wrong"
            elif [norm(x) for x in observed_stop] != [norm(x) for x in expected_swap]:
                status = "wrong_after_swap"
            else:
                status = "passed"
            stats["swap_" + method][status] += 1
    stats["stress"] = Counter(d["status"] for d in stress)
    for case in ("src", "margin", "erase"):
        stats["structure_" + case] = Counter(
            d.get(case, {}).get("status", "no_eligible_rule") for d in grids
        )
    return stats


def redact(scans):
    for doc in scans:
        cases = doc.get("cases", {})
        if not cases:
            continue
        if "swap" in cases:
            ids = doc["swaps"]
            for name in ("base", "swap"):
                row = cases[name]
                for method in ("located_read_values", "read_values"):
                    row[method + "_target_checks"] = [
                        None
                        if not row[method].get(k)
                        else norm(row[method][k]) == norm(row["expected_values"][k])
                        for k in ids
                    ]
        for row in cases.values():
            for k in ("read_values", "located_read_values", "expected_values"):
                row.pop(k, None)
    return scans


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scan", type=Path)
    parser.add_argument("stress", type=Path)
    parser.add_argument("structure", type=Path)
    args = parser.parse_args()
    scans, stress, grids = [
        json.loads(p.read_text()) for p in (args.scan, args.stress, args.structure)
    ]
    result = {
        "summary": summarize(scans, stress, grids),
        "scans": redact(scans),
        "stress": stress,
        "structure": grids,
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
