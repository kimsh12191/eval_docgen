"""Stages for ONE pair (resumable). Two modes (m1_semantic.mode):

anchored (default)  the source fixes the field inventory; the generated document is only checked
                    against it, so both are counted in the same units.
  S_src_p<n>        source page -> sections (role, identifying text, bbox); fixed task scope
  R_src_<S>         one source section crop -> fields, groups, relations, records
  G_gen_p<n>        generated page + source section list -> where each section is (found /
                    merged / unresolved), plus extra blocks            (runs together with R_src)
  X_src             source relations between sections, from the node list
  C_<S>             generated crop(s) of a section + that section's source reading -> per field
                    present / absent / unsure (with the label seen), per relation holds, per record
                    valid / invalid, extra fields (same_as marks a field moved from another section)
  E_<block>         fields of a generated block that matches no source section
                    (X_src, C and E run together)
  XC_gen            do the source cross-section relations hold in the generated pages?
  V_verify_<k>      verification over full pages, verify_batch propositions per call
  The answers are turned into the same inputs aggregation uses in whole mode (candidate
  observation, field matches, node map, instance checks), so the scoring rules are unchanged.
whole               R1_source -> R2_candidate -> L_align -> V_verify, each over whole documents
                    (prompt version p1, the mode of the first comparison experiment).

run_dir/run.json holds {"src_images": [...], "cand_images": [...], "seed": int}
(written by runner.py). Independent calls of one stage are sent in parallel and the
subagent relay stops once per stage. Output: run_dir/m1.json, trace.json and the
inputs of aggregation (obs_src.json, obs_cand.json, align.json).
Use the CLI (python -m pipelines.m1_semantic) rather than calling this directly.
"""
from __future__ import annotations

import json
from pathlib import Path

from ..common import anchored, crops
from ..common.adapter import call, parse_json
from ..common.config import ensure
from ..common.stages import CheckError, answer_many
from . import aggregate as ag
from . import checks as ck
from . import anchored_prompts as ap
from . import prompts as pr


def run(run_dir: Path, cfg) -> dict:
    """cfg: the pipeline config (or, for older callers, a backend name)."""
    cfg = ensure(cfg)
    cfg = {**cfg, "_effort": cfg["m1_semantic"].get("effort", {})}   # per-stage reasoning effort (adapter)
    inputs = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    mode = cfg["m1_semantic"]["mode"]
    if mode == "whole":
        return _run_whole(run_dir, cfg, inputs)
    if mode != "anchored":
        raise ValueError(f"m1_semantic.mode must be 'anchored' or 'whole', got {mode!r}")
    return _run_anchored(run_dir, cfg, inputs)


# ---------------------------------------------------------------- shared tail: G
def _score(run_dir, cfg, inputs, src, cand, al, verify_fn, extra_result, extra_trace, unsure_edges=()) -> dict:
    a = ag.score_A(src, cand, al.get("A_matches", []))
    b = ag.score_B_schema(src, cand, al.get("B_node_map", []))
    for eid in unsure_edges:                 # a relation the check could not settle is unknown, not missing
        if eid in b["missing"]:
            b["missing"].remove(eid)
            b["unknown_src"].append(eid)
    checks = al.get("instance_checks", [])
    inst = ag.score_instance(checks)
    pre = {"A": {k: len(v) for k, v in a.items() if isinstance(v, list)},
           "B_schema": {k: len(v) for k, v in b.items() if isinstance(v, list)},
           "B_instance": {k: len(v) for k, v in inst.items()}}
    props = ag.select_propositions(a, b, inst, inputs["seed"], cfg["m1_semantic"]["verify_controls"])
    answers = verify_fn(props, checks) if props else {}
    vlog = ag.apply_verification(a, b, inst, props, answers)
    amb = {x.get("component") for x in al.get("ambiguous", []) if x.get("items")}
    result = ag.finalize(a, b, inst, amb)
    result.update({"backend": cfg["backend"], **extra_result})
    trace = {"pre_verification_counts": pre, "verification_log": vlog,
             "A_detail": a, "B_schema_detail": b, "B_instance_detail": inst,
             "ambiguous": al.get("ambiguous", []),
             "reader_sizes": {k: {c: len(o.get(c, [])) for c in
                                  ("fields", "groups", "schema_edges", "records")}
                              for k, o in (("source", src), ("candidate", cand))}, **extra_trace}
    for name, obj in (("obs_src.json", src), ("obs_cand.json", cand), ("align.json", al)):
        (run_dir / name).write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")
    (run_dir / "trace.json").write_text(json.dumps(trace, ensure_ascii=False, indent=2, default=list),
                                        encoding="utf-8")
    (run_dir / "m1.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    return result


# ---------------------------------------------------------------- whole mode
def _stage(run_dir, name, prompt, images, cfg):
    return parse_json(call(prompt, images, run_dir / name, cfg))


def _run_whole(run_dir: Path, cfg: dict, inputs: dict) -> dict:
    src_imgs, cand_imgs = inputs["src_images"], inputs["cand_images"]
    src = _stage(run_dir, "R1_source", pr.reader_source(), src_imgs, cfg)
    cand = _stage(run_dir, "R2_candidate",
                  pr.reader_candidate(src.get("scope", ""), src.get("exclusions", [])), cand_imgs, cfg)
    al = _stage(run_dir, "L_align", pr.align(src, cand), src_imgs + cand_imgs, cfg)

    def verify(props, checks):
        texts = [(p["qid"], pr.proposition_text(p, src, cand, checks)) for p in props]
        v = _stage(run_dir, "V_verify", pr.verify(texts), src_imgs + cand_imgs, cfg)
        return {q: (x.get("answer") if isinstance(x, dict) else x) for q, x in v.get("answers", {}).items()}

    return _score(run_dir, cfg, inputs, src, cand, al, verify,
                  {"method": "P", "mode": "whole", "prompt_version": pr.PROMPT_VERSION,
                   "context_independence": "separate call per stage"}, {})




# ---------------------------------------------------------------- anchored mode
def _require(errors: dict, what: str) -> None:
    if errors:
        raise CheckError(f"{what} not usable: " + "; ".join(f"{k}: {v}" for k, v in errors.items()))


def _qualify(sid: str, page: int, read: dict, external: set = frozenset()) -> dict:
    """Prefix every id of one section reading with the section id (p1-S2.f3). Ids in external (the
    first part of the same table, for a later part) are already qualified and stay as they are."""
    def q(x):
        if x in external:
            return x
        return f"{sid}.{x}" if isinstance(x, str) and x else x

    def ev(e):
        region = e.get("region", "") if isinstance(e, dict) else (e or "")
        return {"page": page, "section": sid, "region": region}

    out = {"truncated": read["truncated"]}
    for k in ("fields", "groups"):
        out[k] = [{**x, "id": q(x["id"]), "section": sid, "evidence": ev(x.get("evidence"))} for x in read[k]]
    out["records"] = [{**r, "id": q(r["id"]), "section": sid, "group_id": q(r.get("group_id")),
                       "member_ids": [q(m) for m in (r.get("member_ids") or []) if isinstance(m, str)],
                       "evidence": ev(r.get("evidence"))} for r in read["records"]]
    out["schema_edges"] = [{**e, "id": q(e["id"]), "source": q(e["source"]), "target": q(e["target"]),
                            "section": sid} for e in read["schema_edges"]]
    out["instance_audit"] = [{**a, "id": q(a["id"]), "record_id": q(a.get("record_id")), "section": sid}
                             for a in read["instance_audit"]]
    out["unknown"] = [{"section": sid, "item": u} for u in read["unknown"]]
    return out


def _merge(sections: list[dict], reads: dict, cross: list, complete: bool) -> dict:
    """The source observation: every section reading plus the cross-section relations."""
    obs = {"scope": ap.SCOPE, "exclusions": ap.EXCLUSIONS, "sections": sections,
           "complete": complete and not any(r["truncated"] for r in reads.values()),
           "truncated_sections": [sid for sid, r in reads.items() if r["truncated"]],
           "fields": [], "groups": [], "records": [], "schema_edges": [], "instance_audit": [], "unknown": []}
    for s in sections:
        r = reads[s["id"]]
        for k in ("fields", "groups", "records", "schema_edges", "instance_audit", "unknown"):
            obs[k] += r[k]
    obs["schema_edges"] += cross
    return obs


def possible_duplicates(sections: list[dict], reads: dict, root: dict | None = None) -> list[dict]:
    """Fields with the same label in two sections whose boxes overlap on the same page: one field may
    have been read twice through a crop margin. Diagnostic only (trace.json); scores are unchanged."""
    def norm(x):
        return "".join(str(x.get("label") or "").split())

    out = []
    for i, a in enumerate(sections):
        for b in sections[i + 1:]:
            x, y = a["bbox"], b["bbox"]
            if a["page"] != b["page"]:
                continue
            w, h = min(x[2], y[2]) - max(x[0], y[0]), min(x[3], y[3]) - max(x[1], y[1])
            small = min((x[2] - x[0]) * (x[3] - x[1]), (y[2] - y[0]) * (y[3] - y[1]))
            if w <= 0 or h <= 0 or w * h < 0.2 * small:   # touching boxes share labels by design
                continue
            if root and root.get(a["id"], a["id"]) == root.get(b["id"], b["id"]):
                continue                      # parts of one split table repeat its column labels
            labels_b = {}
            for f in reads[b["id"]]["fields"]:
                labels_b.setdefault(norm(f), []).append(f["id"])
            for f in reads[a["id"]]["fields"]:
                if norm(f) and norm(f) in labels_b:
                    out.append({"label": f.get("label"), "fields": [f["id"]] + labels_b[norm(f)]})
    return out


def table_roots(sections: list[dict]) -> dict:
    """Section id -> id of the first part of its table (itself when it is not a later part)."""
    cont = {s["id"]: s.get("continues") for s in sections}
    out = {}
    for sid in cont:
        r, seen = sid, set()
        while cont.get(r) and r not in seen:
            seen.add(r)
            r = cont[r]
        out[sid] = r
    return out


def _rows_before(sections: list[dict], reads: dict, root: dict) -> dict:
    """For each later table part: how many rows (records) the earlier parts of its table hold."""
    seen, out = {}, {}
    for s in sections:                    # sections are in reading order, parts top to bottom
        r = root[s["id"]]
        out[s["id"]] = seen.get(r, 0)
        seen[r] = seen.get(r, 0) + len(reads[s["id"]]["records"])
    return out


def section_states(sections: list[dict], located: dict[int, dict]) -> tuple[dict, list[dict]]:
    """Where each source section is in the generated document. Returns (state per section id, extra
    blocks). state: {"state": found|merged|unknown|missing, "occurrences": [{page, bbox, clipped}], ...}."""
    got = anchored.collect(located)
    found, merged, unres = got["found"], got["merged"], got["unresolved"]
    state = {}
    for s in sections:
        sid = s["id"]
        if sid in found:
            state[sid] = {"state": "found", "occurrences": found[sid]}
        elif sid in merged and merged[sid]["with"] in found:
            state[sid] = {"state": "merged", "with": merged[sid]["with"], "occurrences": found[merged[sid]["with"]]}
        elif sid in merged:
            state[sid] = {"state": "unknown", "reason": f"merged into {merged[sid]['with']}, which was not found",
                          "occurrences": []}
        elif sid in unres:
            state[sid] = {"state": "unknown", "reason": f"boundary not visible on page {unres[sid]['page']}",
                          "occurrences": []}
        else:
            state[sid] = {"state": "missing", "occurrences": []}
    return state, got["extra"]


def build_candidate(src: dict, states: dict, compares: dict, extra_reads: dict, cross_holds: dict):
    """Turn the generated-side answers into aggregation inputs.

    src: source observation; states: section states; compares: section id -> checked compare answer
    (a section whose compare failed is absent here); extra_reads: block id -> checked extra-block
    answer; cross_holds: cross-section relation id -> yes|no|unsure.
    Returns (candidate observation, align {A_matches, B_node_map, instance_checks}, unsure relation
    ids, per-field log)."""
    by_section = {s["id"]: states[s["id"]] for s in src["sections"]}
    fields = {f["id"]: f for f in src["fields"]}

    # 1. each source field: present / absent / unsure where its section was checked
    status = {}
    for f in src["fields"]:
        st = by_section[f["section"]]
        if st["state"] == "missing":
            status[f["id"]] = {"status": "absent", "seen_label": "", "why": "section not found"}
        elif st["state"] == "unknown":
            status[f["id"]] = {"status": "unsure", "seen_label": "", "why": st.get("reason", "section unknown")}
        elif f["section"] not in compares:
            status[f["id"]] = {"status": "unsure", "seen_label": "", "why": "section check failed"}
        else:
            status[f["id"]] = dict(compares[f["section"]]["fields"][f["id"]])

    # 2. extra fields; one marked same_as an absent source field is that field, moved
    extras = [{**x, "where": sid} for sid, c in compares.items() for x in c["extra_fields"]]
    extras += [{**x, "where": bid} for bid, e in extra_reads.items() for x in e["fields"]]
    kept_extras = []
    for x in extras:
        same = x.get("same_as")
        if same in status and status[same]["status"] in ("absent", "unsure") and "moved_to" not in status[same]:
            status[same] = {"status": "present", "seen_label": x["label"], "moved_to": x["where"]}
        else:
            kept_extras.append(x)

    # 3. candidate observation, written with source ids prefixed "g:"
    def g(i):
        return f"g:{i}"
    cand = {"fields": [], "groups": [], "records": [], "schema_edges": []}
    for fid, st in status.items():
        if st["status"] == "present":
            cand["fields"].append({"id": g(fid), "label": st["seen_label"], "type": fields[fid].get("type", ""),
                                   "role_path": fields[fid].get("role_path", ""),
                                   "evidence": st.get("moved_to") or fields[fid]["section"]})
    for k, x in enumerate(kept_extras, 1):
        cand["fields"].append({"id": f"g:x{k}", "label": x["label"], "type": x["type"], "evidence": x["where"],
                               "extra": True})
    checked = {sid for sid, st in by_section.items() if st["state"] in ("found", "merged")}
    for grp in src["groups"]:
        if grp["section"] in checked:
            cand["groups"].append({"id": g(grp["id"]), "role": grp.get("role", "")})
    for r in src["records"]:
        if r["section"] in checked:
            cand["records"].append({"id": g(r["id"]), "group_id": g(r.get("group_id")),
                                    "semantic_content_class": r.get("semantic_content_class", "")})
    in_cand = {x["id"] for k in ("fields", "groups", "records") for x in cand[k]}

    # 4. relations: a source relation that holds is a candidate relation between the same nodes
    unsure, pairs = [], set()

    def add_edge(eid, e):
        s, t = g(e["source"]), g(e["target"])
        key = (s, e["predicate"], t)
        if s in in_cand and t in in_cand and key not in pairs:
            pairs.add(key)
            cand["schema_edges"].append({"id": eid, "source": s, "predicate": e["predicate"], "target": t})

    for e in src["schema_edges"]:
        if e["id"] in cross_holds:
            holds = cross_holds[e["id"]]
        elif e.get("section") in compares:
            holds = compares[e["section"]]["relations"].get(e["id"], "unsure")
        elif by_section.get(e.get("section"), {}).get("state") == "missing":
            holds = "no"
        else:
            holds = "unsure"
        if holds == "yes":
            add_edge(g(e["id"]), e)
        elif holds == "unsure":
            unsure.append(e["id"])
    k = 0
    for sid, c in compares.items():
        for e in c["extra_relations"]:
            k += 1
            add_edge(f"g:xe{k}", e)

    # 5. aggregation inputs
    matches, node_map = [], []
    for fid, st in status.items():
        if st["status"] == "present":
            matches.append({"src": fid, "cand": g(fid), "verdict": "equivalent"})
            node_map.append({"src": fid, "cand": g(fid), "verdict": "equivalent"})
        elif st["status"] == "unsure":
            matches.append({"src": fid, "cand": None, "verdict": "unknown"})
            node_map.append({"src": fid, "cand": None, "verdict": "unknown"})
    for x in src["groups"] + src["records"]:
        st = by_section[x["section"]]["state"]
        if st in ("found", "merged"):
            node_map.append({"src": x["id"], "cand": g(x["id"]), "verdict": "equivalent"})
        elif st == "unknown":
            node_map.append({"src": x["id"], "cand": None, "verdict": "unknown"})
    checks = []
    moved_rows = {x["same_as"]: (sid, x) for sid, c in compares.items() for x in c.get("extra_records", [])
                  if x.get("same_as")}
    for sid, c in compares.items():
        for rid, r in c["records"].items():
            if r["status"] == "absent":
                if rid in moved_rows:              # checked where it went
                    where, x = moved_rows[rid]
                    checks.append({"id": f"I:{rid}", "record_id": g(rid), "constraint": x["constraint"]
                                   or f"moved to {where}", "status": x["status"], "evidence": where})
                continue                           # a removed row is not an instance error
            checks.append({"id": f"I:{rid}", "record_id": g(rid), "constraint": r["constraint"],
                           "status": r["status"], "evidence": sid})
    align = {"A_matches": matches, "B_node_map": node_map, "instance_checks": checks, "ambiguous": []}
    return cand, align, unsure, status


def _crop_all(pages: list[str], items: list[tuple[str, int, list]], folder: Path, opt: dict) -> dict:
    """items: (name, page, bbox) -> {name: png path}."""
    out = {}
    for name, page, bbox in items:
        png = folder / f"{name}.png"
        crops.crop(pages[page - 1], bbox, png, opt["crop_margin"], opt["crop_min_width"], opt["crop_max_scale"])
        out[name] = str(png)
    return out


def _run_anchored(run_dir: Path, cfg: dict, inputs: dict) -> dict:
    opt = cfg["m1_semantic"]
    retries = opt["format_retries"]
    pages = {"src": inputs["src_images"], "gen": inputs["cand_images"]}

    # 1. source sections, one call per source page (long tables come split into row parts)
    got, err = answer_many({n: (run_dir / f"S_src_p{n}", ap.source_sections(n, len(pages["src"]),
                                                                          opt["table_rows_per_section"]), [img],
                                ck.source_sections) for n, img in enumerate(pages["src"], 1)}, cfg, retries)
    _require({f"source p{n}": v for n, v in err.items()}, "source sections")
    sections = [{**s, "id": f"p{n}-{s['id']}", "page": n,
                 "continues": f"p{n}-{s['continues']}" if s["continues"] else None}
                for n in sorted(got) for s in got[n]["sections"]]
    src_complete = all(got[n]["complete"] for n in got)
    sec_ids = [s["id"] for s in sections]
    root = table_roots(sections)
    src_crops = _crop_all(pages["src"], [(s["id"], s["page"], s["bbox"]) for s in sections],
                          run_dir / "crops" / "src", opt)

    # 2. source section readings (first parts), and where the sections are in the generated pages
    heads = [s for s in sections if not s["continues"]]
    jobs = {("R", s["id"]): (run_dir / f"R_src_{s['id']}", ap.section_reader(s["page"], s["role"], s["evidence"]),
                             [src_crops[s["id"]]], ck.section_read) for s in heads}
    if sections:
        jobs.update({("G", n): (run_dir / f"G_gen_p{n}", ap.locate(n, len(pages["gen"]), sections), [img],
                                lambda a: anchored.check_locate(a, sec_ids))
                     for n, img in enumerate(pages["gen"], 1)})
    got, err = answer_many(jobs, cfg, retries)
    _require({f"{k[0]}:{k[1]}": v for k, v in err.items()}, "source readings / generated locations")
    page_of = {s["id"]: s["page"] for s in sections}
    reads = {s["id"]: _qualify(s["id"], s["page"], got[("R", s["id"])]) for s in heads}
    states, extra_blocks = section_states(sections, {n: got[("G", n)] for (kind, n) in got if kind == "G"})

    # 3. later parts of split tables, read with the ids of their table's first part
    tails = [s for s in sections if s["continues"]]
    jobs = {}
    for s in tails:
        first = reads[root[s["id"]]]
        known = {x["id"] for k in ("fields", "groups", "records") for x in first[k]}
        jobs[s["id"]] = (run_dir / f"R_cont_{s['id']}", ap.continuation_reader(s["page"], s["evidence"], first),
                         [src_crops[s["id"]]], lambda a, kn=known: ck.section_read(a, kn))
    got, err = answer_many(jobs, cfg, retries)
    _require(err, "later table parts")
    for s in tails:
        first = reads[root[s["id"]]]
        known = {x["id"] for k in ("fields", "groups", "records") for x in first[k]}
        reads[s["id"]] = _qualify(s["id"], s["page"], got[s["id"]], known)
    reads = {sid: reads[sid] for sid in sec_ids}       # section order

    gen_crops = {}
    for sid, st in states.items():
        names = [(f"{sid}_{k}", o["page"], o["bbox"]) for k, o in enumerate(st["occurrences"], 1)]
        made = _crop_all(pages["gen"], names, run_dir / "crops" / "gen", opt)
        gen_crops[sid] = [made[n] for n, _, _ in names]
    block_crops = _crop_all(pages["gen"], [(b["id"], b["page"], b["bbox"]) for b in extra_blocks],
                            run_dir / "crops" / "gen", opt)
    rows_before = _rows_before(sections, reads, root)

    # 4. source cross-section relations, section checks, extra blocks
    node_section = {x["id"]: sid for sid, r in reads.items() for k in ("fields", "groups", "records") for x in r[k]}
    all_fields = [f for sid in sec_ids for f in reads[sid]["fields"]]
    all_records = [r for sid in sec_ids for r in reads[sid]["records"]]
    group_role = {g["id"]: g.get("role", "") for sid in sec_ids for g in reads[sid]["groups"]}
    jobs = {}
    if len(sections) > 1:
        jobs["X"] = (run_dir / "X_src", ap.cross_sections(ap.node_inventory(sections, reads)), pages["src"],
                     lambda a: ck.cross_edges(a, node_section))
    for s in sections:
        sid = s["id"]
        if gen_crops[sid]:
            others = [f for f in all_fields if f["section"] != sid]
            note = (f" This section is a later part of the table of section {root[sid]}: its rows are the "
                    f"rows after the first {rows_before[sid]} rows of that table, and the image may show the "
                    f"whole table." if s["continues"] else "")
            other_recs = [{**r, "group_role": group_role.get(r.get("group_id"), "")} for r in all_records
                          if r["section"] != sid]
            jobs[("C", sid)] = (run_dir / f"C_{sid}", ap.compare(sid, s["role"], reads[sid], others, note, other_recs),
                                gen_crops[sid],
                                lambda a, r=reads[sid], o={f["id"] for f in others}, orr={x["id"] for x in other_recs}:
                                ck.compare(a, r, o, orr))
    for b in extra_blocks:
        jobs[("E", b["id"])] = (run_dir / f"E_{b['id']}", ap.extra_block(all_fields), [block_crops[b["id"]]],
                                lambda a: ck.extra_block(a, set(node_section)))
    got, err = answer_many(jobs, cfg, retries)
    _require({"X": err["X"]} if "X" in err else {}, "source cross-section relations")
    cross = got.get("X", {"edges": [], "dropped": []})
    compares = {k[1]: v for k, v in got.items() if isinstance(k, tuple) and k[0] == "C"}
    extra_reads = {k[1]: v for k, v in got.items() if isinstance(k, tuple) and k[0] == "E"}
    stage_errors = {f"{k[0]}:{k[1]}" if isinstance(k, tuple) else k: v for k, v in err.items()}

    # 5. do the cross-section relations hold in the generated document?
    src = _merge(sections, reads, cross["edges"], src_complete)
    cross_holds = {}
    if cross["edges"]:
        ids = [e["id"] for e in cross["edges"]]
        label_of = {x["id"]: ap.label(x) for k in ("fields", "groups", "records") for x in src[k]}
        got, err = answer_many({"XC": (run_dir / "XC_gen", ap.cross_check(cross["edges"], label_of), pages["gen"],
                                       lambda a: ck.cross_check(a, ids))}, cfg, retries)
        cross_holds = got.get("XC", {i: "unsure" for i in ids})
        if err:
            stage_errors["XC"] = err["XC"]

    cand, al, unsure, field_log = build_candidate(src, states, compares, extra_reads, cross_holds)
    unread_blocks = [b["id"] for b in extra_blocks if b["id"] not in extra_reads]
    if unread_blocks:                        # extra fields may be uncounted: A cannot be settled
        al["ambiguous"].append({"component": "A", "items": unread_blocks, "reason": "extra block not read"})

    # 6. verification in batches over the full pages; unanswered -> unknown
    batches_log = []

    def verify(props, checks):
        n = max(1, opt["verify_batch"])
        vjobs = {}
        for k in range(0, len(props), n):
            chunk = props[k:k + n]
            texts = [(p["qid"], ap.proposition(p, src, cand, checks)) for p in chunk]
            qids = [p["qid"] for p in chunk]
            name = f"V_verify_{k // n + 1}"
            vjobs[name] = (run_dir / name, ap.verify(texts, len(pages["src"]), len(pages["gen"])),
                           pages["src"] + pages["gen"], lambda a, q=qids: ck.answers(a, q))
            batches_log.append({"call": name, "qids": qids})
        vgot, verr = answer_many(vjobs, cfg, retries)
        for b in batches_log:
            b["error"] = verr.get(b["call"])
        return {q: a for part in vgot.values() for q, a in part.items()}

    trace_extra = {"sections": sections, "section_states": states, "extra_blocks": extra_blocks,
                   "possible_duplicates": possible_duplicates(sections, reads, root),
                   "field_checks": field_log, "cross_dropped": cross["dropped"], "cross_holds": cross_holds,
                   "stage_errors": stage_errors, "crops": {"src": src_crops, "gen": gen_crops, "blocks": block_crops},
                   "verification_batches": batches_log}
    return _score(run_dir, cfg, inputs, src, cand, al, verify,
                  {"method": "P", "mode": "anchored", "prompt_version": ap.PROMPT_VERSION,
                   "context_independence": "source read alone; generated checked against the source list",
                   "complete": src["complete"],
                   "sections": {sid: st["state"] for sid, st in states.items()}}, trace_extra, unsure)
