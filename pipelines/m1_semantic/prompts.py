"""Prompt builders for whole mode (stages R1, R2, L, V). Anchored mode: anchored_prompts.py.

Instruction text is taken verbatim from the M1 skill references
(skills/docgen-m1-semantic/references/v4_*.md) so pipeline and skill share the same wording; only the
stage split, the output schema and the fixed discretion rules
(README.md) are added here. PROMPT_VERSION is recorded.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

PROMPT_VERSION = "p1-2026-12-08"
SNAP = Path(__file__).resolve().parents[2] / "skills" / "docgen-m1-semantic" / "references"


def _strip_links(t: str) -> str:
    # research links point outside the run workspace; keep anchor text only
    return re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", t)


def _read(name):
    return _strip_links((SNAP / name).read_text(encoding="utf-8"))


def _section(text: str, start: str, end: str | None) -> str:
    i = text.index(start)
    j = text.index(end, i) if end else len(text)
    return text[i:j].strip()


READER = _read("v4_reader.md")
ALIGN = _read("v4_alignment.md")
SPEC = _read("v4_spec.md")

SCOPE_RULE = _section(SPEC, "Set neutral task scope", "Record missing pages")
SPEC_A = _section(SPEC, "## A: semantic field inventory", "## B: semantic relations")
SPEC_B = _section(SPEC, "## B: semantic relations", "B.raw_score = min")
ALIGN_1_4 = _section(ALIGN, "## 1. Semantic equivalence", "## 5. Small-defect verification")
ALIGN_5 = _section(ALIGN, "## 5. Small-defect verification", "### Atomic verification")

NO_VALUES = ("Do not output field values at all (no masked values either); record only "
             "state visible/blank/uncertain.")
EDGE_RULE = ("Use exactly these predicates: belongs_to, qualified_by, paired_with, "
             "record_schema. Edge source/target must be ids of fields, groups or records "
             "in this JSON.")


def reader_source() -> str:
    return f"""You are one call in a fixed pipeline. Read ONE image set (the source document).

{READER}

Task scope rule (decide it now from this image only; it will be frozen and reused):
{SCOPE_RULE}

Extra rules: {NO_VALUES} {EDGE_RULE}
Add two top-level keys to the JSON: "scope" (one paragraph stating what is in scope) and
"exclusions" (list). Return one JSON object."""


def reader_candidate(scope: str, exclusions: list) -> str:
    return f"""You are one call in a fixed pipeline. Read ONE image set (the candidate document).

{READER}

Frozen task scope (decided earlier from another image set; apply it, do not change it):
scope: {scope}
exclusions: {json.dumps(exclusions, ensure_ascii=False)}

Extra rules: {NO_VALUES} {EDGE_RULE}
Return one JSON object."""


ALIGN_SCHEMA = """{
 "A_matches": [{"src": "<source field id>", "cand": "<candidate field id>",
                "verdict": "equivalent|incompatible|unknown", "reason": "..."}],
 "B_node_map": [{"src": "<source field/group/record id>", "cand": "<candidate id>",
                 "verdict": "equivalent|unknown", "reason": "..."}],
 "ambiguous": [{"component": "A|B_schema|B_instance", "items": ["ids"], "reason": "..."}],
 "instance_checks": [{"id": "ic1", "record_id": "<candidate record id>",
                      "constraint": "...", "status": "valid|invalid|unknown",
                      "rule_evidence": "visible caption/header/formula used",
                      "evidence": "page/region"}],
 "notes": "..."
}"""


WHOLE_INTRO = "Image 1 is the source, image 2 is the candidate."


def align(src_obs: dict, cand_obs: dict, intro: str = WHOLE_INTRO, extra_rules: str = "") -> str:
    return f"""You are one call in a fixed pipeline. Both observations below were frozen by
separate reader calls. {intro}

Definitions (from the active specification):
{SPEC_A}

{SPEC_B}

Alignment protocol:
{ALIGN_1_4}

Pipeline rules for this call:
- List only correspondences you support with evidence. Leave a node out of every list if it
  has no counterpart; counting missing/extra items and enforcing one-to-one is done by code.
- A_matches: field-to-field, role may be ignored for A. B_node_map: one role-aware map over
  fields AND groups (and records if needed); the code transports every source schema edge
  through this map and checks the candidate has the same predicate between mapped endpoints.
- If you cannot settle a material correspondence, put it in "ambiguous".
- instance_checks: audit the candidate's records. Accept as rules only what is visible in the
  images (captions, headers, axis labels, formulas). If a check needs an external business
  rule, status unknown.
- Do not compute scores.{extra_rules}

SOURCE observation:
{json.dumps(src_obs, ensure_ascii=False)}

CANDIDATE observation:
{json.dumps(cand_obs, ensure_ascii=False)}

Return one JSON object with this schema:
{ALIGN_SCHEMA}"""


def _describe(obs, nid):
    for coll in ("fields", "groups", "records"):
        for x in obs.get(coll, []):
            if x.get("id") == nid:
                lab = x.get("label") or x.get("role") or x.get("semantic_content_class") or ""
                return f'{coll[:-1]} "{lab}" (type {x.get("type", "-")}, role {x.get("role_path", x.get("role", "-"))}, {x.get("evidence", "")})'
    return f"node {nid}"


def _edge(obs, eid):
    for e in obs.get("schema_edges", []):
        if e["id"] == eid:
            return (f'{_describe(obs, e["source"])} --{e.get("predicate")}--> '
                    f'{_describe(obs, e["target"])}')
    return eid


def proposition_text(p, src, cand, checks):
    k, t = p["kind"], p["target"]
    if k == "field_missing":
        return f"The candidate (image 2) contains a field equivalent to source {_describe(src, t)}."
    if k == "field_extra":
        return f"The source (image 1) contains a field equivalent to candidate {_describe(cand, t)}."
    if k == "edge_missing":
        return f"The candidate (image 2) shows the relation equivalent to source: {_edge(src, t)}."
    if k == "edge_extra":
        return f"The source (image 1) shows the relation equivalent to candidate: {_edge(cand, t)}."
    if k == "instance_invalid":
        c = next(c for c in checks if c["id"] == t)
        return (f"In the candidate (image 2), record {_describe(cand, c.get('record_id'))} "
                f"violates this constraint, by visible evidence: {c.get('constraint')}")
    if k == "control_match":
        return (f"Source {_describe(src, t[0])} and candidate {_describe(cand, t[1])} are the "
                f"same business field.")
    raise ValueError(k)


def verify(props_text: list[tuple[str, str]]) -> str:
    lines = "\n".join(f'- {qid}: {txt}' for qid, txt in props_text)
    return f"""You are an independent checker. Image 1 is the source document, image 2 the
candidate. You have not seen any previous analysis or score. Decide each proposition from the
images only.

{ALIGN_5}

Propositions:
{lines}

Answer "true", "false" or "unknown" for each. Return one JSON object:
{{"answers": {{"<qid>": {{"answer": "true|false|unknown", "evidence": "page/region"}}}}}}"""
