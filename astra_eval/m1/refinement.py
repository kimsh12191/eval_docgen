"""Ordered M1 evidence stages. No model calls or evaluation annotations here."""
from . import binding_roles, relation_graph
from .records.comparison import compare as compare_records
from .proposals import (
    adjudicate, anchors, certain, design, fixed_bindings, overlaps, shortlist,
)


def _usable_pair(src, gen):
    if any(p['error'] or not p['words'] or not p['blocks'] for p in src + gen):
        return False
    return [p['digest'] for p in src] != [p['digest'] for p in gen]


def _needs_relation(metric, confirmed):
    return not metric['B']['defects'] and not any(c['axis'] == 'B' for c in confirmed)


def _direct_evidence(src, gen, metric, candidates):
    confirmed = [
        dict(c, evidence='empty bordered cell, local consensus and no matching text')
        for c in candidates if not metric['A']['defects'] and certain(c, metric, gen)
    ]
    if not metric['B']['defects']:
        for c in candidates:
            if not c.get('swapped'):
                continue
            boxes = fixed_bindings(src, gen, metric, c)
            if boxes:
                confirmed.append(dict(c, evidence='exchanged shaded keys with fixed distinct bindings',
                                      binding_boxes=boxes))
    return confirmed


def _subcell_evidence(src, gen, metric, candidates):
    # A cleared field takes precedence over a tentative parent in the same area.
    proposals = relation_graph.evidence(src, gen, anchors(metric)[2])
    return [
        c for c in proposals
        if c['reason'] != 'possible missing parent heading'
        or not any(r['axis'] == 'A' and overlaps(c, r) for r in candidates)
    ]


def _role_checks(src, gen, metric, candidates):
    traces = []
    for c in candidates + list(binding_roles.complementary(candidates)):
        if c['axis'] != 'B':
            continue
        reason = binding_roles.qualifier(c, src, gen) or binding_roles.role_evidence(c, src, gen, metric)
        if reason:
            c['binding'] = reason
            traces.append(c)
    return traces


def _record_checks(src, gen, local, candidates):
    events, traces = compare_records(src, gen)
    if events:
        local = adjudicate(local, events)
    if not traces:
        return local, candidates
    protected = [dict(src=a) for r in traces for a in r.get('preserved_areas', [])]
    remaining = [
        c for c in candidates
        if c['axis'] != 'B' or not any(overlaps(c, area) for area in protected)
    ]
    return dict(local, record_checks=traces), remaining


def _questions(candidates, local, limit=3):
    chosen = shortlist(candidates, local, limit)
    # Reserve a slot for the other axis if it has independent evidence.
    if len(chosen) == limit and len({z['axis'] for z in chosen}) == 1:
        prior = chosen[:2] + local['A']['events'] + local['B']['events']
        for c in candidates:
            if (c['axis'] != chosen[0]['axis'] and not local[c['axis']]['defects']
                    and c['priority'] >= 4 and not any(overlaps(c, z) for z in prior)):
                chosen[-1] = c
                break
    return chosen


def prepare(src, gen, m, subcells=True, roles=True, owners=True, limit=3):
    """Return locally resolved M1 and bounded questions for optional verification.

    Experiments can stop after any prefix by disabling its next stage.
    """
    candidates = design(src, gen, m)
    confirmed = _direct_evidence(src, gen, m, candidates)
    extra, traces = [], []
    if (subcells and _needs_relation(m, confirmed) and 'transport' in m
            and 'graph' in m and _usable_pair(src, gen)):
        extra = _subcell_evidence(src, gen, m, candidates)
        confirmed.extend(c for c in extra if c['proven'])
        candidates = sorted(candidates + extra, key=lambda c: -c['priority'])

    if subcells and roles and _needs_relation(m, confirmed):
        traces = _role_checks(src, gen, m, candidates)
        confirmed.extend(dict(c, reason='binding changed', evidence=c['binding']['reason'])
                         for c in traces if c['binding']['decision'] == 'loss')
        candidates = [c for c in candidates if c.get('binding', {}).get('decision') != 'preserved']

    local = adjudicate(m, confirmed) if confirmed else m
    if traces:
        local = dict(local, role_checks=traces)
    if subcells and roles and owners and not local['B']['defects'] and _usable_pair(src, gen):
        local, candidates = _record_checks(src, gen, local, candidates)
    if extra:
        local = dict(local, relation_candidates=extra)
    return local, _questions(candidates, local, limit)

