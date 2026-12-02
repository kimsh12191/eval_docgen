"""Markdown tables for docs/u2_paper.md from results_u2*.json."""
import json, sys
B = "experiments/u2"
def f(x, d=3):
    return "–" if x is None else (f"{x:.{d}f}" if isinstance(x, float) else str(x))
def table(res, mode, forms):
    out = []
    for fm in forms:
        rows = res[mode].get(fm)
        if not rows: continue
        out.append(f"\n**{fm}** ({mode})\n\n| 변형 | M1 | M2 (binding) | M4 (편집 수) | M6 (순서) | M7 | M5 manifest | M5 reader |\n|---|---|---|---|---|---|---|---|")
        for v, r in rows.items():
            out.append(f"| {v} | {f(r['M1'])} | {f(r.get('M2'))} ({r['M2_binding']}) | {f(r['M4'])} ({f(r['M4_edits'])}) | {f(r['M6'])} ({f(r['M6_order'])}) | {f(r.get('M7'))} | "
                       f"{f(r.get('M5_manifest'))}{'' if r.get('M5_manifest') is not None else ' ['+str(r.get('M5_manifest_status'))+']'} | {f(r.get('M5_reader_ungated'))} |")
    return "\n".join(out)
if __name__ == "__main__":
    rnd = sys.argv[1] if len(sys.argv) > 1 else "1"
    res = json.load(open(f"{B}/results_u2.json" if rnd == "1" else f"{B}/results_u2_r{rnd}.json"))
    forms = sys.argv[2].split(",") if len(sys.argv) > 2 else ["pay", "ovs", "emp"]
    for mode in ("oracle", "skill"): print(table(res, mode, forms))
