"""Leakage / tool-use audit of subagent transcripts (PREREGISTRATION 7, 8).

    python audit.py <subagents_dir> [--match r_abc123 ...]

For every agent-*.jsonl, lists tool names and flags any tool input containing a
forbidden string. Agents are tied to runs by the run id in their first prompt.
"""
from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path

FORBIDDEN = ["reference_only", "case_key", "m1_report", "m1_gpt_v4/results",
             "eval_docgen/experiments", "eval_docgen/technical_report", "replay_m1"]
RUN_RE = re.compile(r"/(r_[0-9a-f]{6}|r_smoke\w*)/")


def audit_file(p: Path) -> dict:
    tools, hits, run_id = Counter(), [], None
    for line in p.read_text(encoding="utf-8").splitlines():
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        msg = ev.get("message") or {}
        content = msg.get("content")
        if run_id is None and msg.get("role") == "user":
            txt = content if isinstance(content, str) else json.dumps(content)
            m = RUN_RE.search(txt or "")
            if m:
                run_id = m.group(1)
        if not isinstance(content, list):
            continue
        for c in content:
            if c.get("type") == "tool_use":
                tools[c["name"]] += 1
                s = json.dumps(c.get("input", {}), ensure_ascii=False)
                hits += [f for f in FORBIDDEN if f in s]
    return {"agent": p.stem, "run_id": run_id, "tools": dict(tools), "forbidden_hits": hits}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("subagents_dir", type=Path)
    ap.add_argument("--match", nargs="*")
    a = ap.parse_args()
    rows = [audit_file(p) for p in sorted(a.subagents_dir.glob("agent-*.jsonl"))]
    if a.match:
        rows = [r for r in rows if r["run_id"] in a.match]
    print(json.dumps(rows, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
