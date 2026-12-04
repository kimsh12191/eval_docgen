import hashlib,json,random,shutil
from pathlib import Path
R=Path(__file__).resolve().parents[1]; OLD=R.parent
def load(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def dump(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
rows=load(OLD/'results/independent_summary.json')['rows']; docs={}
for row in rows:
    for side in ('reference','candidate'):
        key=row['m3_'+side];docs[key]={'form':row['form'],'images':row[side+'_images']}
rng=random.Random(2026120404);ids=list(docs);rng.shuffle(ids); records=[]
for i,key in enumerate(ids):
    bid='B'+hashlib.sha256(('v4:'+key).encode()).hexdigest()[:9].upper(); dest=R/'blind'/bid;dest.mkdir(parents=True,exist_ok=True)
    paths=[]
    for j,p in enumerate(docs[key]['images'],1):
        out=dest/f'page_{j}.png';shutil.copy2(OLD/p,out);paths.append(out.relative_to(R).as_posix())
    records.append({'blind_id':bid,'old_id':key,'form':docs[key]['form'],'images':paths})
jobs=[]
while records:
    picked=[];forms=set()
    for item in list(records):
        if item['form'] not in forms and len(picked)<3:
            picked.append(item);forms.add(item['form']);records.remove(item)
    jobs.append({'job_id':f'm3v2_{len(jobs)+1:02}','documents':picked})
dump(R/'reader_plan.json',{'jobs':jobs,'documents':len(ids),'pages':sum(len(x['images']) for j in jobs for x in j['documents'])})
for j in jobs:
    dump(R/'jobs'/(j['job_id']+'.json'),{'job_id':j['job_id'],'documents':[{'blind_id':x['blind_id'],'images':x['images']} for x in j['documents']]})
dump(R/'input_freeze.json',{'plan_sha256':hashlib.sha256((R/'PLAN.md').read_bytes()).hexdigest(),'files':[{'path':p.relative_to(R).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in sorted((R/'blind').rglob('*.png'))]})
print(json.dumps({'jobs':[j['job_id'] for j in jobs],'documents':len(ids)},indent=2))
