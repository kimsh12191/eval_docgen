"""Stages for ONE pair (resumable): page readings -> correspondence -> page pairs -> A/B per page pair.

run_dir/run.json holds {"src_images", "cand_images", "seed"} (written by the runner).
Call folders under run_dir:
  R_src_p<n>, R_gen_p<n>   one call per page image: major regions, role, literal evidence, bbox
  C_pair                   which source region is which generated region; text only (ids, roles,
                           evidence, parents), never positions or images
Independent calls of one stage are sent in parallel and all requested before stopping, so the
subagent relay stops once per stage. A malformed answer is asked again up to
m3_global.format_retries times; a page or correspondence answer that stays unusable fails the pair.

Page pairs. The research engine compares ONE page scope. A source page is paired with the
generated page that holds most of its matched regions (greedy, one-to-one; the evidence is
the matched regions, not the page index). Source pages without such a page and generated pages
left over are reported, not scored. There is no document score (skill rule: no page averaging).

Roles given to the engine for one page pair:
  matched region            the source region's id on both sides (e.g. "p1.r2"); if its partner is
                            on another page it is missing here, and extra in the partner's page pair
  unmatched source region   its own id -> missing
  unmatched generated       "gen:" + its id -> extra
  ambiguous, uncertain or clipped region -> no role (unknown), which makes the scope partial
Output: run_dir/m3.json and run_dir/trace.json.
"""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from ..common.config import ensure
from ..common.stages import CheckError, answer_many
from . import calc, checks
from . import prompts as pr


def _size(png: str) -> tuple[int, int]:
    from PIL import Image
    with Image.open(png) as im:
        return im.size


def _require(errors: dict, what: str) -> None:
    if errors:
        raise CheckError(f"{what} not usable: " + "; ".join(f"{k}: {v}" for k, v in errors.items()))


def page_pairs(matches: list[dict], src_page: dict, gen_page: dict):
    """Greedy one-to-one page pairs by number of matched regions. Returns (pairs, counts)."""
    counts = Counter((src_page[m["src"]], gen_page[m["gen"]]) for m in matches)
    pairs, used_s, used_g = [], set(), set()
    for (i, j), c in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0])):
        if i not in used_s and j not in used_g:
            pairs.append({"src_page": i, "gen_page": j, "matched_regions": c})
            used_s.add(i)
            used_g.add(j)
    pairs.sort(key=lambda p: p["src_page"])
    return pairs, counts


def _page_doc(regions: list[dict], size, role_of: dict, scope: str, complete: bool) -> dict:
    w, h = size
    out = []
    for r in regions:
        x0, y0, x1, y1 = r["bbox"]
        out.append({"role": role_of.get(r["id"]), "evidence": r["evidence"],
                    "bbox": [x0 * w / 1000, y0 * h / 1000, min(w, x1 * w / 1000), min(h, y1 * h / 1000)],
                    "id": r["id"], "label": r["role"]})
    return {"width": w, "height": h, "scope": scope, "complete_scope": complete, "regions": out}


def run(run_dir: Path, cfg) -> dict:
    cfg = ensure(cfg)
    retries = cfg["m3_global"]["format_retries"]
    inputs = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    pages = {"src": inputs["src_images"], "gen": inputs["cand_images"]}

    # 1. one reading per page
    jobs = {(side, n): (run_dir / f"R_{side}_p{n}", pr.page(n, len(pages[side])), [img], checks.page)
            for side in ("src", "gen") for n, img in enumerate(pages[side], 1)}
    got, err = answer_many(jobs, cfg, retries)
    _require({f"{s}:p{n}": v for (s, n), v in err.items()}, "page readings")
    reads = {side: {n: got[(side, n)] for n in range(1, len(pages[side]) + 1)} for side in ("src", "gen")}
    regions = {side: [{**r, "id": f"p{n}.{r['id']}", "page": n,
                       "parent": f"p{n}.{r['parent']}" if r["parent"] else None}
                      for n, rd in reads[side].items() for r in rd["regions"]] for side in ("src", "gen")}
    by_id = {side: {r["id"]: r for r in regions[side]} for side in ("src", "gen")}

    # 2. correspondence from text only
    src_ids, gen_ids = list(by_id["src"]), list(by_id["gen"])
    if src_ids and gen_ids:
        got, err = answer_many({"C": (run_dir / "C_pair", pr.correspond(regions["src"], regions["gen"]), [],
                                      lambda a: checks.correspondence(a, src_ids, gen_ids))}, cfg, retries)
        _require(err, "correspondence")
        corr = got["C"]
    else:
        corr = {"matches": [], "unmatched_src": src_ids, "unmatched_gen": gen_ids, "ambiguous": []}

    # 3. roles for the engine
    role_of = {"src": {}, "gen": {}}
    for m in corr["matches"]:
        role_of["src"][m["src"]] = role_of["gen"][m["gen"]] = m["src"]
    for s in corr["unmatched_src"]:
        role_of["src"][s] = s
    for g in corr["unmatched_gen"]:
        role_of["gen"][g] = f"gen:{g}"
    unknown_reason = {"src": {}, "gen": {}}
    for a in corr["ambiguous"]:
        for side in ("src", "gen"):
            for x in a[side]:
                unknown_reason[side][x] = f"ambiguous correspondence ({a['reason']})"
    for side in ("src", "gen"):
        for r in regions[side]:
            if r["clipped"] or r["uncertain"]:
                unknown_reason[side][r["id"]] = "clipped" if r["clipped"] else "uncertain reading"
        for x in unknown_reason[side]:
            role_of[side].pop(x, None)

    # 4. page pairs and the engine per pair
    page_of = {side: {r["id"]: r["page"] for r in regions[side]} for side in ("src", "gen")}
    pairs, counts = page_pairs(corr["matches"], page_of["src"], page_of["gen"])
    sizes = {side: [_size(p) for p in pages[side]] for side in ("src", "gen")}
    results = []
    for p in pairs:
        i, j = p["src_page"], p["gen_page"]
        scope = f"source page {i} / generated page {j}"
        ref = _page_doc([r for r in regions["src"] if r["page"] == i], sizes["src"][i - 1], role_of["src"], scope,
                        reads["src"][i]["complete"])
        cand = _page_doc([r for r in regions["gen"] if r["page"] == j], sizes["gen"][j - 1], role_of["gen"], scope,
                         reads["gen"][j]["complete"])
        results.append({**p, "result": calc.compare(ref, cand)})
    paired_s = {p["src_page"] for p in pairs}
    paired_g = {p["gen_page"] for p in pairs}
    unpaired_src = [n for n in range(1, len(pages["src"]) + 1) if n not in paired_s]
    unpaired_gen = [n for n in range(1, len(pages["gen"]) + 1) if n not in paired_g]
    gen_order = [p["gen_page"] for p in pairs]

    if not src_ids and not gen_ids:
        status = "no_regions"
    elif results and not unpaired_src and not unpaired_gen and all(
            r["result"]["status"] in ("compared_scope", "not_applicable") for r in results):
        status = "compared"
    else:
        status = "partial"
    labels = {}
    for side in ("src", "gen"):
        for r in regions[side]:
            role = role_of[side].get(r["id"])
            if role:
                labels.setdefault(role, {})[side] = {"id": r["id"], "role": r["role"], "evidence": r["evidence"]}
    result = {"metric": "M3_global", "engine": calc.METRIC_ID, "status": status,
              "pages": results, "unpaired_src_pages": unpaired_src, "unpaired_gen_pages": unpaired_gen,
              "page_order_preserved": gen_order == sorted(gen_order),
              "roles": labels,
              "unknown_regions": {side: unknown_reason[side] for side in ("src", "gen")},
              "document": None, "document_note": "no document score: the engine compares one page scope",
              "backend": cfg["backend"], "prompt_version": pr.PROMPT_VERSION}
    trace = {"reads": {side: {str(n): rd for n, rd in reads[side].items()} for side in ("src", "gen")},
             "correspondence": corr, "page_match_counts": [{"src_page": i, "gen_page": j, "matched_regions": c}
                                                           for (i, j), c in sorted(counts.items())],
             "page_sizes": sizes}
    (run_dir / "m3.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    (run_dir / "trace.json").write_text(json.dumps(trace, ensure_ascii=False, indent=2), encoding="utf-8")
    return result
