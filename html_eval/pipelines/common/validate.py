"""Sub-score validation: expected down/stable per sub-score against the measured defect counts.

Reads the expected reaction of every sub-score from a coverage matrix (datasets/general_data/
ground_truth/coverage_matrix.csv: one row per pair, columns M1_A, M1_B_schema, M2_A,
M2_B, M3_A, M3_B with down / stable / conditional / not_applicable) and the results of finished runs
(<run>/<pair_id>/m1.json, m2.json, m3.json). Writes <out>/validation.json and <out>/validation.html.

A cell is
  hit       expected down and the sub-score has a defect, or expected stable and it has none
  missed    expected down, no defect (the metric did not see the change)
  excess    expected stable, a defect (the metric saw a change that is not there, or counted it twice)
  info      conditional or not applicable: shown, not judged
  no_result the pair was not run, or ended as an evaluation error / pending

Where the metric definitions of the defect-curve pipelines differ from the matrix's design, the
expectation is overridden here (OVERRIDES, with the reason), never in the dataset file.

Usage:
  python -m pipelines.common.validate --matrix datasets/general_data/ground_truth/coverage_matrix.csv \
      --m1 work/try_m1_schema_v7 --m2 work/validation_v2/m2 --m3 work/validation_v2/m3 --out work/validation_v2
"""
from __future__ import annotations

import argparse
import csv
import html
import json
from datetime import date
from pathlib import Path

SUBS = {"M1": ["M1_A", "M1_B_schema"], "M2": ["M2_A", "M2_B"], "M3": ["M3_A", "M3_B"]}
LABEL = {"M1_A": "M1 A 필드", "M1_B_schema": "M1 B 스키마",
         "M2_A": "M2 A 라벨", "M2_B": "M2 B 셀 구조", "M3_A": "M3 A 위치", "M3_B": "M3 B 배치"}
# (mutation, sub-score) -> (expected, reason)
OVERRIDES = {
    ("field_added", "M1_A"): ("stable", "원본 필드를 보존한 추가 항목은 확장이다."),
    ("field_added", "M1_B_schema"): ("stable", "추가 필드에 종속된 관계는 제외한다."),
    ("field_missing", "M1_B_schema"): ("stable", "누락 필드에 종속된 관계는 제외한다."),
    ("region_added", "M3_B"): ("stable", "B는 두 문서에 모두 있는 덩어리끼리의 배치만 본다. 추가 덩어리는 A 결함."),
    ("region_missing", "M3_B"): ("stable", "B는 두 문서에 모두 있는 덩어리끼리의 배치만 본다. 없어진 덩어리는 A 결함."),
    ("region_added", "M2_A"): ("down", "M2는 독립 지표: 생성에만 있는 영역의 라벨을 A 결함으로 센다."),
    ("field_missing", "M2_A"): ("down", "M2는 독립 지표: 짝이 없는 원본 라벨을 A 결함으로 센다."),
}


def load_matrix(path: Path) -> dict[str, dict]:
    with open(path, encoding="utf-8-sig", newline="") as f:
        return {r["pair_id"]: r for r in csv.DictReader(f)}


def _load(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def measured(metric: str, run: Path | None, pid: str) -> dict | None:
    """Sub-score -> defect count for one pair, or None when there is no scored result."""
    if run is None:
        return None
    res = _load(run / pid / f"{metric.lower()}.json")
    if not res or "defects" not in res:
        return None
    if metric == "M1":
        if "instance" in res.get("M1_B", {}):
            raise ValueError(f"{pid}: use v7 M1 results for extraction schema validation")
        if res.get("overall"):
            p = res["overall"]["parts"]
            return {"M1_A": p["A"]["defects"], "M1_B_schema": p["B_schema"]["defects"]}
        A, B = res["M1_A"], res["M1_B"]
        return {"M1_A": A.get("fn", 0), "M1_B_schema": B["schema"].get("edit_ops", 0)}
    doc = res["document"] if metric == "M2" else res
    return {f"{metric}_A": doc["A"]["defects"], f"{metric}_B": doc["B"]["defects"]}


def judge(expected: str, defects: int | None) -> str:
    if defects is None:
        return "no_result"
    if expected == "down":
        return "hit" if defects > 0 else "missed"
    if expected == "stable":
        return "excess" if defects > 0 else "hit"
    return "info"


def build(matrix: dict[str, dict], runs: dict[str, Path | None]) -> dict:
    pids = sorted({p.name for r in runs.values() if r for p in r.iterdir() if p.is_dir() and p.name in matrix})
    rows = []
    for pid in pids:
        m = matrix[pid]
        cells = {}
        for metric, subs in SUBS.items():
            got = measured(metric, runs.get(metric), pid)
            for s in subs:
                exp, why = OVERRIDES.get((m["mutation"], s), (m[s], ""))
                d = None if got is None else got[s]
                cells[s] = {"expected": exp, "matrix": m[s], "override": why, "defects": d, "verdict": judge(exp, d)}
        rows.append({"pair_id": pid, "form_id": m.get("form_id", ""), "mutation": m["mutation"], "cells": cells})
    tally = {s: {} for subs in SUBS.values() for s in subs}
    for r in rows:
        for s, c in r["cells"].items():
            tally[s][c["verdict"]] = tally[s].get(c["verdict"], 0) + 1
    return {"rows": rows, "tally": tally, "overrides": [{"mutation": k[0], "sub": k[1], "expected": v[0], "reason": v[1]}
                                                        for k, v in OVERRIDES.items()]}


CSS = """body{font:14px/1.5 system-ui,sans-serif;margin:24px;color:#1f2328}table{border-collapse:collapse;margin:12px 0}
td,th{border:1px solid #d0d7de;padding:4px 8px;text-align:center;font-size:13px}th{background:#f6f8fa}
td.hit{background:#dafbe1}td.missed{background:#ffebe9;font-weight:700}td.excess{background:#fff1c2;font-weight:700}
td.info{color:#57606a}td.no_result{color:#8c959f}.mut{color:#57606a}td.l{text-align:left}"""
WORD = {"hit": "맞음", "missed": "놓침", "excess": "과잉", "info": "참고", "no_result": "미측정"}
EXP = {"down": "하락", "stable": "유지", "conditional": "조건부", "not_applicable": "해당 없음"}


def render(data: dict, out: Path) -> Path:
    esc = html.escape
    subs = [s for v in SUBS.values() for s in v]
    H = [f"<!doctype html><html lang='ko'><meta charset='utf-8'><title>세부점수 검증</title><style>{CSS}</style>",
         "<h1>세부점수별 검증: 기대 하락·유지 대 측정 결함</h1>",
         f"<p class='mut'>{date.today().isoformat()} · 쌍 {len(data['rows'])}개. 칸 = 측정 결함 수 / 기대. "
         "맞음: 기대 하락에 결함 있음, 기대 유지에 결함 없음 · 놓침: 기대 하락인데 결함 0 · 과잉: 기대 유지인데 결함 있음 · "
         "참고: 조건부·해당 없음(판정 안 함) · 미측정: 돌리지 않았거나 평가 오류.</p>",
         "<h2>세부점수별 합계</h2><table><tr><th>세부점수</th>" + "".join(f"<th>{WORD[k]}</th>" for k in WORD) + "</tr>"]
    for s in subs:
        t = data["tally"][s]
        H.append(f"<tr><td class='l'>{LABEL[s]}</td>" + "".join(f"<td class='{k}'>{t.get(k, 0)}</td>" for k in WORD) + "</tr>")
    H.append("</table><h2>쌍별</h2><table><tr><th>쌍</th><th>서식</th><th>조작</th>"
             + "".join(f"<th>{LABEL[s]}</th>" for s in subs) + "</tr>")
    for r in data["rows"]:
        tds = []
        for s in subs:
            c = r["cells"][s]
            d = "–" if c["defects"] is None else str(c["defects"])
            tip = f"기대 {EXP.get(c['expected'], c['expected'])}" + (
                f" (자료 기대 {EXP.get(c['matrix'], c['matrix'])} → 덮어씀: {c['override']})" if c["override"] else "")
            mark = "*" if c["override"] else ""
            tds.append(f"<td class='{c['verdict']}' title='{esc(tip)}'>{d} / {EXP.get(c['expected'], c['expected'])}{mark}"
                       f"<br><span class='mut'>{WORD[c['verdict']]}</span></td>")
        H.append(f"<tr><td>{esc(r['pair_id'])}</td><td>{esc(r['form_id'])}</td><td class='l'>{esc(r['mutation'])}</td>"
                 + "".join(tds) + "</tr>")
    H.append("</table><h2>기대값 덮어쓰기 (*)</h2><p class='mut'>현재 지표 정의가 자료의 설계 기대와 다른 칸. "
             "자료 파일은 고치지 않았다.</p><ul>"
             + "".join(f"<li>{esc(o['mutation'])} · {LABEL[o['sub']]} → {EXP[o['expected']]}: {esc(o['reason'])}</li>"
                       for o in data["overrides"]) + "</ul></html>")
    path = out / "validation.html"
    path.write_text("\n".join(H), encoding="utf-8")
    return path


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--matrix", required=True, type=Path)
    for m in SUBS:
        ap.add_argument(f"--{m.lower()}", type=Path, help=f"{m} run folder")
    ap.add_argument("--out", required=True, type=Path)
    a = ap.parse_args(argv)
    runs = {m: getattr(a, m.lower()) for m in SUBS}
    data = build(load_matrix(a.matrix), runs)
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "validation.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(render(data, a.out))


if __name__ == "__main__":
    main()
