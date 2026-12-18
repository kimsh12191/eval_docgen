"""Shared observation and independent metric evaluation for both CLIs."""
from pathlib import Path
from astra_eval.core.vision import observe
from astra_eval.core.matching import annotate
from astra_eval.m1.semantic import semantic
from astra_eval.m2 import local_metric
from astra_eval.m3 import global_metric

IMAGE_SUFFIXES = frozenset({'.png', '.jpg', '.jpeg', '.webp', '.bmp'})


def observe_pair(src, gen, engine):
    """Read each side once with the caller's OCR session."""
    def read(files):
        return [observe(Path(path), page, engine) for page, path in enumerate(files, 1)]

    return read(src), read(gen)


def evaluate(src,gen,metrics=("M1","M2","M3"), *, semantic_fn=semantic):
    annotate(src)
    annotate(gen)
    functions={'M1':semantic_fn,'M2':local_metric,'M3':global_metric}
    result={k:functions[k](src,gen) for k in metrics}
    issues=[]
    for side,pages in [('src',src),('gen',gen)]:
        for p in pages:
            if p['error'] or not p['words'] or not p['blocks']:
                issues.append([side,p['page'],p['error'] or 'no text or blocks'])
    if issues:
        for k,v in result.items():
            v['status']='review'
            if k=='M1' or any(not p['blocks'] for p in src+gen):
                v['score']=None
                for z in 'AB':v[z].update(score=None,status='review')
    return dict(metrics=result,issues=issues,observations={'src':src,'gen':gen})

def public(x):
    if isinstance(x,dict):return {k:public(v) for k,v in x.items() if not k.startswith('_')}
    if isinstance(x,(tuple,list)):return [public(v) for v in x]
    return x

def paths(p):
    if p.is_file():return [p]
    files=sorted(f for f in p.iterdir() if f.suffix.lower() in IMAGE_SUFFIXES)
    if not files:raise ValueError(f'No images in {p}')
    return files
