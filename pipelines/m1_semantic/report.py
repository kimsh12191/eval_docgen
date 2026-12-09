"""Render a scoring result (scoring.score) as a Markdown report."""
from __future__ import annotations

import json
import os
from collections import Counter
from datetime import date
from pathlib import Path

STATUSES = ("pass", "fail", "unknown")


def _pct(x):
    return "–" if x is None else f"{x * 100:.0f}%"


def _num(x):
    return "–" if x is None else (f"{x:g}" if isinstance(x, (int, float)) else str(x))


def _run_meta(run_dir: Path) -> dict:
    """Backend / model / prompt version from the first finished pair."""
    for m1 in sorted(Path(run_dir).glob("*/m1.json")):
        meta_path = m1.parent / "R1_source" / "call_meta.json"
        meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.is_file() else {}
        res = json.loads(m1.read_text(encoding="utf-8"))
        return {"backend": meta.get("backend", res.get("backend")), "model": meta.get("model"),
                "temperature": meta.get("temperature"), "prompt_version": res.get("prompt_version")}
    return {}


def _link(target: Path | None, base: Path, anchor: str = "") -> str | None:
    if target is None:
        return None
    return os.path.relpath(target, base).replace(os.sep, "/") + (f"#{anchor}" if anchor else "")


def render(result: dict, dataset_name: str, report_path: Path, viewer: Path | None = None,
           max_cases: int = 15) -> str:
    base = report_path.resolve().parent
    runs = [Path(r) for r in result["runs"]]
    L = [f"# M1 파이프라인 검증 보고서 — {dataset_name}", "",
         f"작성일 {date.today().isoformat()} · 실행 {len(runs)}회 · "
         "합격 기준은 이 보고서가 정하지 않는다(사전 등록 문서의 기준으로 판정).", ""]

    # 1. run info
    L += ["## 1. 실행 정보", "", "| 실행 | 백엔드 | 모델 | temperature | 프롬프트 버전 | 실행된 쌍 |", "|---|---|---|---|---|---|"]
    for i, (d, pr) in enumerate(zip(runs, result["per_run"]), 1):
        m = _run_meta(d)
        s = pr["summary"]
        L.append(f"| {i}. `{_link(d, base)}` | {_num(m.get('backend'))} | {_num(m.get('model'))} | "
                 f"{_num(m.get('temperature'))} | {_num(m.get('prompt_version'))} | {s['ran']}/{s['pairs']} |")
    L.append("")

    # 2. headline
    L += ["## 2. 요약", "",
          "| 실행 | 판정 일치 | A 결함 탐지율 | A 정상 오탐률 | B 결함 탐지율 | B 정상 오탐률 | A 건수 정확 | B 건수 정확 | A null | B null |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    for i, pr in enumerate(result["per_run"], 1):
        s, a, b = pr["summary"], pr["summary"]["A"], pr["summary"]["B_schema"]
        L.append(f"| {i} | {_pct(s['status_agreement'])} | {_pct(a['sensitivity'])} | {_pct(a['false_alarm_rate'])} | "
                 f"{_pct(b['sensitivity'])} | {_pct(b['false_alarm_rate'])} | {_pct(a['exact_count_rate'])} | "
                 f"{_pct(b['exact_count_rate'])} | {_pct(a['null_rate'])} | {_pct(b['null_rate'])} |")
    L += ["", "- 결함 탐지율: 정답에 결함이 있는 쌍 중 결함을 1건 이상 확정한 비율.",
          "- 정상 오탐률: 정답에 결함이 없는 쌍(동일·재렌더·분할·카드형·행 수 변화 등) 중 결함을 확정한 비율.",
          "- 건수 정확: FP와 FN이 정답과 정확히 같은 비율. 잘림 등 정답 건수가 없는 쌍은 탐지율·건수에서 제외.", ""]

    # 3. confusion (all runs pooled)
    conf = Counter()
    for pr in result["per_run"]:
        for r in pr["pairs"]:
            if r["ran"]:
                conf[(r["expected_status"], r["observed_status"])] += 1
    L += ["## 3. 기대 판정 × 실제 판정 (전체 실행 합산)", "",
          "| 기대 \\ 실제 | " + " | ".join(STATUSES) + " | 기타 |", "|---|---|---|---|---|"]
    for e in STATUSES:
        other = sum(v for (x, o), v in conf.items() if x == e and o not in STATUSES)
        L.append(f"| {e} | " + " | ".join(str(conf[(e, o)]) for o in STATUSES) + f" | {other} |")
    L.append("")

    # 4. by op
    L += ["## 4. 조작 종류별 판정 일치", "", "| 조작 | 예시 | 실행/전체 쌍 | 기대 판정 | " +
          " | ".join(f"실행 {i}" for i in range(1, len(runs) + 1)) + " |",
          "|---|---|---|---|" + "---|" * len(runs)]
    first = result["per_run"][0]
    labels = {}
    for r in first["pairs"]:
        labels.setdefault(r["op"], r["label"])
    for op, row in first["by_op"].items():
        cells = [_pct(pr["by_op"][op]["status_agreement"]) for pr in result["per_run"]]
        L.append(f"| {op} | {labels.get(op, '')} | {row['ran']}/{row['pairs']} | {row['expected_status']} | " + " | ".join(cells) + " |")
    L.append("")

    # 5. consistency
    if "consistency" in result:
        c = result["consistency"]
        L += ["## 5. 반복 일치도", "",
              f"- 모든 실행에 있는 쌍: {c['pairs_in_all_runs']}",
              f"- 판정이 모든 실행에서 같은 쌍: {_pct(c['identical_status_rate'])}",
              f"- A 편집 수가 같은 쌍: {_pct(c['A']['identical_edit_ops_rate'])} (최대 차이 {_num(c['A']['max_spread'])})",
              f"- B 편집 수가 같은 쌍: {_pct(c['B_schema']['identical_edit_ops_rate'])} (최대 차이 {_num(c['B_schema']['max_spread'])})", ""]

    # 6. cases (first run)
    def case_rows(pred):
        out = []
        for r in first["pairs"]:
            if r["ran"] and pred(r):
                a, b = r["A"], r["B_schema"]
                exp = lambda c: f"{c['expected']['fp']}/{c['expected']['fn']}" if c.get("expected") else "–"  # noqa: E731
                obs = lambda c: f"{_num(c['observed']['fp'])}/{_num(c['observed']['fn'])}"  # noqa: E731
                view = _link(viewer, base, r["pair_id"])
                pid = f"[{r['pair_id']}]({view})" if view else r["pair_id"]
                res = _link(runs[0] / r["pair_id"] / "m1.json", base)
                out.append(f"| {pid} | {r['label']} | {r['expected_status']}→{r['observed_status']} | "
                           f"{exp(a)} → {obs(a)} | {exp(b)} → {obs(b)} | [m1.json]({res}) |")
        return out

    head = ["| 쌍 | 조작 | 판정 | A FP/FN 정답→실제 | B FP/FN 정답→실제 | 결과 |", "|---|---|---|---|---|---|"]
    sections = [
        ("정상 쌍인데 결함을 확정한 경우", lambda r: r["expected_status"] == "pass" and r["observed_status"] == "fail"),
        ("결함 쌍인데 결함을 놓친 경우", lambda r: r["expected_status"] == "fail" and r["observed_status"] != "fail"),
        ("판정은 맞았지만 건수가 다른 경우", lambda r: r["expected_status"] == r["observed_status"] == "fail"
         and not all(r[c].get("exact_count", True) for c in ("A", "B_schema"))),
    ]
    L += ["## 6. 사례 (실행 1)", ""]
    if viewer:
        L += ["쌍 ID를 누르면 원본·후보 이미지 비교 화면이 열린다.", ""]
    for title, pred in sections:
        rows = case_rows(pred)
        L += [f"### {title} ({len(rows)}건)", ""]
        if rows:
            L += head + rows[:max_cases]
            if len(rows) > max_cases:
                L.append(f"\n… 외 {len(rows) - max_cases}건 (score.json 참조)")
        else:
            L.append("없음")
        L.append("")
    return "\n".join(L) + "\n"
