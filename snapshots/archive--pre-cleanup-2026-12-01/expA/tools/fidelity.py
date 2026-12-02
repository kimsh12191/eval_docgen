"""Field-first fidelity. Run with a v4 image annotation pair or replay archived v2 reads."""
from __future__ import annotations

import argparse
import html
import json
import re
import unicodedata
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STATES = {"filled", "empty", "unreadable"}


def norm(s):
    # Preserve digits, case and punctuation in values (12.30 != 1230).
    return " ".join(unicodedata.normalize("NFC", s or "").split())


def key(s):
    return re.sub(r"\s+", "", unicodedata.normalize("NFKC", s or "")).casefold().rstrip(":")


@dataclass(frozen=True)
class Field:
    label: str
    section: str = ""
    headers: tuple = ()
    state: str = "unreadable"
    value: str = ""
    field_id: str = ""

    @property
    def context(self):
        return key(self.section), tuple(sorted(key(h) for h in self.headers if key(h)))


def parse(doc):
    if type(doc["complete"]) is not bool:
        raise ValueError("complete must be a boolean")
    result = []
    for row in doc["fields"]:
        f = Field(
            label=row["label"], section=row.get("section", ""),
            headers=tuple(row.get("headers", [])), state=row["state"],
            value=row.get("value", ""), field_id=row.get("field_id", ""),
        )
        if f.state not in STATES or not (key(f.label) or f.field_id):
            raise ValueError(f"Invalid field: {row}")
        if (f.state == "filled") != bool(norm(f.value)):
            raise ValueError(f"Only filled fields must have a nonempty value: {row}")
        result.append(f)
    return result


def compatible(a, b):
    if a.field_id and b.field_id:
        return a.field_id == b.field_id
    if not key(a.label) or key(a.label) != key(b.label):
        return False
    sa, ha = a.context
    sb, hb = b.context
    return (not sa or not sb or sa == sb) and (not ha or not hb or ha == hb)


def exact(a, b):
    if a.field_id and b.field_id:
        return a.field_id == b.field_id
    return any(a.context) and a.context == b.context


def match(ref, got):
    """Only mutually unique 1:1 matches; keep unresolved alternatives visible."""
    left, right = set(range(len(ref))), set(range(len(got)))
    pairs = {}

    def edges():
        return [(i, j) for i in sorted(left) for j in sorted(right)
                if compatible(ref[i], got[j])]

    # Prefer independent shared IDs, then exact context, then compatible context.
    for allow in (
        lambda a, b: bool(a.field_id and b.field_id),
        exact,
        lambda a, b: True,
    ):
        while True:
            all_edges = edges()
            selected = [(i, j) for i, j in all_edges if allow(ref[i], got[j])]
            nleft = Counter(i for i, _ in selected)
            nright = Counter(j for _, j in selected)
            found = [(i, j) for i, j in selected if nleft[i] == nright[j] == 1]
            if not found:
                break
            for i, j in found:
                pairs[i] = j
                left.remove(i)
                right.remove(j)
    remaining = defaultdict(list)
    for i, j in edges():
        remaining[i].append(j)
    return pairs, remaining, sorted(right)


def ratio(n, d):
    return {"n": n, "d": d, "score": n / d if d else None}


def score(reference, candidate):
    ref, got = parse(reference), parse(candidate)
    pairs, ambiguous, unmatched = match(ref, got)
    details = []
    for i, a in enumerate(ref):
        j = pairs.get(i)
        if j is None:
            if i in ambiguous:
                field_status = "ambiguous"
            else:
                field_status = "missing" if candidate["complete"] else "unconfirmed"
            details.append({
                "ref": i, "candidate": None, "field": field_status, "relation": "not_matched",
                **({"alternatives": ambiguous[i]} if i in ambiguous else {}),
            })
            continue
        b = got[j]
        if "unreadable" in (a.state, b.state):
            relation = "unreadable"
        elif a.state == b.state and norm(a.value) == norm(b.value):
            relation = "correct"
        elif a.state == "empty":
            relation = "unexpected_value"
        elif b.state == "empty":
            relation = "missing_value"
        else:
            relation = "wrong_value"
        details.append({"ref": i, "candidate": j, "field": "preserved", "relation": relation})

    by_field = Counter(d["field"] for d in details)
    by_rel = Counter(d["relation"] for d in details)
    known = len(pairs) - by_rel["unreadable"]
    # A partial/ambiguous read provides a confirmed count, not a final field score.
    confirmed = ratio(len(pairs), len(ref))
    final = (reference["complete"] and candidate["complete"]
             and not by_field["ambiguous"])
    return {
        "reference_complete": reference["complete"],
        "candidate_complete": candidate["complete"],
        "field_preservation": {**confirmed, "score": confirmed["score"] if final else None},
        "confirmed_field_fraction": confirmed,
        "relation_preservation_on_judged_matches": ratio(by_rel["correct"], known),
        "relation_judgment_coverage": ratio(known, len(pairs)),
        "joint_confirmed_fraction": ratio(by_rel["correct"], len(ref)),
        "field_counts": dict(sorted(by_field.items())),
        "relation_counts": dict(sorted(by_rel.items())),
        "unmatched_candidate_indices": unmatched,
        "details": details,
    }


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def archived(path):
    """v2 retained filled observations only. Never infer an empty or missing field."""
    return {"complete": False, "fields": [
        {
            "label": row.get("label") or "",
            "section": row.get("section") or "",
            "headers": [row[k] for k in ("row_header", "col_header") if row.get(k)],
            "state": "filled",
            "value": row["value"],
        }
        for row in load(path)
        if isinstance(row, dict) and row.get("printed") is False
        and isinstance(row.get("value"), str) and norm(row["value"]) and key(row.get("label"))
    ]}


def aggregate(rows):
    def combine(metric):
        return ratio(sum(r[metric]["n"] for r in rows), sum(r[metric]["d"] for r in rows))

    return {
        "cases": len(rows),
        **{m: combine(m) for m in (
            "confirmed_field_fraction", "relation_preservation_on_judged_matches",
            "joint_confirmed_fraction",
        )},
    }


CONTROL_SPAN = re.compile(r'<span\b[^>]*\bdata-field="([^"]+)"[^>]*>(.*?)</span>',
                          re.IGNORECASE | re.DOTALL)


def control_annotation(path, truth):
    """Trusted fixture markup only; never use DOM text as a natural-image verdict."""
    fields = defaultdict(list)
    for field_id, raw_value in CONTROL_SPAN.findall(path.read_text(encoding="utf-8")):
        fields[html.unescape(field_id)].append(norm(html.unescape(re.sub(r"<[^>]+>", "", raw_value))))
    occurrences = []
    for field_id, spec in truth.items():
        # The controlled manifest addresses semantic IDs; the same keyed value
        # can be printed e.g. in the body and in a seal.
        values = set(fields[field_id])
        if len(values) != 1:
            raise ValueError(f"{path}: expected one distinct value for {field_id}, got {values}")
        value = values.pop()
        occurrences.append({
            "field_id": field_id, "label": spec["label"],
            "value": value, "state": "filled" if value else "empty",
        })
    return {"complete": True, "fields": occurrences}


def controls(root):
    rows = []
    for path in sorted(root.glob("*/truth.json")):
        folder = path.parent
        truth = load(path)["keys"]
        ref = control_annotation(folder / "I.html", truth)
        spec = load(folder / "syn.json")
        for variant in ("drop10", "drop30", "drop50", "swap"):
            candidate = control_annotation(folder / f"syn_{variant}.html", truth)
            result = score(ref, candidate)
            expected = set(spec[variant]["swapped" if variant == "swap" else "dropped"])
            failed = {ref["fields"][d["ref"]]["field_id"] for d in result["details"]
                      if d["relation"] != "correct"}
            expected_relation = "wrong_value" if variant == "swap" else "missing_value"
            if failed != expected or (expected and
                                       result["relation_counts"].get(expected_relation) != len(expected)):
                raise ValueError(f"{folder.name}/{variant}: expected {expected}, got {failed}")
            rows.append({
                "form": folder.name, "case": variant,
                "field_preservation": result["field_preservation"],
                "relation_preservation": result["relation_preservation_on_judged_matches"],
                "expected_errors": len(expected),
                "error_kind": expected_relation,
            })
    return rows


def replay(root, details=False):
    natural, swapped = [], []
    for folder in sorted(root.glob("*/reads_v2")):
        ref = archived(folder / "I_a.json")
        for generator in ("opus", "sonnet"):
            for variant in ("t1", "t2", "t3"):
                stem = f"gen_{generator}_{variant}"
                got = archived(folder / f"{stem}.json")
                natural.append({"form": folder.parent.name, "case": stem, **score(ref, got)})
        got = archived(folder / "swap.json")
        swap = {"form": folder.parent.name, "case": "swap", **score(ref, got)}
        spec = load(folder.parent / "syn.json")["swap"]["swapped"]
        truth = load(folder.parent / "truth.json")["keys"]
        changed = {norm(truth[k]["tracer"]) for k in spec}
        matched_wrong = {norm(ref["fields"][d["ref"]]["value"])
                         for d in swap["details"] if d["relation"] == "wrong_value"}
        swap["verified_changed_tracers"] = {
            "expected": sorted(changed), "detected": sorted(changed & matched_wrong),
        }
        swapped.append(swap)
    if not natural:
        raise ValueError(f"No archived reader files under {root}")
    if not details:
        for row in natural + swapped:
            row.pop("details")
            row.pop("unmatched_candidate_indices")
    return {
        "version": "field-first-v4",
        "source": "reads_v2: archived filled image observations; partial candidates and references",
        "controlled_html_fixtures": {
            "source": "Trusted synthetic HTML and mutation manifest; scorer only, no image reader",
            "cases": controls(root),
        },
        "natural_summary": aggregate(natural),
        "swap_summary": {
            **aggregate(swapped),
            "changed_tracers": ratio(
                sum(len(r["verified_changed_tracers"]["detected"]) for r in swapped),
                sum(len(r["verified_changed_tracers"]["expected"]) for r in swapped),
            ),
        },
        "natural": natural, "swap": swapped,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--replay", action="store_true")
    parser.add_argument("--reference", type=Path)
    parser.add_argument("--candidate", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--details", action="store_true", help="Include per-field traces in replay")
    args = parser.parse_args()
    if args.replay and not (args.reference or args.candidate):
        result = replay(ROOT / "data", args.details)
    elif not args.replay and args.reference and args.candidate:
        result = score(load(args.reference), load(args.candidate))
    else:
        parser.error("Use --replay or provide both --reference and --candidate")
    report = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.write_text(report, encoding="utf-8", newline="\n")
    else:
        print(report, end="")


if __name__ == "__main__":
    main()
