"""Single-pair entry point. For batch execution use report.combined.

Both entry points judge a pair the same way (astra_eval.engine.judge): the M1 base judgement
and its local enhancement, M2 and M3, and, when the config file names a model, the model's
review of open items. --m1-base keeps the M1 base judgement only and calls no model.
"""
import argparse, json, time
from pathlib import Path
from astra_eval.core.config import load
from astra_eval.core.ocr import make as make_ocr
from astra_eval.engine import judge, public, paths, observe_pair

def usage(engine,audit,text_only):
    return dict(ocr=engine.name,ocr_calls=engine.calls,llm_calls=audit['calls'],
                vlm_calls=0 if text_only else audit['calls'],cached_answers=audit['cached'],
                waiting=audit['pending'],failed_calls=audit['failed'],
                input_tokens=audit['input_tokens'],output_tokens=audit['output_tokens'])

def run(src,gen,out,m1_base=False,config=None):
    settings=load(config)
    if m1_base and settings['model']['backend']!='local':
        raise ValueError('--m1-base calls no model; use a config without a model backend')
    from report.pair import render
    start=time.perf_counter()
    engine=make_ocr(settings['ocr'])
    try:
        a,b=observe_pair(paths(src), paths(gen), engine)
    finally:engine.close()
    seen=time.perf_counter()
    data=judge(a,b,settings=settings,cache=out/'model',m1_base=m1_base)
    data['usage']=dict(usage(engine,data['model'],settings['model'].get('text_only',False)),
                       observation_seconds=round(seen-start,4),seconds=round(time.perf_counter()-start,4))
    out.mkdir(parents=True,exist_ok=True)
    (out/'result.json').write_text(json.dumps(public(data),ensure_ascii=False,indent=2),encoding='utf8')
    render(data,out)
    print({k:(v['score'],v.get('score_low'),v['status']) for k,v in data['metrics'].items()},data['usage'])
    if data['model']['pending']:
        print(f"{data['model']['pending']} model request(s) wait for an answer in {out/'model'}; "
              'write response.txt in each and run again.')

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('src',type=Path)
    p.add_argument('gen',type=Path)
    p.add_argument('--out',type=Path,default=Path('output'))
    p.add_argument('--config',type=Path,help='settings file: ocr, model backend, review, schema (default: ASTRA_CONFIG)')
    p.add_argument('--m1-base',action='store_true',help='M1 base judgement only (no local enhancement, no model)')
    run(**vars(p.parse_args()))
