"""Adapter for explicitly nonblind primary-agent observations. Not a blind read."""
import json
from common import EXP, dump, engines, sha


def main():
    local_engine, global_engine = engines()
    path = EXP / 'reads/visual_nonblind/observations.json'
    raw = json.loads(path.read_text(encoding='utf-8'))
    docs = {}
    for d in raw['documents']:
        width, height = d['image_size']
        local = {'complete': True, 'unknown_ids': [], 'tables': []}
        mapping = []
        for t in d['tables']:
            # Correspondence uses stable visible captions, not similarity scores.
            ident = t['hint'].replace('가입자구分', '가입자구분')
            local['tables'].append({'id': ident, 'grid': [[f'r{r}c{c}' for c in range(t['cols'])] for r in range(t['rows'])],
                                     'x_edges': t['x_edges'], 'y_edges': t['y_edges']})
            mapping.append({'local_id': t['local_id'], 'mapped_id': ident, 'evidence': t['hint']})
        glob = {'complete': True, 'pages': [{'regions': [{'type': kind, 'bbox': [x0/width*100, y0/height*100, x1/width*100, y1/height*100]}
                                                        for kind, x0, y0, x1, y1 in d['regions']]}]}
        folder = EXP / 'reads/visual_nonblind/normalized' / d['id']
        dump(folder / 'local.json', local); dump(folder / 'global.json', glob)
        dump(folder / 'mapping.json', mapping)
        docs[d['id']] = (local, glob)
    results = []
    for ident, (local, glob) in docs.items():
        if ident.endswith('__C0'): continue
        form = ident.split('__')[0]
        ref_local, ref_glob = docs[form+'__C0']
        m2, m3 = local_engine(ref_local, local), global_engine(ref_glob, glob)
        result = {'item_id': ident, 'status': 'nonblind_exploratory',
                  'context_independence': False, 'raw_observation_sha256': sha(path),
                  'M2_local': m2, 'M3_global': m3}
        dump(EXP / 'results/visual_nonblind' / (ident+'.json'), result)
        results.append({'item_id': ident, 'topology': m2['topology']['score'],
                        'geometry': m2['geometry']['score'], 'global': m3['score']})
    dump(EXP / 'results/visual_nonblind_summary.json', {'status': 'nonblind_exploratory_not_independent_vlm_validation',
         'documents_observed': len(docs), 'comparisons': results,
         'limitations': ['2 single-page forms only', 'shared context and known condition names', 'no repeat-read noise estimate', 'no independent Local sensitivity reads', 'not usable for automatic approval']})
    print(json.dumps(results, ensure_ascii=False, indent=2))


if __name__ == '__main__': main()
