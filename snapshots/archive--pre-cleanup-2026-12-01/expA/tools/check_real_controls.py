"""Verify the current scorer against archived v9 reads, real PNGs and controlled errors."""
import argparse
import json
import tempfile
from copy import deepcopy
from itertools import combinations
from pathlib import Path

from PIL import Image, ImageDraw

from eval_v9 import D9, FORMS, GENS, ROOT, labelled, load
from fidelity_current import score
from fidelity_v8 import score as baseline
from grid2d import score as grid_score
from metrics import spearman


def run():
    reads = ROOT / "reads_v9"
    docs = {(v["form"], v["variant"]): labelled(load(reads / f"{k}.json"))
            for k, v in load(reads / "key.json").items()}
    original = {(r["form"], r["case"]): r for r in load(ROOT / "results_v9.json")["rows"]}
    natural = []
    margin = {}
    swap = {}
    for form in FORMS:
        ref = docs[form, "example_a"]
        if form.startswith("hana"):
            count = missed_before = missed_after = 0
            for i, j in combinations(range(len(ref["fields"])), 2):
                x, y = ref["fields"][i], ref["fields"][j]
                if x["state"] != "filled" or y["state"] != "filled" or x["value"] == y["value"]:
                    continue
                candidate = deepcopy(ref)
                candidate["fields"][i]["value"], candidate["fields"][j]["value"] = y["value"], x["value"]
                missed_before += baseline(ref, candidate, form)["relation_counts"].get("wrong_value", 0) == 0
                missed_after += score(ref, candidate, form)["relation_counts"].get("wrong_value", 0) == 0
                count += 1
            swap[form] = [count, missed_before, missed_after]
        path = str(D9 / form / "example_x1.png")
        with tempfile.TemporaryDirectory() as d, Image.open(path) as im:
            canvas = Image.new("RGB", (im.width, im.height + 24), "white")
            canvas.paste(im)
            ImageDraw.Draw(canvas).line((0, im.height+12, im.width-1, im.height+12), fill="black")
            control = str(Path(d) / "control.png")
            canvas.save(control)
            margin[form] = [float(grid_score([path], [control], table_rules=mode)[0]) for mode in (False, True)]
        for gen in GENS:
            stem = "gen_" + gen
            candidate = docs[form, stem]
            row = dict(original[form, stem])
            row["current_G"] = float(grid_score([path], [str(D9/form/(stem+"_x1.png"))], table_rules=True)[0])
            for name in ("example_a", "example_b"):
                z = score(docs[form, name], candidate, form)
                row[name+"_FP"] = z["confirmed_field_fraction"]["score"]
                row[name+"_RP"] = z["relation_preservation_on_judged_matches"]["score"]
            natural.append(row)
    correlations = {}
    for metric, judge in (("FP","judge_fp"), ("RP","judge_rp"), ("G","judge_structure")):
        rows = [r for r in natural if r[judge] is not None]
        keys = [metric, "current_G"] if metric == "G" else [metric, "example_a_"+metric, "example_b_"+metric]
        correlations[metric] = {k: float(spearman([r[k] for r in rows], [r[judge] for r in rows])) for k in keys}
    return {"swap_total_missed_before_after":swap, "margin_before_after":margin, "judge_correlations":correlations}


def reordered_content():
    from layout_v5 import anchors, layout_distance
    from score_template import ident, same_fill

    reads = ROOT / "reads_v7"
    docs = {(v["form"], v["variant"]): labelled(load(reads / f"{k}.json"))
            for k, v in load(reads / "key.json").items()}
    result = {}
    for (form, variant), candidate in docs.items():
        if variant != "reorder":
            continue
        r = score(docs[form, "I_a"], candidate, form)
        snapshots = load(ROOT/"data"/form/"v7"/"render.json")
        left, right = [snapshots[k]["normal"] for k in ("I", variant)]
        result[form] = {"field": r["confirmed_field_fraction"],
                        "relation": r["relation_preservation_on_judged_matches"],
                        "same_input": same_fill(left,right)[0],
                        "layout": layout_distance(anchors(left,ident(left)),anchors(right,ident(right)))}
    return result


def browser_controls(chromium):
    from evaluate_v5 import robust
    from layout_v5 import anchors, layout_distance
    from render_audit_v5 import browser_script, run as render
    from score_template import ident, same_fill

    script = browser_script(stress_empty=True)
    result = {}
    for form in FORMS:
        if form.startswith("gov"):
            result[form] = {stem: robust(render(chromium, D9/form/(stem+".html"), script))["field_robustness"]
                            for stem in ("gen_opus", "var_clip")}
    src = D9/"gov_building"/"gen_opus.html"
    a = render(chromium, src, script)["normal"]
    with tempfile.TemporaryDirectory() as d:
        peer = Path(d)/"reordered.html"
        peer.write_text(src.read_text("utf-8").replace("</head>",
                        "<style>.t2{top:251px}.t3{top:134px}</style></head>"), encoding="utf-8")
        b = render(chromium, peer, script)["normal"]
    left = anchors(a, ident(a))
    result["layout"] = {"same_input": same_fill(a,b)[0], "copy": layout_distance(left,left),
                        "reorder": layout_distance(left,anchors(b,ident(b)))}
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--chromium", type=Path)
    args = parser.parse_args()
    results = run()
    results["reordered_content"] = reordered_content()
    if args.chromium:
        results["browser"] = browser_controls(args.chromium)
    print(json.dumps(results, indent=2))
