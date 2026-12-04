"""M1 Semantic v1: compare frozen facts, independent image reads and annotations.
Standard library only. No HTML execution, fuzzy value repair or automatic approval.
"""
import argparse
import datetime as dt
from decimal import Decimal
import json
import math
import re
import unicodedata
from pathlib import Path

VERSION = 'docgen-semantic-v1'
KINDS = {'text', 'identifier', 'decimal', 'date', 'relation'}
STATES = {'filled', 'empty', 'unreadable'}
NUMBER = re.compile(r'[+-]?(?:[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+)(?:\.[0-9]+)?\Z')
DATE = re.compile(r'([0-9]{4})[-./년]\s*([0-9]{1,2})[-./월]\s*([0-9]{1,2})\s*일?\Z')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def nonempty(x):
    return isinstance(x, str) and bool(x.strip())


def canonical(value, kind):
    """Frozen per-fact type, no candidate-selected normalization."""
    s = unicodedata.normalize('NFC', value).strip()
    if kind == 'text':
        return ' '.join(s.split())
    if kind in ('identifier', 'relation'):
        return s
    if kind == 'decimal':
        if not NUMBER.fullmatch(s):
            raise ValueError('invalid decimal notation')
        return Decimal(s.replace(',', ''))
    if kind == 'date':
        m = DATE.fullmatch(s)
        if not m:
            raise ValueError('unsupported date notation')
        return dt.date(*(int(x) for x in m.groups()))
    raise ValueError('unsupported fact kind')


def valid_box(b):
    return (isinstance(b, list) and len(b) == 4 and
            all(type(x) in (int, float) and math.isfinite(x) for x in b) and
            0 <= b[0] < b[2] <= 1 and 0 <= b[1] < b[3] <= 1)


def validate_location(f, pages):
    require(type(f.get('page')) is int and 1 <= f['page'] <= pages and
            valid_box(f.get('bbox')), 'invalid location: ' + f['id'])


def index_facts(doc, role, location=False):
    require(doc.get('schema_version') == VERSION, 'wrong semantic schema version')
    require(nonempty(doc.get('input_id')), 'input_id required')
    if role != 'expected':
        require(nonempty(doc.get('document_id')), 'document_id required')
        require(type(doc.get('complete')) is bool, 'complete must be boolean')
    if location:
        require(type(doc.get('page_count')) is int and doc['page_count'] >= 1, 'page_count required')
    facts = doc.get('facts')
    require(isinstance(facts, list), 'facts must be a list')
    out = {}
    for f in facts:
        k = f.get('id')
        require(nonempty(k) and k not in out, 'missing or duplicate semantic ID: ' + str(k))
        state, value = f.get('state'), f.get('value')
        require(state in STATES and 'value' in f and
                ((state == 'filled' and nonempty(value)) or
                 (state == 'empty' and value == '') or
                 (state == 'unreadable' and value is None)), 'invalid state/value: ' + k)
        if role == 'expected':
            require(state != 'unreadable' and f.get('kind') in KINDS and nonempty(f.get('meaning')),
                    'expected requires known value, kind and meaning: ' + k)
            if state == 'filled':
                canonical(value, f['kind'])
        if role == 'observed' and state != 'unreadable':
            require(nonempty(f.get('evidence')), 'independent visual evidence required: ' + k)
        if location and state != 'unreadable':
            validate_location(f, doc['page_count'])
        out[k] = f
    if role == 'expected':
        require(bool(out), 'empty reference scope cannot be scored')
    return out


def catalog(expected):
    facts = index_facts(expected, 'expected')
    return {'schema_version': VERSION, 'input_id': expected['input_id'],
            'facts': [{k: f[k] for k in ('id', 'meaning', 'kind')} for f in facts.values()]}


def equivalent(ref, got):
    if got['state'] != ref['state']:
        return False
    if ref['state'] == 'empty':
        return True
    try:
        return canonical(ref['value'], ref['kind']) == canonical(got['value'], ref['kind'])
    except ValueError:
        return False


def compare_fact(ref, got, complete):
    if got is None:
        return 'missing' if complete else 'unknown'
    if got['state'] == 'unreadable':
        return 'unknown'
    if equivalent(ref, got):
        return 'correct'
    if ref['state'] == 'empty':
        return 'unexpected_value'
    if got['state'] == 'empty':
        return 'value_missing'
    return 'wrong_value_or_binding'


def iou(a, b):
    inter = max(0, min(a[2], b[2])-max(a[0], b[0])) * max(0, min(a[3], b[3])-max(a[1], b[1]))
    return inter / ((a[2]-a[0])*(a[3]-a[1]) + (b[2]-b[0])*(b[3]-b[1]) - inter)


def summarize(states, expected_ids, produced_ids, complete):
    n, m = len(expected_ids), len(produced_ids)
    correct = sum(x == 'correct' for x in states.values())
    unknown = sorted(k for k, v in states.items() if v == 'unknown')
    failed = {k: v for k, v in states.items() if v not in ('correct', 'unknown')}
    p = correct / m if m else None
    r = correct / n
    f = 2*correct / (n+m)
    partial = not complete or bool(unknown)
    return {'status': 'partial' if partial else 'compared',
            'score': None if partial else f,
            'precision': None if partial else p, 'recall': None if partial else r,
            'confirmed_recall': r, 'observed_f1_diagnostic': f,
            'expected': n, 'produced': m, 'correct': correct,
            'unknown': unknown, 'failed': failed, 'per_fact': states,
            'consistency': 'fail' if failed else 'unknown' if partial else 'pass'}


def score(expected, observed, annotation=None, box_reads=None, annotation_mode='value'):
    require(annotation_mode in ('value', 'box'), 'invalid annotation mode')
    require(box_reads is None or (annotation_mode == 'box' and annotation is not None), 'box reads require box annotation')
    E = index_facts(expected, 'expected')
    O = index_facts(observed, 'observed', location=True)
    require(expected['input_id'] == observed['input_id'], 'different frozen input')
    states = {k: compare_fact(v, O.get(k), observed['complete']) for k, v in E.items()}
    states.update({k: 'unknown' if v['state'] == 'unreadable' else 'extra' for k, v in O.items() if k not in E})
    content = summarize(states, set(E), set(O), observed['complete'])
    integrity = {'status': 'not_run', 'score': None, 'consistency': 'unknown'}
    if annotation is not None:
        A = index_facts(annotation, 'annotation', location=annotation_mode == 'box')
        require(all(annotation[k] == observed[k] for k in ('input_id', 'document_id')), 'annotation identity mismatch')
        if annotation_mode == 'box':
            require(annotation['page_count'] == observed['page_count'], 'annotation page_count mismatch')
        B = {}
        if box_reads is not None:
            B = index_facts(box_reads, 'box_read', location=True)
            require(all(box_reads[k] == observed[k] for k in ('input_id', 'document_id', 'page_count')), 'box read identity mismatch')
            require(set(B) <= set(A), 'box read outside annotation inventory')
            for k, b in B.items():
                if b['state'] != 'unreadable':
                    require(nonempty(b.get('evidence')), 'box read needs evidence')
                    require(A[k]['state'] != 'unreadable' and b['page'] == A[k]['page'] and b['bbox'] == A[k]['bbox'], 'box read must use exact annotated crop')
        detail = {}
        for k, ref in E.items():
            c = states[k]
            a = compare_fact(ref, A.get(k), annotation['complete'])
            if a not in ('correct', 'unknown'):
                a = 'annotation_' + a
            location = 'not_applicable'
            if annotation_mode == 'box' and c == a == 'correct':
                o, ann = O[k], A[k]
                if o['page'] != ann['page'] or iou(o['bbox'], ann['bbox']) < .5:
                    location = 'annotation_location_mismatch'
                elif k not in B or B[k]['state'] == 'unreadable':
                    location = 'unknown'
                elif not equivalent(ref, B[k]):
                    location = 'annotation_crop_mismatch'
                else:
                    location = 'correct'
            failures = [x for x in (c, a, location) if x not in ('correct', 'unknown', 'not_applicable')]
            result = failures[0] if failures else 'unknown' if 'unknown' in (c,a,location) else 'correct'
            detail[k] = {'content': c, 'annotation': a, 'location': location, 'result': result}
        merged = {k: v['result'] for k, v in detail.items()}
        for k in (set(O) | set(A)) - set(E):
            merged[k] = 'extra' if any(d[k]['state'] != 'unreadable' for d in (O,A) if k in d) else 'unknown'
        integrity = summarize(merged, set(E), set(O)|set(A), observed['complete'] and annotation['complete'])
        integrity['details'] = detail
    return {'metric_schema_version': 'docgen-5-v1', 'metric': 'M1_semantic',
            'calculator_version': VERSION, 'validated': False,
            'input_id': expected['input_id'], 'document_id': observed['document_id'],
            'status': integrity['status'] if annotation is not None else content['status'],
            'score': integrity['score'] if annotation is not None else content['score'],
            'score_scope': 'training_integrity' if annotation is not None else 'content_fidelity',
            'annotation_mode': annotation_mode, 'content_fidelity': content,
            'training_integrity': integrity, 'automatic_approval': False}


def load(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--contract', help='Training-data task contract (new default workflow)')
    p.add_argument('--expected', help='Legacy source-fidelity reference; incompatible with --contract')
    p.add_argument('--observed')
    p.add_argument('--annotation')
    p.add_argument('--box-reads')
    p.add_argument('--annotation-mode', choices=('value', 'box'), default='value')
    p.add_argument('--catalog-only', action='store_true')
    p.add_argument('--output', required=True)
    a = p.parse_args(argv)
    require(bool(a.contract) != bool(a.expected), 'provide exactly one of --contract or --expected')
    if a.contract:
        from training_semantic import contract_catalog, score_training
        c = load(a.contract)
        if a.catalog_only:
            require(not (a.observed or a.annotation or a.box_reads), 'catalog-only accepts contract only')
            out = contract_catalog(c)
        else:
            require(bool(a.observed), '--observed required')
            out = score_training(c, load(a.observed), load(a.annotation) if a.annotation else None,
                                 load(a.box_reads) if a.box_reads else None, a.annotation_mode)
    elif a.catalog_only:
        require(not (a.observed or a.annotation or a.box_reads), 'catalog-only accepts expected only')
        out = catalog(load(a.expected))
    else:
        require(bool(a.observed), '--observed required')
        out = score(load(a.expected), load(a.observed), load(a.annotation) if a.annotation else None,
                    load(a.box_reads) if a.box_reads else None, a.annotation_mode)
    dest = Path(a.output)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(out, ensure_ascii=False, indent=2, allow_nan=False)+'\n', encoding='utf-8')


if __name__ == '__main__':
    main()
