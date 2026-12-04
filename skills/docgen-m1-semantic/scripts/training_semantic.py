"""M1: semantic elements, independently read relations and image/label agreement."""
import re
from semantic_calculator import (KINDS, VERSION, require, nonempty, index_facts,
                                 compare_fact, summarize, iou)
from semantic_relations import relation_rules, score_relations

CONTRACT_VERSION = 'docgen-training-contract-v1'


def rules(contract):
    require(contract.get('schema_version') == CONTRACT_VERSION, 'wrong contract schema')
    require(nonempty(contract.get('input_id')), 'contract input_id required')
    fields = contract.get('fields')
    require(isinstance(fields, list) and bool(fields), 'nonempty fields required')
    seen = set()
    result = []
    for f in fields:
        pattern = f.get('id')
        require(nonempty(pattern) and pattern not in seen, 'duplicate/invalid field pattern')
        parts = pattern.split('.')
        require(all(parts) and parts.count('*') <= 1 and
                all('*' not in x or x == '*' for x in parts), 'use at most one whole-segment wildcard')
        require(f.get('kind') in KINDS and nonempty(f.get('meaning')), 'field kind/meaning required')
        require(type(f.get('required', False)) is bool and
                type(f.get('evaluate_empty', False)) is bool, 'field flags must be boolean')
        seen.add(pattern)
        regex = re.compile('^' + r'\.'.join('([^.]+)' if x == '*' else re.escape(x) for x in parts) + '$')
        result.append((f, regex))
    return result


def confirmed_absent(observed, facts):
    """Fields the adapter searched for and verified absent although the whole inventory is
    incomplete. A known missing field stays a visible failure instead of becoming unknown."""
    items = observed.get('absent', [])
    require(isinstance(items, list), 'absent must be a list')
    out = set()
    for a in items:
        require(isinstance(a, dict) and nonempty(a.get('id')) and '*' not in a['id'] and
                nonempty(a.get('evidence')), 'absent entry needs concrete id and search evidence')
        require(a['id'] not in facts and a['id'] not in out, 'absent id also observed or duplicated: ' + a['id'])
        out.add(a['id'])
    return out


def contract_catalog(contract):
    rs = rules(contract)
    rels = relation_rules(contract, {f['id'] for f, _ in rs})
    return {'schema_version': CONTRACT_VERSION, 'input_id': contract['input_id'],
            'fields': [dict(f) for f, _ in rs],
            'relations': [{k: r[k] for k in ('id', 'field', 'predicate', 'meaning')} for r in rels]}


def score_training(contract, observed, annotation=None, box_reads=None, annotation_mode='value'):
    rs = rules(contract)
    require(annotation_mode in ('value', 'box'), 'invalid annotation mode')
    require(box_reads is None or (annotation is not None and annotation_mode == 'box'),
            'box reads require box annotation')
    raw_o = index_facts(observed, 'observed', location=True)
    require(observed['input_id'] == contract['input_id'], 'different task input')
    absent = confirmed_absent(observed, raw_o)
    raw_a = index_facts(annotation, 'annotation', location=annotation_mode == 'box') if annotation is not None else {}
    if annotation is not None:
        require(all(annotation[k] == observed[k] for k in ('input_id', 'document_id')), 'annotation identity mismatch')
        if annotation_mode == 'box':
            require(annotation['page_count'] == observed['page_count'], 'annotation page_count mismatch')
    matched = {}
    for k in set(raw_o) | set(raw_a):
        hits = [(f, rx.match(k)) for f, rx in rs if rx.match(k)]
        require(len(hits) <= 1, 'overlapping field scope: ' + k)
        if hits:
            matched[k] = hits[0][0]
    # Empty slots are excluded by default, but a filled label/value keeps the ID
    # in scope so an invented value or an incorrectly empty label cannot disappear.
    scoped = {k: f for k, f in matched.items() if f.get('evaluate_empty', False) or
              any(d[k]['state'] != 'empty' for d in (raw_o, raw_a) if k in d)}
    O = {k: v for k, v in raw_o.items() if k in scoped}
    A = {k: v for k, v in raw_a.items() if k in scoped}
    required = {f['id'] for f, _ in rs if f.get('required', False) and '*' not in f['id']}
    # Wildcards sharing a prefix describe one record group. Instantiate required
    # fields for every independently identified visible OR annotated record.
    for f, rx in rs:
        if not f.get('required', False) or '*' not in f['id']:
            continue
        prefix = f['id'].split('*')[0]
        owners = set()
        for k in matched:
            if k.startswith(prefix):
                tail = k[len(prefix):].split('.')
                # items.*.qty -> owner from 'N.qty'; a last-segment wildcard (tasks.*) -> owner from 'N'
                if tail[0] and (len(tail) > 1 or f['id'].endswith('*')):
                    owners.add(tail[0])
        required.update(f['id'].replace('*', owner) for owner in owners)
        if not owners:
            required.add(f['id'])  # no records observed: required group absent/unknown
    structure_states = {}
    for k in required:
        v = raw_o.get(k)
        structure_states[k] = ('missing' if v is None and k in absent else
                               'unknown' if (v is not None and v['state'] == 'unreadable') or
                               (v is None and not observed['complete']) else
                               'missing' if v is None else 'correct')
    failures = {k: v for k, v in structure_states.items() if v not in ('correct', 'unknown')}
    unknown = [k for k, v in structure_states.items() if v == 'unknown']
    if not required:
        # A contract without any required field cannot show presence; never report a vacuous pass.
        structure = {'status': 'not_run', 'consistency': 'unknown', 'reason': 'contract has no required fields',
                     'failed': {}, 'unknown': [], 'per_fact': {}}
    else:
      structure = {'status': 'partial' if not observed['complete'] or unknown else 'compared',
                   'consistency': 'fail' if failures else 'unknown' if unknown or not observed['complete'] else 'pass',
                   'failed': failures, 'unknown': unknown, 'per_fact': structure_states}
    agreement = {'status': 'not_run', 'score': None, 'consistency': 'unknown'}
    if annotation is not None:
        B = index_facts(box_reads, 'box_read', location=True) if box_reads is not None else {}
        if box_reads is not None:
            require(all(box_reads[k] == observed[k] for k in ('input_id', 'document_id', 'page_count')), 'box read identity mismatch')
            require(set(B) <= set(raw_a), 'box read outside annotation inventory')
            for k, b in B.items():
                if b['state'] != 'unreadable':
                    require(nonempty(b.get('evidence')) and b['page'] == raw_a[k]['page'] and
                            b['bbox'] == raw_a[k]['bbox'], 'box read must have evidence and exact annotated crop')
        states = {}
        for k in set(O) | set(A):
            o, a = O.get(k), A.get(k)
            if o is None:
                state = 'extra_annotation' if observed['complete'] or k in absent else 'unknown'
            elif a is None:
                state = 'missing_annotation' if annotation['complete'] else 'unknown'
            elif o['state'] == 'unreadable' or a['state'] == 'unreadable':
                state = 'unknown'
            else:
                ref = dict(o, kind=scoped[k]['kind'])
                state = compare_fact(ref, a, True)
                if annotation_mode == 'box' and state == 'correct':
                    if o['page'] != a['page'] or iou(o['bbox'], a['bbox']) < .5:
                        state = 'annotation_location_mismatch'
                    elif k not in B or B[k]['state'] == 'unreadable':
                        state = 'unknown'
                    else:
                        state = compare_fact(ref, B[k], True)
            states[k] = state
        if O or A:
            agreement = summarize(states, set(O), set(A), observed['complete'] and annotation['complete']) if O else {
                'status': 'compared' if observed['complete'] and annotation['complete'] else 'partial',
                'score': 0.0 if observed['complete'] and annotation['complete'] else None,
                'precision': 0.0 if observed['complete'] and annotation['complete'] else None,
                'recall': None, 'correct': 0, 'expected': 0, 'produced': len(A),
                'consistency': 'fail' if observed['complete'] else 'unknown',
                'failed': {k: v for k, v in states.items() if v != 'unknown'},
                'unknown': [k for k, v in states.items() if v == 'unknown'], 'per_fact': states}
        else:
            agreement = {'status': 'not_applicable' if observed['complete'] and annotation['complete'] else 'partial',
                         'score': None, 'consistency': 'unknown'}
    relations = score_relations(contract, observed, raw_o, {f['id'] for f, _ in rs}, absent)
    checks = (structure, relations, agreement)
    partial = any(c['status'] == 'partial' for c in checks)
    consistency = ('fail' if any(c['consistency'] == 'fail' for c in checks) else
                   'pass' if all(c['consistency'] == 'pass' for c in checks) else 'unknown')
    status = ('partial' if partial else 'not_run' if any(c['status'] == 'not_run' for c in checks)
              else agreement['status'])
    return {'metric_schema_version': 'docgen-5-v1', 'metric': 'M1_semantic',
            'calculator_version': 'docgen-training-semantic-v3', 'evaluation_mode': 'training_data',
            'input_id': observed['input_id'], 'document_id': observed['document_id'],
            'status': status, 'consistency': consistency,
            'score': None if partial else agreement['score'], 'score_scope': 'image_label_agreement',
            'semantic_elements': structure, 'semantic_relations': relations,
            'required_structure': structure, 'image_label_agreement': agreement,
            'excluded_ids': sorted((set(raw_o) | set(raw_a)) - set(scoped)),
            'validated': False, 'automatic_approval': False}
