"""Shared image observations, separate Astra metric runs and local reports."""
import argparse,hashlib,json,time,sys
from pathlib import Path
from astra_eval.engine import judge, paths, public, observe_pair, IMAGE_SUFFIXES
from astra_eval.core.config import load
from astra_eval.core.ocr import make as make_ocr
from report.pair import render
from .dashboard import rebuild,read,save

NAMES=['m1','m2','m3']
def inventory(folder):
    docs={}
    for p in sorted(folder.iterdir()):
        if p.name.startswith('.'):continue
        if p.is_dir():key=p.name
        elif p.suffix.lower() in IMAGE_SUFFIXES:key=p.stem
        else:continue
        if key in docs or key in ('.','..') or not key:raise ValueError('Invalid or duplicated document '+key)
        docs[key]=paths(p)
    return docs

def select(a):
    src,gen=inventory(a.src_dir),inventory(a.gen_dir)
    ids=(a.ids or '').split(',')
    if a.ids_file:ids+=a.ids_file.read_text(encoding='utf-8-sig').splitlines()
    ids=list(dict.fromkeys(k.strip() for k in ids if k.strip())) or sorted(src.keys()|gen.keys())
    if not ids:raise ValueError('No image pairs')
    missing=[k for k in ids if k not in src or k not in gen]
    if missing:raise ValueError('Missing image pair '+str(missing))
    return [dict(pair_id=k,src=[str(p.resolve()) for p in src[k]],gen=[str(p.resolve()) for p in gen[k]]) for k in ids]

def fingerprint(row,backend,config,text_only,ocr):
    h=hashlib.sha256()
    for f in row['src']+row['gen']:h.update(hashlib.sha256(Path(f).read_bytes()).digest())
    h.update(json.dumps([row,backend,text_only],sort_keys=True).encode())
    # Windows OCR runs keep their earlier signatures, so existing output folders still resume.
    if ocr['backend']!='windows':h.update(json.dumps(ocr,sort_keys=True).encode())
    if config:h.update(config.read_bytes())
    return h.hexdigest()

def run(a,keys,single):
    rows=select(a)
    out=a.out
    settings=load(a.config)
    config=Path(settings['path']) if settings['path'] else None
    backend,text_only=settings['model']['backend'],settings['model'].get('text_only',False)
    ocr=settings['ocr']
    out.mkdir(parents=True,exist_ok=True)
    if not single:
        save(out/'combined.json',dict(metrics=keys,truth=str(a.truth.resolve()) if a.truth else None))
    for k in keys:
        root=out if single else out/k
        root.mkdir(exist_ok=True)
        (root/'inputs.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows),encoding='utf8')
    engine=None
    errors=0
    try:
        for row in rows:
            eid=row['pair_id']
            sig=fingerprint(row,backend,config,text_only,ocr)
            pending={}
            for k in keys:
                path=(out if single else out/k)/eid
                path.mkdir(exist_ok=True)
                if (path/'run.json').exists() and read(path/'run.json').get('signature')!=sig:
                    raise ValueError('Input or settings changed. Use another --out directory.')
                done=(path/'run.json').exists() and read(path/'run.json').get('status')=='done'
                if done and (path/(k+'.json')).exists() and (path/'report.html').exists():
                    print(k,eid,'resume')
                else:pending[k]=path
            if not pending:continue
            start=time.perf_counter()
            if engine is None:engine=make_ocr(ocr)
            calls=engine.calls
            src,gen=observe_pair(row['src'], row['gen'], engine)
            elapsed=round(time.perf_counter()-start,4)
            for k,path in pending.items():
                info=dict(pair_id=eid,signature=sig,backend=backend,status='running')
                save(path/'run.json',info)
                try:
                    t=time.perf_counter()
                    data=judge(src,gen,[k.upper()],settings,cache=out/'model')
                    m=data['model']
                    usage=dict(ocr=engine.name,ocr_calls_shared=engine.calls-calls,shared_seconds=elapsed,
                               llm_calls=m['calls'],vlm_calls=0 if text_only else m['calls'],cached_answers=m['cached'],
                               waiting=m['pending'],failed_calls=m['failed'],
                               input_tokens=m['input_tokens'],output_tokens=m['output_tokens'])
                    usage['metric_seconds']=round(time.perf_counter()-t,4)
                    data['usage']=usage
                    metric=data['metrics'][k.upper()]
                    render(data,path)
                    save(path/(k+'.json'),public(dict(metric,usage=usage,issues=data['issues'],schema=m.get('schema'),
                                                      model={x:y for x,y in m.items() if x!='schema'},rules=data['rules'])))
                    # A relay request without an answer yet: run again after answering it.
                    info.update(status='waiting' if m['pending'] else 'done',usage=usage)
                    print(k,eid,metric['score'],metric.get('score_low'),metric['status'],
                          f"waiting {m['pending']}" if m['pending'] else '',flush=True)
                except Exception as err:
                    errors+=1
                    info.update(status='failed',error=str(err))
                    print(k,eid,'failed',err,file=sys.stderr)
                save(path/'run.json',info)
            rebuild(out,keys,single)
    finally:
        if engine:engine.close()
    rebuild(out,keys,single)
    return int(errors>0)

def main(single=None):
    p=argparse.ArgumentParser()
    commands=p.add_subparsers(dest='cmd',required=True)
    for name in ['run','report','status']:
        sub=commands.add_parser(name)
        sub.add_argument('--out',type=Path,required=True)
        if name=='status':sub.add_argument('--no-server',action='store_true')
        if name!='status' and not single:sub.add_argument('--truth',type=Path)
        if name!='run':continue
        for side in ['src','gen']:sub.add_argument('--'+side+'-dir',type=Path,required=True)
        sub.add_argument('--ids')
        sub.add_argument('--ids-file',type=Path)
        sub.add_argument('--config',type=Path,help='settings file: ocr, model backend, review, schema (default: ASTRA_CONFIG)')
        if not single:sub.add_argument('--metrics',default='m1,m2,m3')
    a=p.parse_args()
    if single:keys=[single]
    elif a.cmd=='run':
        keys=list(dict.fromkeys(k.strip().lower() for k in a.metrics.split(',')))
        if not set(keys)<=set(NAMES):p.error('Use m1,m2,m3')
    else:
        meta=read(a.out/'combined.json')
        keys=meta['metrics']
        if getattr(a,'truth',None):save(a.out/'combined.json',dict(meta,truth=str(a.truth.resolve())))
    if a.cmd=='run':return run(a,keys,single)
    if a.cmd=='report':rebuild(a.out,keys,single)
    for k in keys:
        root=a.out if single else a.out/k
        rows=[json.loads(line) for line in (root/'inputs.jsonl').read_text(encoding='utf8').splitlines()]
        from collections import Counter
        states=Counter()
        for row in rows:
            f=root/row['pair_id']/'run.json'
            states[read(f)['status'] if f.exists() else 'pending']+=1
        print(k,dict(states))
    return 0

if __name__=='__main__':raise SystemExit(main())
