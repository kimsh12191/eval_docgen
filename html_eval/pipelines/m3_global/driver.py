"""Stages for ONE pair (resumable): source chunks -> where they are in the generated document -> score.

run_dir/run.json holds {"src_images", "cand_images", "seed"} (written by the runner).
Call folders under run_dir:
  R_src_p<n>   one call per source page: the page's chunks (role, literal evidence, bbox). The source
               fixes the chunks, so both documents are divided the same way.
  R_gen_p<n>   one call per generated page, given the source chunk list (ids, roles, evidence; no
               positions): which chunks are on this page (found, merged with another, or boundary not
               visible) and which other chunks the page has (extra).
  X_src_p<n>   only when the generated pages have extra chunks: one call per source page, given
               the extra chunks (ids, roles, evidence; no positions): which of them this source page
               shows. The source reader skips small blocks now and then (a header line, a sheet
               number); such a block is then found in the generated page as "extra" although the
               source has it. An extra chunk found back in the source is no defect: it joins the
               source chunks (source box from this call, generated box from the extra) and is scored
               like them. One the source shows without a visible boundary is dropped from both.
               Only extra chunks the source does not show are defects.
Independent calls of one stage are sent in parallel and all requested before stopping, so the
subagent relay stops two or three times per pair. A malformed answer is asked again up to
m3_global.format_retries times; a page answer that stays unusable fails the pair.

Each source chunk ends up as
  found     its first occurrence (by page); further occurrences count as extra chunks (duplicates)
  merged    no own block: it takes the box of the chunk it merged with (if that one was found)
  missing   on no page
  unknown   boundary not visible, or merged into a chunk that was not found; counted as a chunk
            whose position was not kept (an A defect), never left out
Scoring: structure.py (defect counts -> common/scoring.py). Verdict: pass with no defect, else fail.
Source areas the reader could not read (source_unresolved) are not the generation's fault: reported,
not counted. A chunk on another page than in the source fails A (its stacked box is a
page away) and keeps B if its order is kept; it is also listed in page_moves, with the page counts,
so a page overflow is reported as such and not only as a lower A.
Output: run_dir/m3.json and run_dir/trace.json.
"""
from __future__ import annotations

import json
from pathlib import Path

from ..common import anchored
from ..common.config import ensure
from ..common.scoring import POLICY, first_of, summary
from ..common.stages import CheckError, answer_many
from . import checks, structure
from . import prompts as pr


def _require(errors: dict, what: str) -> None:
    if errors:
        raise CheckError(f"{what} not usable: " + "; ".join(f"{k}: {v}" for k, v in errors.items()))


def assemble(chunks: list[dict], located: dict[int, dict]) -> tuple[dict, list[dict]]:
    """chunks: source chunks [{id, ...}]; located: generated page -> checked answer.
    Returns (state per source chunk id, extra chunks)."""
    got = anchored.collect(located)
    found, merged, unres = got["found"], got["merged"], got["unresolved"]
    extra = [{**e, "kind": "extra"} for e in got["extra"]]
    state = {}
    for c in chunks:
        cid = c["id"]
        if cid in found:
            first, *dups = found[cid]
            state[cid] = {"state": "found", **first}
            extra += [{"id": f"dup:{cid}@p{d['page']}", "page": d["page"], "bbox": d["bbox"], "role": c["role"],
                       "evidence": c["evidence"], "kind": "duplicate"} for d in dups]
        elif cid in merged:
            target = found.get(merged[cid]["with"])
            if target:
                state[cid] = {"state": "merged", "with": merged[cid]["with"], "page": target[0]["page"],
                              "bbox": target[0]["bbox"]}
            else:
                state[cid] = {"state": "unknown", "reason": f"merged into {merged[cid]['with']}, which was not found"}
        elif cid in unres:
            why = unres[cid].get("reason") or ""
            state[cid] = {"state": "unknown", "reason": f"boundary not visible on page {unres[cid]['page']}"
                          + (f": {why}" if why else "")}
        else:
            state[cid] = {"state": "missing"}
    return state, extra


def recover(chunks: list[dict], state: dict, extra: list[dict], back: dict[int, dict]):
    """back: source page -> backcheck() answer for the extra chunks. An extra chunk the source shows is
    no extra: with a source box it joins the chunks (found where the generated reader saw it), without
    one (boundary not visible in the source) it is dropped. Returns (chunks, state, extra, recovered)."""
    where, unclear = {}, {}
    for n in sorted(back):
        for f in back[n]["found"]:
            where.setdefault(f["id"], {"page": n, "bbox": f["bbox"]})
        for u in back[n]["unresolved"]:
            unclear.setdefault(u["id"], {"page": n, "reason": u["reason"]})
    chunks, state = list(chunks), dict(state)
    kept, recovered = [], []
    for e in extra:
        if e["kind"] == "extra" and e["id"] in where:
            src = where[e["id"]]
            chunks.append({"id": e["id"], "role": e["role"], "evidence": e["evidence"], "page": src["page"],
                           "bbox": src["bbox"], "recovered": True})
            state[e["id"]] = {"state": "found", "page": e["page"], "bbox": e["bbox"]}
            recovered.append({**e, "src_page": src["page"], "src_bbox": src["bbox"], "how": "found"})
        elif e["kind"] == "extra" and e["id"] in unclear:
            recovered.append({**e, "src_page": unclear[e["id"]]["page"], "src_bbox": None, "how": "unresolved",
                              "reason": unclear[e["id"]]["reason"]})
        else:
            kept.append(e)
    return chunks, state, kept, recovered


def _chunk_row(c: dict, st: dict, kept) -> dict:
    row = {"id": c["id"], "role": c["role"], "evidence": c["evidence"], "src_page": c["page"], "src_bbox": c["bbox"],
           "state": st["state"], "gen_page": st.get("page"), "gen_bbox": st.get("bbox"), "position_kept": kept,
           "page_changed": st.get("page") is not None and st["page"] != c["page"],
           "recovered": c.get("recovered") is True}
    for k in ("with", "reason", "clipped"):
        if k in st:
            row[k] = st[k]
    return row


def run(run_dir: Path, cfg) -> dict:
    cfg = ensure(cfg)
    retries = cfg["m3_global"]["format_retries"]
    inputs = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    pages = {"src": inputs["src_images"], "gen": inputs["cand_images"]}

    # 1. source pages: the chunks
    got, err = answer_many({n: (run_dir / f"R_src_p{n}", pr.page(n, len(pages["src"])), [img], checks.page)
                            for n, img in enumerate(pages["src"], 1)}, cfg, retries)
    _require({f"source p{n}": v for n, v in err.items()}, "source page readings")
    src_reads = {n: got[n] for n in sorted(got)}
    chunks = [{**r, "id": f"p{n}.{r['id']}", "page": n} for n, rd in src_reads.items() for r in rd["regions"]]
    src_unresolved = [{**u, "page": n} for n, rd in src_reads.items() for u in rd["unresolved"]]
    ids = [c["id"] for c in chunks]

    # 2. generated pages: where the source chunks are, and extra chunks
    got, err = answer_many({n: (run_dir / f"R_gen_p{n}", pr.locate(n, len(pages["gen"]), chunks), [img],
                                lambda a: anchored.check_locate(a, ids))
                            for n, img in enumerate(pages["gen"], 1)}, cfg, retries)
    _require({f"generated p{n}": v for n, v in err.items()}, "generated page readings")
    located = {n: got[n] for n in sorted(got)}
    state, extra = assemble(chunks, located)

    # 3. back-check: generated-only chunks the source reader may have skipped
    back = {}
    asked = [e for e in extra if e["kind"] == "extra"]
    if asked:
        xids = [e["id"] for e in asked]
        got, err = answer_many({n: (run_dir / f"X_src_p{n}", pr.backcheck(n, len(pages["src"]), asked), [img],
                                    lambda a: checks.backcheck(a, xids))
                                for n, img in enumerate(pages["src"], 1)}, cfg, retries)
        _require({f"source back-check p{n}": v for n, v in err.items()}, "source back-check")
        back = {n: got[n] for n in sorted(got)}
    chunks, state, extra, recovered = recover(chunks, state, extra, back)

    # 4. score on the stacked page plane
    src_box = {c["id"]: structure.stacked(c["page"], c["bbox"]) for c in chunks}
    gen_box = {cid: structure.stacked(s["page"], s["bbox"]) for cid, s in state.items() if "bbox" in s}
    unknown = {cid for cid, s in state.items() if s["state"] == "unknown"}
    sc = structure.score(src_box, gen_box, [{"id": e["id"], "box": structure.stacked(e["page"], e["bbox"])}
                                            for e in extra], unknown, first_of(cfg),
                          tuple(cfg["m3_global"].get("overlap_band", structure.OVERLAP_BAND)))
    kept = {n["id"]: n["overlap"] for n in sc["A"]["nodes"]}
    defects = sc["A"]["defects"] + sc["B"]["defects"]
    if not chunks and not extra:
        status = "no_regions"
    else:
        status = "fail" if defects else "pass"
    result = {"metric": "M3_global", "engine": structure.METRIC_ID, "scoring_policy": POLICY,
              "first_defect_score": first_of(cfg), "status": status, "defects": defects,
              "overall": summary({"A": sc["A"]["defects"], "B": sc["B"]["defects"]}, first_of(cfg)),
              "A": {k: sc["A"][k] for k in ("score", "defects", "raw", "passed", "total", "failed", "unknown", "extra")},
              "B": {k: sc["B"][k] for k in ("score", "defects", "out_of_order", "raw", "agreeing_pairs", "pairs",
                                            "paired_chunks")},
              "chunks": [_chunk_row(c, state[c["id"]], kept.get(c["id"])) for c in chunks],
              "extra": extra, "recovered": recovered, "source_unresolved": src_unresolved,
              "disagreeing_pairs": sc["B"]["disagreeing"],
              "pages": {"src": len(pages["src"]), "gen": len(pages["gen"]),
                        "count_changed": len(pages["src"]) != len(pages["gen"])},
              "page_moves": [{"id": c["id"], "role": c["role"], "src_page": c["page"], "gen_page": state[c["id"]]["page"]}
                             for c in chunks if state[c["id"]].get("page") not in (None, c["page"])],
              "backend": cfg["backend"], "prompt_version": pr.PROMPT_VERSION}
    trace = {"source_reads": {str(n): rd for n, rd in src_reads.items()},
             "generated_locations": {str(n): a for n, a in located.items()},
             "source_backcheck": {str(n): a for n, a in back.items()}}
    (run_dir / "m3.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    (run_dir / "trace.json").write_text(json.dumps(trace, ensure_ascii=False, indent=2), encoding="utf-8")
    return result
