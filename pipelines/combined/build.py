"""Build <out>/combined.html: every pair's M1, M2 and M3 results on one screen.

<out> is a combined run (pipelines.combined run): <out>/m1, <out>/m2, <out>/m3 are ordinary metric run
folders and <out>/combined.json records which metrics the run asked for and the ground truth file.
Per pair the page shows the source and generated pages side by side with every metric's defect boxes
(the same items as each metric's page summary, coordinates 0-1000 of the page), the scores and
sub-scores, and a link to the pair in each metric's own report.html for the details.

With a ground truth (dataset_v3/comparison.html, or the JSON inside it), the intended changes are drawn
too and every sub-score's expected reaction (down / conditional / stable) is set against the measured
defect count, judged as in common/validate.py.
"""
from __future__ import annotations

import json
import os
import re
from datetime import date
from pathlib import Path

from ..common.htmlkit import load_json, pair_ids
from ..common.validate import judge
from . import units as U
from .metrics import METRICS

TEMPLATE = Path(__file__).with_name("template.html")
MANIFEST = "combined.json"
# The truth's "expected" list follows this order; older matrices (7 columns) have the M1 record column.
SUB_KEYS = ["M1_A", "M1_B_schema", "M2_A", "M2_B", "M3_A", "M3_B"]
SUB_KEYS_7 = ["M1_A", "M1_B_schema", "M1_B_instance", "M2_A", "M2_B", "M3_A", "M3_B"]
EXPECTED = {"down": "down", "check": "conditional", "keep": "stable"}
TRUTH_W, TRUTH_H = 1120, 1584                                   # comparison.html coordinates: [page, x, y, w, h] px


def load_truth(path: Path | None) -> dict[str, dict]:
    """Pair id -> {form, type, sector, expected: {sub: down|conditional|stable}, changes} from
    comparison.html (its script#data) or that JSON saved alone. Change boxes become [page, x0, y0, x1, y1]
    in 0-1000 of the page, like the metrics' boxes."""
    if not path:
        return {}
    text = Path(path).read_text(encoding="utf-8")
    if not text.lstrip().startswith("{"):
        m = re.search(r'<script type="application/json" id="data">(.*?)</script>', text, re.S)
        if not m:
            raise ValueError(f"{path}: no <script id=data> with the cases")
        text = m.group(1)
    data = json.loads(text)
    labels = data.get("labels", [])

    def box(b):
        page, x, y, w, h = b
        return [page, round(x * 1000 / TRUTH_W, 1), round(y * 1000 / TRUTH_H, 1),
                round((x + w) * 1000 / TRUTH_W, 1), round((y + h) * 1000 / TRUTH_H, 1)]

    out = {}
    for c in data["cases"]:
        expected = c.get("expected", [])
        keys = SUB_KEYS_7 if len(expected) == 7 else SUB_KEYS
        out[c["id"]] = {
            "form": c.get("form", ""), "type": c.get("type", ""), "sector": c.get("sector", ""),
            "group": c.get("group", ""),
            "expected": {s: EXPECTED.get(v, v) for s, v in zip(keys, expected) if s},
            "changes": [{"text": ch.get("desc", ""),
                         "subs": [labels[int(k)] if k.isdigit() and int(k) < len(labels) else k
                                  for k in ch.get("keys", [])],
                         "src": [box(b) for b in ch.get("src", [])], "gen": [box(b) for b in ch.get("gen", [])]}
                        for ch in c.get("changes", [])]}
    return out


def _metric_rows(out: Path, key: str) -> dict[str, dict]:
    run = out / key
    if not (run / "inputs.jsonl").is_file():
        return {}
    return {r["pair_id"]: r for r in METRICS[key].collect(run)}


def _read(path: Path, cap: int = 6000) -> str:
    try:
        return path.read_text(encoding="utf-8")[:cap]
    except OSError:
        return ""


def _units(key: str, row: dict, names: dict) -> list[dict] | None:
    """What each sub-score looked at (units.py); None when the result does not have it."""
    try:
        if key == "m1":
            return U.m1_units(row, names)
        if key == "m2":
            return U.m2_units(row)
        if key == "m3":
            return U.m3_units(row)
    except (KeyError, TypeError, ValueError, AttributeError, IndexError):
        return None
    return None


def _metric_cell(out: Path, key: str, pid: str, row: dict | None, asked: bool) -> dict:
    """One metric's result for one pair, as the page shows it."""
    met = METRICS[key]
    link = f"{key}/report.html#{pid}"
    if row is None:
        return {"status": "pending" if asked else "not_run", "link": None}
    res = row.get(key)
    if not res:
        err = row["dir"] / "error.txt"
        if err.exists():
            full = _read(err)
            return {"status": "eval_error", "error": U.summarize_error(full), "error_full": full,
                    "parts": [{"key": k, "name": n, "score": None, "defects": None} for k, n in met.names.items()],
                    "link": link}
        return {"status": "pending", "link": link}
    status = res.get("status", "fail")
    ov = met.overall_of(res) if "defects" in res or res.get("overall") else None
    scored = ov is not None and status != "no_regions"
    parts = [{"key": k, "name": name,
              "score": (ov or {}).get("parts", {}).get(k, {}).get("score") if scored else None,
              "defects": (ov or {}).get("parts", {}).get(k, {}).get("defects") if ov else None}
             for k, name in met.names.items()]
    items = [{"num": it["num"], "kind": it.get("kind", "defect"), "sub": it.get("sub", ""), "text": it.get("text", ""),
              "only": it.get("only"),
              "src": [[p, *b] for p, b in it.get("src") or [] if b and len(b) == 4],
              "gen": [[p, *b] for p, b in it.get("gen") or [] if b and len(b) == 4]}
             for it in met.page_items(row)]
    return {"status": status, "score": ov["score"] if scored else None, "defects": ov["defects"] if ov else res.get("defects"),
            "parts": parts, "items": items, "units": _units(key, row, met.names), "link": link}


def _images(out: Path, pid: str, keys: list[str]) -> tuple[list[str], list[str]]:
    for key in keys:
        cfg = load_json(out / key / pid / "run.json")
        if cfg:
            rel = lambda p: os.path.relpath(p, out).replace(os.sep, "/")
            return [rel(p) for p in cfg.get("src_images", [])], [rel(p) for p in cfg.get("cand_images", [])]
    return [], []


def collect(out: Path, asked: list[str], truth: dict[str, dict]) -> list[dict]:
    out = Path(out).resolve()
    present = [k for k in METRICS if (out / k / "inputs.jsonl").is_file()]
    rows = {k: _metric_rows(out, k) for k in METRICS}
    pids = list(dict.fromkeys(pid for k in present for pid in pair_ids(out / k)))
    cases = []
    for pid in pids:
        src, gen = _images(out, pid, present)
        metrics = {k: _metric_cell(out, k, pid, rows[k].get(pid), k in asked) for k in METRICS}
        case = {"id": pid, "src": src, "gen": gen, "m": metrics, "truth": None}
        t = truth.get(pid)
        if t:
            checks = []
            for s, exp in t["expected"].items():
                mk, part = s.split("_", 1)
                cell = metrics.get(mk.lower(), {})
                p = next((x for x in cell.get("parts") or [] if x["key"] == part), None)
                if p is None:                      # this run's metric version has no such sub-score
                    continue
                d = p["defects"] if cell.get("status") not in ("eval_error", "pending", "not_run") else None
                checks.append({"sub": s, "part": part, "metric": mk.lower(), "expected": exp, "defects": d,
                               "verdict": judge(exp, d)})
            case["truth"] = {**t, "checks": checks}
        cases.append(case)
    return cases


def read_manifest(out: Path) -> dict:
    return load_json(Path(out) / MANIFEST) or {}


def write_manifest(out: Path, metrics: list[str], truth: Path | None) -> None:
    Path(out).mkdir(parents=True, exist_ok=True)
    (Path(out) / MANIFEST).write_text(json.dumps(
        {"metrics": metrics, "truth": str(Path(truth).resolve()) if truth else None}, ensure_ascii=False, indent=2),
        encoding="utf-8")


def render(out: Path, truth: Path | None = None) -> Path:
    """Write <out>/combined.html. truth: overrides the ground truth recorded in combined.json."""
    out = Path(out).resolve()
    man = read_manifest(out)
    asked = man.get("metrics") or [k for k in METRICS if (out / k).is_dir()]
    truth = truth or man.get("truth")
    cases = collect(out, asked, load_truth(Path(truth)) if truth else {})
    data = {"date": date.today().isoformat(), "out": out.name, "has_truth": bool(truth),
            "metrics": [{"key": k, "title": METRICS[k].title} for k in METRICS],
            "cases": cases}
    blob = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")
    page = TEMPLATE.read_text(encoding="utf-8").replace("__DATA__", blob)
    path = out / "combined.html"
    path.write_text(page, encoding="utf-8")
    return path
