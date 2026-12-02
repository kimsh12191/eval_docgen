"""Re-evaluate frozen control images without manual boxes and compare corrected calculations."""

import argparse
import csv
import io
import json
import os
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image

from fidelity_current import score
from layout_v5 import structure_summary, table_blocks
from replay_validation import ROOT, load


def measure_layout(six):
    cases = six["value_and_layout"]
    result = {
        name: {
            k: entry["layout"][k]
            for k in ("anchors", "legacy_score", "score", "relative_order_change")
        }
        for name, entry in cases.items()
    }
    result["whole_page_shift_100px"] = six["whole_page_translation"]
    return result


def measure_structure(images):
    result = {}
    for form in ("pension", "building"):
        ref = images / f"{form}-structure-intact.png"
        result[form] = {}
        for variant in ("intact", "split", "exterior"):
            out = table_blocks(
                [ref], [images / f"{form}-structure-{variant}.png"], table_rules=True
            )
            result[form][variant] = {"G": out["G"], **structure_summary(out)}

    # Secondary robustness control on the archived real-form review set.
    result["light_rule_controls"] = {}
    for directory in sorted((ROOT / "data_v9").iterdir()):
        a = directory / "gen_opus_x1.png"
        b = directory / "var_lightlines_x1.png"
        if a.exists() and b.exists():
            out = table_blocks([a], [b], table_rules=True)
            result["light_rule_controls"][directory.name] = {
                "G": out["G"],
                **structure_summary(out),
            }
    return result


def words(path, tessdata, *, dark_text=False):
    # Pick a constant, full-page size for both original and damaged images.
    im = Image.open(path).convert("RGB")
    im = im.resize((1200, round(im.height * 1200 / im.width)))
    if dark_text:
        # Pale printed instructions overlap these values in the reference render.
        im = im.convert("L").point(lambda px: 0 if px < 125 else 255)
    payload = io.BytesIO()
    im.save(payload, format="PNG")
    raw = subprocess.check_output(
        [
            "tesseract",
            "stdin",
            "stdout",
            "--tessdata-dir",
            str(tessdata),
            "-l",
            "kor+eng",
            "--psm",
            "11",
            "-c",
            "tessedit_create_tsv=1",
        ],
        input=payload.getvalue(),
        stderr=subprocess.DEVNULL,
        env={**os.environ, "OMP_THREAD_LIMIT": "1"},
    ).decode()
    return [
        {
            "text": row["text"].strip(),
            "x": int(row["left"]),
            "y": int(row["top"]),
            "w": int(row["width"]),
            "h": int(row["height"]),
            "line": tuple(row[k] for k in ("block_num", "par_num", "line_num")),
        }
        for row in csv.DictReader(
            io.StringIO(raw), delimiter="\t", quoting=csv.QUOTE_NONE
        )
        if row["level"] == "5" and row["text"].strip()
    ]


def automatic_read(ocr):
    """Vocabulary and row-role names are fixed; use only page OCR coordinates."""
    labels = {
        "성명": ("성명",),
        "생년월일": ("생년월일",),
        "계좌번호": ("계좌번호",),
        "매수비율": ("매수비율",),
    }
    lines = {}
    for word in ocr:
        lines.setdefault(word["line"], []).append(word)
    seen = ["".join(w["text"] for w in line) for line in lines.values()]
    fields = []
    for label, spellings in labels.items():
        if any(any(line.startswith(s) for s in spellings) for line in seen):
            fields.append(
                {
                    "label": label,
                    "section": "",
                    "headers": [],
                    "state": "unreadable",
                    "value": "",
                }
            )
    # Cartesian label matching without assuming the positions or starting values.
    headers = [w for w in ocr if "매수비율" in w["text"] and "%" in w["text"]]
    rows = []
    for names in (("이율보증", "GIC"), ("정기예금",)):
        hits = [w for w in ocr if any(n in w["text"] for n in names)]
        possible = [
            (name, amount)
            for name in hits
            for head in headers
            for amount in ocr
            if re.fullmatch(r"[0-9]{1,3}", amount["text"])
            and abs(amount["y"] - name["y"]) <= max(name["h"], amount["h"])
            and amount["y"] > head["y"]
            and amount["x"] >= name["x"] + name["w"]
            and abs(amount["x"] + amount["w"] / 2 - head["x"] - head["w"] / 2)
            < head["w"]
        ]
        unique = {amount["text"] for _, amount in possible}
        rows.append(next(iter(unique)) if len(unique) == 1 else None)
    return {"complete": False, "fields": fields}, rows


def match_ratio_rows(raw, filtered):
    """Locate repeated ratio values using OCR-detected header and product row geometry."""
    by_line = {}
    for token in raw:
        by_line.setdefault(token["line"], []).append(token)
    lines = []
    for words_on_line in by_line.values():
        row = sorted(words_on_line, key=lambda w: w["x"])
        x, y = min(w["x"] for w in row), min(w["y"] for w in row)
        lines.append(
            {
                "text": "".join(w["text"] for w in row),
                "x": x,
                "y": y,
                "w": max(w["x"] + w["w"] for w in row) - x,
                "h": max(w["y"] + w["h"] for w in row) - y,
            }
        )
    headers = [line for line in lines if "수비율(" in line["text"]]
    answer = []
    for role in ("이율보증", "정기예금(3년"):
        candidates = set()
        for name in lines:
            if not name["text"].startswith(role):
                continue
            for head in headers:
                if not (
                    0 < name["y"] - head["y"] <= 5 * head["h"]
                    and head["x"] >= name["x"] + name["w"]
                ):
                    continue
                for number in filtered:
                    if (
                        re.fullmatch(r"[0-9]{1,3}", number["text"])
                        and int(number["text"]) <= 100
                        and abs(number["y"] - name["y"])
                        <= max(name["h"], number["h"]) / 2
                        and head["x"] - 8 <= number["x"] <= head["x"] + head["w"]
                    ):
                        candidates.add(number["text"])
        answer.append(next(iter(candidates)) if len(candidates) == 1 else None)
    return answer


def measure_ocr(images, tessdata):
    names = (
        "field-intact",
        "field-removed",
        "field-blank",
        "original",
        "swap",
        "moved",
        "moved_and_swap",
    )
    with ThreadPoolExecutor(max_workers=3) as executor:
        observations = dict(
            zip(
                names,
                executor.map(
                    lambda name: words(images / f"{name}.png", tessdata), names
                ),
            )
        )
    predictions = {name: automatic_read(ocr) for name, ocr in observations.items()}
    ref = predictions["field-intact"][0]
    baseline = predictions["original"][1]
    ratio_names = [name for name in names if not name.startswith("field")]
    with ThreadPoolExecutor(max_workers=3) as executor:
        filtered = dict(
            zip(
                ratio_names,
                executor.map(
                    lambda name: match_ratio_rows(
                        observations[name],
                        words(images / f"{name}.png", tessdata, dark_text=True)
                    ),
                    ratio_names,
                ),
            )
        )

    def relation_count(values, reference):
        pairs = [
            (a, b) for a, b in zip(reference, values) if a is not None and b is not None
        ]
        return {
            "correct": sum(a == b for a, b in pairs),
            "wrong": sum(a != b for a, b in pairs),
            "unconfirmed": len(values) - len(pairs),
        }

    return {
        "method": "full-page Tesseract OCR with form vocabulary and spatial matching; no input boxes",
        "fields": {
            name: {
                "labels": [r["label"] for r in pred["fields"]],
                "confirmed": score(ref, pred)["confirmed_field_fraction"],
                "missing": score(ref, pred)["missing"],
            }
            for name, (pred, _) in predictions.items()
            if name.startswith("field")
        },
        "filtered_ratios": {
            name: {
                "observed": vals,
                "relation_counts": relation_count(vals, filtered["original"]),
            }
            for name, vals in filtered.items()
        },
        "ratios": {
            name: {
                "observed": values,
                "coverage": sum(v is not None for v in values),
                "relation_counts": relation_count(values, baseline),
                "status": "compared"
                if all(x is not None for x in [*values, *baseline])
                else "abstained",
            }
            for name, (_, values) in predictions.items()
            if not name.startswith("field")
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("images", type=Path)
    parser.add_argument("--tessdata", type=Path, required=True)
    args = parser.parse_args()
    six = load(args.images / "six-controls.json")
    result = {
        "field_targeted": six["field_removal"],
        "value_targeted": six["value_and_layout"],
        "robustness": six["robustness"],
        "structure": measure_structure(args.images),
        "layout": measure_layout(six),
        "whole_page_ocr": measure_ocr(args.images, args.tessdata),
    }
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
