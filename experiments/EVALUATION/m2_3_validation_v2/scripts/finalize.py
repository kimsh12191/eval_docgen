"""Final provenance and independent-read completion audit."""
import json
from pathlib import Path
from common import EXP, REPO, dump, sha


def main():
    frozen = json.loads((EXP/'reads/independent/raw_freeze.json').read_text(encoding='utf-8'))
    failures = []
    for record in frozen['files']:
        if sha(EXP/record['path']) != record['sha256']:
            failures.append({'changed_raw':record['path']})
    adapter = EXP/frozen['adapter_path']
    if sha(adapter) != frozen['adapter_sha256']: failures.append({'changed_adapter':str(adapter)})
    selection = json.loads((EXP/'reader_jobs/pilot_selection.json').read_text(encoding='utf-8'))
    by_bid = {x['blind_id']:x for x in selection['selected']}
    page_reads = 0
    for job in selection['jobs']:
        for bid in job['blind_ids']:
            raw = json.loads((EXP/'reads/independent'/job['job_id']/(bid+'.json')).read_text(encoding='utf-8-sig'))
            paths = list((EXP/'blind'/bid).glob('page_*.png'))
            page_reads += len(paths)
            if raw.get('reader_provenance',{}).get('context_independence') is not True:
                failures.append({'provenance':job['job_id']+'/'+bid})
            if job['metric']=='m3' and len(raw.get('pages',[]))!=len(paths):
                failures.append({'page_coverage':job['job_id']+'/'+bid})
    dump(EXP/'results/independent_verification.json', {'status':'pass' if not failures else 'fail',
          'raw_files':len(frozen['files']), 'image_page_reads':page_reads,
          'raw_immutable':not failures,'failures':failures,
          'note':'Checks saved files/provenance; not independent proof of visual correctness'})
    dump(EXP/'results/independent_pending.json', {'status':'complete','missing':[],
          'note':'All 62 planned pilot reads are present. Full 350-pair blind population was not planned in this pilot.'})
    dump(EXP/'final_artifact_hashes.json', {'date_local':'2026-12-03', 'files':[
        {'path':str(p.relative_to(EXP)),'sha256':sha(p)} for p in
        [EXP/'REPORT.md',EXP/'README.md',EXP/'comparison.html',EXP/'PREREGISTRATION.md',EXP/'DEVIATIONS.md']+
        ([EXP/'report.html'] if (EXP/'report.html').exists() else [])+
        sorted((EXP/'scripts').glob('*.py'))+sorted((EXP/'scripts').glob('*.html'))+
        sorted((EXP/'results').glob('*.json'))]})
    print(json.dumps({'raw_files':len(frozen['files']),'page_reads':page_reads,'failures':failures},ensure_ascii=False))


if __name__=='__main__':main()
