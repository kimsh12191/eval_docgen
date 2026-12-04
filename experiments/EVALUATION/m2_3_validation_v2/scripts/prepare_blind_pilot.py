"""Balanced independent-reader pilot, frozen before reader dispatch."""
import json
import random
import shutil
from common import EXP, REPO, dump, sha


def main():
    if (EXP / 'reader_jobs/pilot_selection.json').exists():
        raise SystemExit('Already selected; do not overwrite pilot selection')
    controlled = [json.loads(x) for x in (EXP / 'controlled_manifest.jsonl').read_text(encoding='utf-8').splitlines()]
    natural = [json.loads(x) for x in (EXP / 'natural_manifest.jsonl').read_text(encoding='utf-8').splitlines()]
    selected = [x for x in controlled if x['profile'] in ('simple', 'merged', 'mixed') and x['variant'] in ('C0', 'L1_merge_1', 'G1_move_15', 'X1_merge_move')]
    selected += [x for x in natural if x['form'] in ('health_insurance_qualification', 'family_relation_certificate', 'hf039', 'hf414') and x['variant'] in ('C0', 'G_move_3', 'G_scale_90')]
    # Avoid giving one reader a pair from the same profile/form. 3 or 4 cases per batch.
    rng = random.Random(320261203)
    groups = {}
    for row in selected: groups.setdefault(row.get('profile', row.get('form')), []).append(row)
    batches = [[] for _ in range(4)]
    for group, rows in sorted(groups.items()):
        rng.shuffle(rows)
        for n, row in enumerate(rows): batches[n].append(row['blind_id'])
    rng.shuffle(batches)
    jobs = []
    for metric in ('m2', 'm3'):
        prompt_source = REPO / f'skills/docgen-{metric}-' / 'unused'
        source = REPO / ('skills/docgen-m2-local/references/reader_prompt.md' if metric == 'm2' else 'skills/docgen-m3-global/references/reader_prompt.md')
        target = EXP / 'reader_jobs' / f'{metric}_reader_prompt.md'
        shutil.copy2(source, target)
        for n, ids in enumerate(batches):
            job_id = f'{metric}_{n+1:02d}'
            jobs.append({'job_id': job_id, 'metric': metric, 'blind_ids': ids, 'replicate': 1})
        # Repeat C0 image: independent new context, all 7 baseline forms/profiles.
        repeat = [x['blind_id'] for x in selected if x['variant'] == 'C0']
        jobs.append({'job_id': f'{metric}_repeat', 'metric': metric, 'blind_ids': repeat, 'replicate': 2})
    dump(EXP / 'reader_jobs/pilot_selection.json', {'selected': selected, 'jobs': jobs,
          'selection_time': 'after_layer_a_before_independent_reads', 'post_hoc_selection': True,
          'reason': 'user authorized separate agents after initial report; limited balanced first independent pilot',
          'limitations': ['not all 350 pairs independently read', 'no unselected performance claims'],
          'source_files': [{'path': x, 'sha256': sha(EXP / x)} for x in ('controlled_manifest.jsonl', 'natural_manifest.jsonl')]})
    # Each agent receives only its own minimal job and image list.
    for job in jobs:
        body = [f'# Blind image reader job {job["job_id"]}', '',
                f'Metric: {job["metric"]}. Read ONLY this job, ../{job["metric"]}_reader_prompt.md, and the exact image files listed below.',
                'Do not inspect parent experiment files, other jobs, other reads, scene/HTML/oracle/manifest/results/selection files.',
                'Use view_image to actually inspect every page. Do not infer answers from image filenames, other documents, or generator structure.',
                'Each listed document is independent. Do not compare documents. Never execute scripts written by other readers.',
                f'Write raw JSON to reads/independent/{job["job_id"]}/<blind_id>.json under the experiment root.',
                'Add reader_provenance with context_independence=true, method=visual_image_read, and list of image_paths.',
                'Keep unknowns honest. A complete inventory may contain unknown tables. Do not invent missing boundaries.',
                'For M2 ALSO record x_edges and y_edges in image pixel coordinates estimated from the visible grid. If uncertain omit axes. Include page and region_hint.',
                'For M3 use page-relative 0..100 xyxy. Include ALL pages; never infer missing pages as blank.',
                'No scores and no reference/candidate correspondence. Save each document before moving to the next.', '']
        for bid in job['blind_ids']:
            body.append(f'## {bid}')
            body += [str(p.resolve()) for p in sorted((EXP / 'blind' / bid).glob('page_*.png'))]
            body.append('')
        p = EXP / 'reader_jobs/jobs' / (job['job_id']+'.md')
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text('\n'.join(body), encoding='utf-8')
    dump(EXP / 'reader_jobs/pilot_freeze.json', {'files': [{'path': str(p.relative_to(EXP)), 'sha256': sha(p)} for p in sorted((EXP / 'reader_jobs').rglob('*')) if p.is_file() and p.name != 'pilot_freeze.json']})
    print(json.dumps({'documents': len(selected), 'jobs': jobs}, ensure_ascii=False, indent=2))


if __name__ == '__main__': main()
