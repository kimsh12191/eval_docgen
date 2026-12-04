"""Freeze raw blind reads; evidence-based table correspondence; score pilot.

Mappings use captions/region descriptions only, never grid similarity or scores.
Raw JSON is preserved byte-for-byte, including UTF-8 BOM where a reader wrote it.
"""
from copy import deepcopy
import json
from pathlib import Path
from collections import defaultdict
from common import EXP, dump, sha, engines


def load(p): return json.loads(Path(p).read_text(encoding='utf-8-sig'))


def canonical(form, t):
    hint = (str(t.get('region_hint', ''))+' '+str(t.get('id', ''))).lower()
    page = t.get('page', 1)
    if form == 'family_relation_certificate':
        if any(x in hint for x in ('address', 'registered', '등록')): return 'registered_address'
        if any(x in hint for x in ('subject', '본인', 'identity', 'personal details')): return 'subject_identity'
        if any(x in hint for x in ('family', '가족')): return 'family_members'
    if form == 'health_insurance_qualification':
        if any(x in hint for x in ('purpose', '용도')): return 'purpose'
        if any(x in hint for x in ('history', 'qualification', '자격', '사업장')): return 'qualification_history'
        if any(x in hint for x in ('name', 'registration', 'identity', '성명', '주민')): return 'name_registration'
    if form == 'hf039':
        if any(x in hint for x in ('approval', 'upper right', '결재', '담당')): return 'approval_boxes'
        if any(x in hint for x in ('applicant', 'application', 'information', '신청', '고객', 'customer', 'middle', 'central')): return 'applicant_information'
    if form == 'hf414':
        if any(x in hint for x in ('consent', 'information and', '동의', '수집 항목', '제공 항목', 'personal information', 'personal data')): return f'p{page}_information_consent'
        if any(x in hint for x in ('terms', 'purpose', '수집', '제공', '보유', 'collection', 'provision')): return f'p{page}_terms'
    return None


def adapt_m2(item, raw, source):
    out = {'complete': raw['complete'], 'unknown_ids': [], 'tables': []}
    evidence = []
    material_uncertain = False
    for t in raw.get('tables', []):
        if item['tier'] == 'controlled' and len(raw.get('tables', [])) == 1:
            target = 'main'
            reason = 'Only observed central numbered grid in the controlled scene; region_hint identifies it.'
        else:
            target = canonical(item.get('form'), t)
            reason = 'Visible caption/region_hint category, with page identity; no score/shape matching.'
        if target is None:
            target = 'unresolved:'+t['id']
            material_uncertain = True
            reason = 'No unambiguous caption correspondence; retained as unresolved, not optimized.'
        if target in [x['id'] for x in out['tables']]:
            material_uncertain = True
            target = 'unresolved_duplicate:'+t['id']
            reason = 'Multiple observed regions map to one caption class; no forced merge.'
        new = deepcopy(t); new['id'] = target
        out['tables'].append(new)
        evidence.append({'local_id': t['id'], 'canonical_id': target, 'region_hint': t.get('region_hint'), 'page': t.get('page'), 'reason': reason})
    for unknown in raw.get('unknown_ids', []):
        if item['tier'] == 'controlled' and not raw.get('tables') and len(raw['unknown_ids']) == 1:
            target = 'main'
            reason = 'Only central grid inventoried, explicitly unknown; no grid supplied.'
        else:
            target = 'unresolved_unknown:'+unknown
            material_uncertain = True
            reason = 'Unknown region has no trustworthy caption correspondence.'
        out['unknown_ids'].append(target)
        evidence.append({'local_id': unknown, 'canonical_id': target, 'reason': reason})
    if material_uncertain: out['complete'] = False
    dump(EXP/'alignment'/source.parent.name/(source.stem+'.json'), {'raw_sha256': sha(source), 'context_independence': True,
         'mapping_method': 'caption/region_hint and page only; no score optimization', 'mappings': evidence, 'material_uncertainty': material_uncertain})
    dump(EXP/'reads/normalized'/source.parent.name/(source.stem+'.json'), out)
    return out


def main():
    selection = load(EXP/'reader_jobs/pilot_selection.json')
    local_engine, global_engine = engines()
    by_bid = {r['blind_id']: r for r in selection['selected']}
    expected_files = [(j, bid, EXP/'reads/independent'/j['job_id']/(bid+'.json')) for j in selection['jobs'] for bid in j['blind_ids']]
    missing = [str(p.relative_to(EXP)) for j,b,p in expected_files if not p.exists()]
    if missing:
        dump(EXP/'results/independent_pending.json', {'missing': missing})
        print('pending', len(missing), 'of', len(expected_files)); return
    frozen = EXP/'reads/independent/raw_freeze.json'
    hashes = [{'path': str(p.relative_to(EXP)), 'sha256': sha(p)} for _,_,p in expected_files]
    if frozen.exists():
        old = load(frozen)
        if old['files'] != hashes: raise RuntimeError('Raw independent reads changed after freeze')
    else: dump(frozen, {'stage': 'before_first_independent_score', 'files': hashes,
                       'adapter_path': str(Path(__file__).relative_to(EXP)), 'adapter_sha256': sha(__file__)})

    observations = {}
    raw_audit = []
    for job,bid,path in expected_files:
        raw = load(path)
        key = (job['metric'], bid, job['replicate'])
        item = by_bid[bid]
        if job['metric'] == 'm2': adapted = adapt_m2(item, raw, path)
        else: adapted = raw
        observations[key] = adapted
        raw_audit.append({'path': str(path.relative_to(EXP)), 'blind_id': bid, 'metric': job['metric'],
                          'replicate': job['replicate'], 'complete': raw.get('complete'),
                          'context_independence': raw.get('reader_provenance', {}).get('context_independence'),
                          'tables': len(raw.get('tables', [])) if job['metric']=='m2' else None,
                          'pages': len(raw.get('pages', [])) if job['metric']=='m3' else None})

    baseline = {}
    for item in selection['selected']:
        if item['variant'] == 'C0': baseline[item.get('profile',item.get('form'))] = item['blind_id']
    def compare(met, a, b):
        try:
            if met == 'm2':
                r = local_engine(a,b)
                return {'topology': r['topology']['score'], 'geometry': r['geometry']['score'],
                        'status': r['status'], 'details': r}
            r = global_engine(a,b)
            return {'global': r['score'], 'status': r['status'], 'details': r}
        except (ValueError, KeyError, TypeError) as e:
            return {'status': 'adapter_or_schema_error', 'error': str(e)}

    noise = []
    for group,bid in baseline.items():
        for met in ('m2','m3'):
            r = compare(met, observations[met,bid,1], observations[met,bid,2])
            noise.append(dict(r, group=group, metric=met, blind_id=bid))
    rows = []
    for item in selection['selected']:
        if item['variant'] == 'C0': continue
        group = item.get('profile',item.get('form'))
        ref = baseline[group]
        for met in ('m2','m3'):
            r = compare(met, observations[met,ref,1], observations[met,item['blind_id'],1])
            row = {'item_id': item['item_id'], 'tier': item['tier'], 'group': group,
                   'variant': item['variant'], 'metric': met, 'expected': item['expected'],
                   'blind_id': item['blind_id'], 'reference_blind_id': ref,
                   'clipping_confound': item.get('clipping_confound',False), **r}
            rows.append(row)
            dump(EXP/'results/layer_b'/f'{met}_{item["item_id"]}.json',row)

    extraction = []
    for item in selection['selected']:
        if item['tier'] != 'controlled': continue
        folder = EXP/item['path']
        for met,name in [('m2','oracle_local.json'),('m3','oracle_global.json')]:
            r = compare(met,load(folder/name),observations[met,item['blind_id'],1])
            extraction.append(dict(r,item_id=item['item_id'],metric=met))

    floors = {}
    for key in ('topology','geometry','global'):
        vals = [1-r[key] for r in noise if r.get(key) is not None]
        floors[key] = {'n': len(vals), 'maximum_observed_loss': max(vals) if vals else None,
                       'mean_loss': sum(vals)/len(vals) if vals else None,
                       'note': '7 same-model fresh-context repeats; exploratory maximum, not calibrated threshold'}
    for row in rows:
        reactions = {}
        for key in ('topology','geometry','global'):
            if key not in row: continue
            score = row[key]; floor = floors[key]['maximum_observed_loss']
            reactions[key] = {'score': score, 'expected': row['expected'][key],
                              'loss': 1-score if score is not None else None,
                              'exceeds_observed_noise': 1-score > floor+1e-9 if score is not None and floor is not None else None}
        row['noise_comparison'] = reactions
    summary = {'status': 'independent_blind_pilot', 'documents': len(selection['selected']),
               'raw_reads': len(expected_files), 'comparisons': len(rows),
               'noise_floors': floors, 'noise': noise, 'rows': rows,
               'controlled_extraction': extraction, 'raw_audit': raw_audit,
               'partial_or_error': [r for r in rows if r['status']!='compared'],
               'limitations': ['selected pilot, not all 350 pairs', 'same model family only',
                              'natural 4 forms, controlled 3 profiles', '2 of 8 natural transform pairs carry conservative content clipping flags',
                              'same-model repeat n=7; not a calibrated acceptance threshold',
                              'source-to-candidate correspondence uses reported visible captions; reader segmentation affects M2',
                              'no KIE utility or automatic approval validation']}
    dump(EXP/'results/independent_summary.json',summary)
    dump(EXP/'results/independent_rows.json',rows)
    print(json.dumps({'raw_reads':len(expected_files),'comparisons':len(rows),'noise_floors':floors,
                      'partial_or_error':[(r['item_id'],r['metric'],r['status']) for r in rows if r['status']!='compared']},ensure_ascii=False,indent=2))


if __name__=='__main__': main()
