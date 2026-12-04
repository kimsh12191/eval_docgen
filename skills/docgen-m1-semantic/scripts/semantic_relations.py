"""Compare source-derived relation rules with independent rendered-image evidence.

No graph extraction, record alignment or truth inference is performed here.
"""
import re
from semantic_calculator import require, nonempty, validate_location


def relation_rules(contract, fields):
    result = contract.get('relations', [])
    require(isinstance(result, list), 'relations must be a list')
    seen = set()
    for rule in result:
        key = rule.get('id')
        require(nonempty(key) and key not in seen, 'duplicate/invalid relation rule ID')
        require(rule.get('field') in fields, 'relation field must name a contract field pattern')
        require(rule.get('predicate') in ('role_of', 'belongs_to'), 'unsupported relation predicate')
        target = rule.get('target')
        require(nonempty(target) and nonempty(rule.get('meaning')), 'relation target/meaning required')
        parts = target.split('.')
        require(all(parts) and parts.count('*') <= 1 and
                all('*' not in x or x == '*' for x in parts), 'invalid relation target pattern')
        require('*' not in target or '*' in rule['field'], 'target wildcard requires repeating field')
        seen.add(key)
    return result


def field_match(pattern, key):
    rx = '^' + r'\.'.join('([^.]+)' if x == '*' else re.escape(x) for x in pattern.split('.')) + '$'
    return re.fullmatch(rx, key)


def score_relations(contract, observed, image_facts, fields, absent=frozenset()):
    rules = relation_rules(contract, fields)
    by_id = {r['id']: r for r in rules}
    if not rules:
        require(not observed.get('relations'), 'relation observations require contract rules')
        return {'status': 'not_run', 'consistency': 'unknown', 'score': None,
                'reason': 'source-derived relation scope not supplied'}
    supplied = 'relations' in observed
    reads = observed.get('relations', [])
    complete = observed.get('relations_complete', False)
    require(isinstance(reads, list) and type(complete) is bool, 'invalid relation inventory')
    evidence = {}
    for read in reads:
        rule = by_id.get(read.get('rule_id'))
        require(rule is not None, 'unknown relation rule')
        field = read.get('field_id')
        require(nonempty(field) and field_match(rule['field'], field) is not None, 'relation field does not match rule')
        key = (rule['id'], field)
        require(key not in evidence, 'duplicate relation read')
        require(read.get('state') in ('observed', 'unreadable'), 'invalid relation state')
        if read['state'] == 'observed':
            require(nonempty(read.get('target')) and '*' not in read['target'] and
                    nonempty(read.get('evidence')), 'observed relation needs actual target and visual evidence')
            require('*' not in field, 'relation field must be a concrete candidate-local ID')
            validate_location(dict(read, id=field), observed['page_count'])
        else:
            require(read.get('target') is None, 'unreadable relation target must be null')
        evidence[key] = read
    if not supplied:
        require(not complete, 'relations_complete cannot be true without relations')
        return {'status': 'not_run', 'consistency': 'unknown', 'score': None,
                'reason': 'independent relation reads not supplied'}
    details = []
    for rule in rules:
        ids = {k for k in image_facts if field_match(rule['field'], k)}
        ids.update(k for rid, k in evidence if rid == rule['id'])
        # At least one occurrence of each source-derived relation must be checked.
        # A required role cannot disappear in both field and relation inventories.
        if not ids:
            ids.add(rule['field'])
        for field in sorted(ids):
            match = field_match(rule['field'], field)
            target = rule['target'].replace('*', match.group(1)) if '*' in rule['target'] else rule['target']
            read = evidence.get((rule['id'], field))
            fact = image_facts.get(field)
            if fact is None:
                state = 'missing_field' if observed['complete'] or field in absent else 'unknown'
            elif fact['state'] == 'unreadable':
                state = 'unknown'
            elif read is None:
                state = 'missing_relation' if complete else 'unknown'
            elif read['state'] == 'unreadable':
                state = 'unknown'
            else:
                state = 'correct' if read['target'] == target else 'wrong_role_or_binding'
            details.append({'rule_id': rule['id'], 'field_id': field, 'predicate': rule['predicate'],
                            'expected_target': target, 'observed_target': read.get('target') if read else None,
                            'state': state, 'evidence': read.get('evidence') if read else None})
    failed = [d for d in details if d['state'] not in ('correct', 'unknown')]
    unknown = [d for d in details if d['state'] == 'unknown']
    partial = not complete or not observed['complete'] or bool(unknown)
    correct = sum(d['state'] == 'correct' for d in details)
    return {'status': 'partial' if partial else 'compared',
            'consistency': 'fail' if failed else 'unknown' if partial else 'pass',
            'score': None if partial else correct / len(details), 'score_scope': 'relation_accuracy',
            'expected': len(details), 'correct': correct, 'failed': failed, 'unknown': unknown,
            'per_relation': details}
