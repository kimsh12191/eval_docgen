"""Image-only, fresh-context repeated reading jobs for real merge/split ladders."""
import hashlib,json,random,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
REPO=ROOT.parents[4]
def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def dump(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    if (ROOT/'reader_jobs/plan.json').exists():raise SystemExit('Already frozen')
    manifest=load(ROOT/'manifest.json');docs={};rng=random.Random(202612041)
    for rec in manifest['records']:
        form=rec['document']
        for key,image,base in [(form+'__C0',rec['source_table_png'],True),(rec['id'],rec['candidate_table_png'],False)]:
            if key in docs:continue
            bid='S'+''.join(rng.choices('23456789ABCDEFGHJKLMNPQRSTUVWXYZ',k=9));dest=ROOT/'blind'/bid/'table.png';dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(ROOT/image,dest)
            docs[key]={'key':key,'form':form,'blind_id':bid,'image':str(dest.relative_to(ROOT)),'source_image':image,'sha256':sha(dest),'baseline':base}
    (ROOT/'reader_jobs').mkdir(exist_ok=True)
    shutil.copy2(REPO/'skills/docgen-m2-local/references/reader_prompt.md',ROOT/'reader_jobs/reader_prompt.md')
    jobs=[]
    for rep in (1,2,3):
        pool=[d for d in docs.values() if rep<3 or d['baseline']];by_form={}
        for d in pool:by_form.setdefault(d['form'],[]).append(d)
        batches=[[] for _ in range(max(map(len,by_form.values())))];rng.shuffle(batches)
        for values in by_form.values():
            rng.shuffle(values)
            for n,d in enumerate(values):batches[n].append(d)
        for n,batch in enumerate(batches):
            jobid=f'r{rep}_{n+1:02d}';job={'job_id':jobid,'replicate':rep,'documents':[d['key'] for d in batch],'blind_ids':[d['blind_id'] for d in batch]};jobs.append(job)
            lines=[f'# Independent physical table reading {jobid}',
              'Read ONLY this job, ../reader_prompt.md, and exact table images below. Do not inspect parent source/HTML/oracle/manifests/results/other jobs or reads.',
              'Actually view every image with view_image. Each image is one complete real-document target table. Read it independently. Do not compare documents or guess expected changes.',
              'Produce JSON per image: complete, tables, unknown_ids; each table has arbitrary local id, grid of anonymous physical cell labels, x_edges/y_edges estimated in image pixels, page=1, neutral region_hint.',
              'Use the smallest PHYSICAL rectangular atomic lattice supported by visible boundaries. Same blank cell across a missing boundary is one cell, not multiple cells. Wrapped text is not an extra grid row. All repeated labels must occupy a rectangle.',
              'No score, no reference/candidate alignment, no answers from HTML. Mark uncertainty honestly and do not invent boundaries.',
              f'Write reads/independent/{jobid}/<blind_id>.json under m2_sensitivity. Add reader_provenance with context_independence=true, method=visual_image_read, image_paths.',
              'Do not spawn agents. Save each observation before the next.','']
            for d in batch:lines+=['## '+d['blind_id'],str((ROOT/d['image']).resolve()),'']
            path=ROOT/'reader_jobs/jobs'/(jobid+'.md');path.parent.mkdir(exist_ok=True);path.write_text('\n'.join(lines),encoding='utf-8')
    plan={'documents':list(docs.values()),'jobs':jobs,'planned_reads':sum(len(j['documents']) for j in jobs),
          'protocol':'2 independent reads per condition, 3 per baseline; a job never sees two conditions of the same form',
          'manifest_sha256':sha(ROOT/'manifest.json')}
    dump(ROOT/'reader_jobs/plan.json',plan)
    dump(ROOT/'reader_jobs/freeze.json',{'files':[{'path':str(p.relative_to(ROOT)),'sha256':sha(p)} for p in [ROOT/'PREREGISTRATION.md',ROOT/'manifest.json',ROOT/'reader_jobs/plan.json',Path(__file__)]+sorted((ROOT/'reader_jobs').rglob('*.md'))]})
    print(json.dumps({'images':len(docs),'reads':plan['planned_reads'],'jobs':[{k:v for k,v in j.items() if k in ('job_id','replicate','blind_ids')} for j in jobs]},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
