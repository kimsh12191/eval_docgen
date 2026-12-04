"""Score frozen fixtures. Independent area oracle and exhaustive tiny-grid oracle."""
from copy import deepcopy
from fractions import Fraction
import itertools
import json
import math
import random
from collections import defaultdict
from common import EXP, REPO, dump, engines


def exact_page(a, b):
    """Independent rectangle arrangement: classify every induced atomic rectangle."""
    numerator = Fraction(0)
    denominator = Fraction(0)
    for kind in ('heading', 'table', 'text', 'graphic'):
        ar = [[Fraction(str(v)) for v in x['bbox']] for x in a['regions'] if x['type'] == kind]
        br = [[Fraction(str(v)) for v in x['bbox']] for x in b['regions'] if x['type'] == kind]
        xs = sorted({r[k] for r in ar + br for k in (0, 2)})
        ys = sorted({r[k] for r in ar + br for k in (1, 3)})
        for x0, x1 in zip(xs, xs[1:]):
            for y0, y1 in zip(ys, ys[1:]):
                x, y = (x0+x1)/2, (y0+y1)/2
                ina = any(r[0] < x < r[2] and r[1] < y < r[3] for r in ar)
                inb = any(r[0] < x < r[2] and r[1] < y < r[3] for r in br)
                size = (x1-x0)*(y1-y0)
                if ina or inb: denominator += size
                if ina and inb: numerator += size
    return float(numerator/denominator) if denominator else 1.0


def exact_global(a, b):
    n = max(len(a['pages']), len(b['pages']))
    return sum(exact_page(a['pages'][i], b['pages'][i]) if i < min(len(a['pages']), len(b['pages'])) else 0 for i in range(n))/n


def spans(g):
    bounds = {}
    for r, row in enumerate(g):
        for c, v in enumerate(row):
            if v not in bounds: bounds[v] = [c, r, c+1, r+1]
            else:
                p = bounds[v]; p[0] = min(p[0], c); p[1] = min(p[1], r); p[2] = max(p[2], c+1); p[3] = max(p[3], r+1)
    return [[(bounds[v][0]-c, bounds[v][1]-r, bounds[v][2]-c, bounds[v][3]-r) for c, v in enumerate(row)] for r, row in enumerate(g)]


def all_alignments(n, m):
    for size in range(1, min(n, m)+1):
        for a in itertools.combinations(range(n), size):
            for b in itertools.combinations(range(m), size): yield list(zip(a, b))


def exact_top(a, b):
    aa, bb = spans(a), spans(b)
    def reward(x, y):
        ix = max(0, min(x[2], y[2])-max(x[0], y[0]))
        iy = max(0, min(x[3], y[3])-max(x[1], y[1]))
        outer = (max(x[2], y[2])-min(x[0], y[0]))*(max(x[3], y[3])-min(x[1], y[1]))
        return Fraction(ix*iy, outer)
    best = Fraction(0)
    for rows in all_alignments(len(a), len(b)):
        for cols in all_alignments(len(a[0]), len(b[0])):
            best = max(best, sum((reward(aa[i][k], bb[j][l]) for i, j in rows for k, l in cols), Fraction(0)))
    return float(2*best/(len(a)*len(a[0])+len(b)*len(b[0])))


def expected_ok(value, expected):
    if value is None: return False
    return {'=': abs(value-1)<1e-9, '<': value<1-1e-9,
            'zero': abs(value)<1e-9, 'half': abs(value-.5)<1e-9}[expected]


def main():
    local_engine, global_engine = engines()
    manifest = [json.loads(x) for x in (EXP / 'controlled_manifest.jsonl').read_text(encoding='utf-8').splitlines()]
    rows = []
    for item in manifest:
        base = EXP / 'controlled' / item['profile'] / 'C0'
        cand = EXP / item['path']
        load = lambda p: json.loads(p.read_text(encoding='utf-8'))
        rl, cl = load(base / 'oracle_local.json'), load(cand / 'oracle_local.json')
        rg, cg = load(base / 'oracle_global.json'), load(cand / 'oracle_global.json')
        local = local_engine(rl, cl)
        glob = global_engine(rg, cg)
        values = {'topology': local['topology']['score'], 'geometry': local['geometry']['score'], 'global': glob['score']}
        checks = {k: expected_ok(v, item['expected'][k]) for k, v in values.items()}
        exact = exact_global(rg, cg)
        reverse_local, reverse_global = local_engine(cl, rl), global_engine(cg, rg)
        symmetric = {
            'topology': abs(values['topology']-reverse_local['topology']['score']) < 1e-9,
            'geometry': abs(values['geometry']-reverse_local['geometry']['score']) < 1e-9,
            'global': abs(values['global']-reverse_global['score']) < 1e-9,
        }
        row = dict(item, scores=values, checks=checks, all_expected=all(checks.values()),
                   independent_global=exact, global_abs_error=abs(glob['score']-exact), symmetric=symmetric)
        dump(EXP / 'results/layer_a' / (item['item_id']+'.json'), {'envelope': row, 'M2_local': local, 'M3_global': glob})
        rows.append(row)
    grouped = defaultdict(list)
    for r in rows: grouped[r['variant']].append(r)
    families = {}
    for variant, data in grouped.items():
        families[variant] = {'n': len(data), 'expected_pass': sum(x['all_expected'] for x in data),
                             'scores': {k: [round(x['scores'][k], 8) for x in data] for k in ('topology', 'geometry', 'global')}}
    ladders = []
    lookup = {(r['profile'], r['variant']): r for r in rows}
    for profile in sorted({r['profile'] for r in rows}):
        for family, variants, keys in [
            ('merge', ['L1_merge_1', 'L1_merge_2', 'L1_merge_3'], ['topology', 'geometry']),
            ('width', ['L4_width_5', 'L4_width_10', 'L4_width_15'], ['geometry']),
            ('move', ['G1_move_5', 'G1_move_10', 'G1_move_15'], ['global']),
        ]:
            for key in keys:
                vals = [lookup[profile, v]['scores'][key] for v in variants]
                ladders.append({'profile': profile, 'family': family, 'metric': key, 'values': vals,
                                'nonincreasing': all(b <= a+1e-9 for a, b in zip(vals, vals[1:]))})

    # Frozen RNG; these independently enumerated cases are not new document reads.
    from m4_grid import compare_grids
    rng = random.Random(20261203)
    grids = []
    for _ in range(80):
        pair = []
        for j in range(2):
            nr, nc = rng.randint(2, 3), rng.randint(2, 3)
            g = [[f'{r}_{c}' for c in range(nc)] for r in range(nr)]
            for r in range(nr):
                if rng.random() < .5: g[r][1] = g[r][0]
            pair.append(g)
        a, b = pair
        result = compare_grids(a, b)
        exact = exact_top(a, b)
        grids.append({'reference': a, 'candidate': b, 'heuristic': result['score'], 'exact': exact,
                      'gap': exact-result['score'], 'upper_bound': result['upper_bound'],
                      'within_bounds': result['score'] <= exact+1e-9 <= result['upper_bound']+2e-9})
    dump(EXP / 'results/exact_topology_cases.json', grids)
    statuses = status_checks(local_engine, global_engine)
    summary = {'tier': 'oracle_calculator_only', 'pairs': len(rows),
               'all_expected': sum(r['all_expected'] for r in rows),
               'failures': [r for r in rows if not r['all_expected']],
               'global_exact_max_error': max(r['global_abs_error'] for r in rows),
               'symmetry_failures': [r['item_id'] for r in rows if not all(r['symmetric'].values())],
               'families': families, 'ladders': ladders,
               'ladder_violations': [x for x in ladders if not x['nonincreasing']],
               'tiny_grid_exact': {'n': len(grids), 'nonoptimal': sum(x['gap'] > 1e-9 for x in grids),
                                   'max_gap': max(x['gap'] for x in grids), 'bound_failures': sum(not x['within_bounds'] for x in grids)},
               'status_checks': statuses, 'independent_vlm_layer_b': 'not_run'}
    dump(EXP / 'results/layer_a_summary.json', summary)
    dump(EXP / 'results/layer_a_rows.json', rows)
    print(json.dumps({k: v for k, v in summary.items() if k not in ('families', 'failures', 'ladders')}, ensure_ascii=False, indent=2))


def status_checks(local_engine, global_engine):
    blank = {'complete': True, 'unknown_ids': [], 'tables': []}
    one = {'complete': True, 'unknown_ids': [], 'tables': [{'id': 'main', 'grid': [['a']], 'x_edges': [0, 1], 'y_edges': [0, 1]}]}
    unknown = {'complete': True, 'unknown_ids': ['main'], 'tables': []}
    incomplete = dict(blank, complete=False)
    empty_page = {'complete': True, 'pages': [{'regions': []}]}
    page = {'complete': True, 'pages': [{'regions': [{'type': 'text', 'bbox': [10, 10, 90, 90]}]}]}
    tests = [
        ('M2 both no tables', local_engine(blank, blank)['status'], 'not_applicable'),
        ('M2 missing table', local_engine(one, blank)['topology']['score'], 0),
        ('M2 unknown', local_engine(one, unknown)['status'], 'partial'),
        ('M2 incomplete', local_engine(one, incomplete)['topology']['score'], None),
        ('M3 both blank', global_engine(empty_page, empty_page)['status'], 'not_applicable'),
        ('M3 incomplete', global_engine(page, dict(page, complete=False))['score'], None),
        ('M3 extra page', global_engine(page, {'complete': True, 'pages': page['pages']*2})['score'], .5),
    ]
    return [{'name': n, 'actual': a, 'expected': e, 'pass': a == e} for n, a, e in tests]


if __name__ == '__main__': main()
