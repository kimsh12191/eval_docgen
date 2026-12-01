"""Post-hoc diagnostic (not a verdict) for v9: label normalization for real bilingual forms, and Ĝ line counts."""
import json, re, unicodedata
from metrics import spearman
from evaluate_v7 import labelled, load
import fidelity, fidelity_v8, structure, grid2d
structure.LINES = "v8"

def norm_label(s):
    s = unicodedata.normalize("NFKC", s or "")
    s = re.sub(r"\([^)]*\)|\[[^\]]*\]", "", s)          # 괄호 설명 (영문 병기 등)
    s = re.sub(r"[A-Za-z][A-Za-z .,'&/-]*", "", s)      # 남은 영문
    s = re.sub(r"^[\d①-⑳㉑-㉟\s.()-]+", "", s)           # 앞 번호
    return re.sub(r"[\s:：*※·.,/]+", "", s).casefold()

def relabel(doc):
    return {**doc, "fields": [{**f, "label": norm_label(f.get("label")) or norm_label(" ".join(f.get("headers", [])))} for f in doc["fields"]]}

R = "../reads_v9"
k = load(f"{R}/key.json"); inv = {(v["form"], v["variant"]): d for d, v in k.items()}
res = json.load(open("../results_v9.json"))["rows"]
J = {(x["form"], x["case"]): x for x in res}
FORMS = ["hana_remittance", "hana_safebox", "hana_pension", "gov_withholding", "gov_building", "gov_tax_cert"]
out = {"normalized": {}, "noise": {}}
xs = []
for f in FORMS:
    a = relabel(labelled(load(f"{R}/{inv[(f,'example_a')]}.json")))
    b = relabel(labelled(load(f"{R}/{inv[(f,'example_b')]}.json")))
    out["noise"][f] = fidelity_v8.score(a, b)["confirmed_field_fraction"]["score"]
    for g in ("opus", "sonnet", "haiku"):
        c = relabel(labelled(load(f"{R}/{inv[(f,'gen_'+g)]}.json")))
        z = fidelity_v8.score(a, c)
        fp = z["confirmed_field_fraction"]["score"]
        out["normalized"][f"{f}/{g}"] = {"FP_norm": fp, "FP_v8": J[(f, "gen_"+g)]["FP"], "judge_fp": J[(f, "gen_"+g)]["judge_fp"]}
        xs.append((fp, J[(f, "gen_"+g)]["judge_fp"]))
out["R-H1_normalized_spearman"] = spearman(*zip(*xs))
print("noise (example re-read, normalized labels):", {k: round(v, 3) for k, v in out["noise"].items()})
print("Spearman(FP_norm, judge) =", round(out["R-H1_normalized_spearman"], 3))
for k2, v in out["normalized"].items():
    print(f"  {k2:24s} FP v8 {v['FP_v8']:.2f} -> norm {v['FP_norm']:.2f} | judge {v['judge_fp']:.2f}")
# Ĝ: grid cells per image
out["grid_cells"] = {}
for f in FORMS:
    row = {}
    for s in ("example", "gen_opus", "gen_sonnet", "gen_haiku"):
        p = f"../data_v9/{f}/{s}_x1.png"
        gs = grid2d.grids(p)
        row[s] = sum(g[2].shape[0] * g[2].shape[1] for g in gs)
    out["grid_cells"][f] = row
    print("grid cells", f, row)
json.dump(out, open("../results_v9_diag.json", "w"), ensure_ascii=False, indent=1, default=str)
