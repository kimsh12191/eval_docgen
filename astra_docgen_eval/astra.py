"""Single-pair entry point. For batch execution use pipelines.combined.

M1 is evaluated the same way as pipelines.combined: the base judgement followed by the
local enhancement (astra_eval.m1.refinement). --m1-base keeps the base judgement only,
for comparison with results produced before the enhancement became the default.
"""
import argparse, json, time
from pathlib import Path
from astra_eval.core.vision import OCR
from astra_eval.engine import evaluate, public, paths, observe_pair

def run(src,gen,out,m1_base=False,m1_plan=False,deepseek_config=None,text_only=False):
    # m1_plan is accepted for older scripts; the enhancement is now on by default.
    if m1_base and deepseek_config:
        raise ValueError('--m1-base cannot be combined with --deepseek-config')
    from pipelines.report import render
    start=time.perf_counter()
    engine=OCR()
    try:
        a,b=observe_pair(paths(src), paths(gen), engine)
    finally:engine.close()
    seen=time.perf_counter()
    data=evaluate(a,b)
    data['usage']=dict(ocr_calls=engine.calls,vlm_calls=0,input_tokens=0,output_tokens=0,
                       observation_seconds=round(seen-start,4),seconds=round(time.perf_counter()-start,4))
    if not m1_base:
        from astra_eval.m1.deepseek import settings
        from astra_eval.m1.verification import apply
        data['usage'].update(apply(data,settings(deepseek_config) if deepseek_config else None,text_only))
        data['usage']['seconds']=round(time.perf_counter()-start,4)
    out.mkdir(parents=True,exist_ok=True)
    (out/'result.json').write_text(json.dumps(public(data),ensure_ascii=False,indent=2),encoding='utf8')
    render(data,out)
    print({k:(v['score'],v['status']) for k,v in data['metrics'].items()},data['usage'])

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('src',type=Path)
    p.add_argument('gen',type=Path)
    p.add_argument('--out',type=Path,default=Path('output'))
    mode=p.add_mutually_exclusive_group()
    mode.add_argument('--m1-base',action='store_true',help='skip the local M1 enhancement (previous default)')
    mode.add_argument('--m1-plan',action='store_true',help='kept for compatibility; the local enhancement is the default')
    mode.add_argument('--deepseek-config',type=Path,help='opt in to internal M1 verification after the local enhancement')
    p.add_argument('--text-only',action='store_true',help='send OCR and relative coordinates without images')
    run(**vars(p.parse_args()))
