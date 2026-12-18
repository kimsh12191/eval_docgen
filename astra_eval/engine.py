"""Shared observation, independent metric evaluation and the full judgement for both CLIs."""
from pathlib import Path
from astra_eval.core.vision import observe
from astra_eval.core.matching import annotate
from astra_eval.m1.semantic import semantic
from astra_eval.m2 import local_metric
from astra_eval.m3 import global_metric
from astra_eval.core import model as models, questions as qa
from astra_eval.core.labels import vocabulary, recording
from astra_eval.core.scoring import settle
from astra_eval.m1 import verification as m1_rules
from astra_eval import schema as schemas

IMAGE_SUFFIXES = frozenset({'.png', '.jpg', '.jpeg', '.webp', '.bmp'})


def observe_pair(src, gen, engine):
    """Read each side once with the caller's OCR session."""
    def read(files):
        return [observe(Path(path), page, engine) for page, path in enumerate(files, 1)]

    return read(src), read(gen)


def evaluate(src,gen,metrics=("M1","M2","M3")):
    annotate(src)
    annotate(gen)
    functions={'M1':semantic,'M2':local_metric,'M3':global_metric}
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
                v.update(score=None,score_low=None)
                for z in 'AB':v[z].update(score=None,score_low=None,status='review')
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

# ---------------------------------------------------------------------------------------
# Full judgement: optional source-form schema, the metrics, the M1 local enhancement and
# optional model review of open items. Both entry points (astra.py, report.combined) use it.

MODEL_ERRORS=(ConnectionError,ValueError,KeyError,TypeError,IndexError,AttributeError)

def _usable(pages):
    return all(not p['error'] and p['words'] and p['blocks'] for p in pages)

def _spent(audit,usage):
    if usage.get('cached'):
        audit['cached']+=1
        return
    audit['calls']+=1
    for k in ('input_tokens','output_tokens'):
        if isinstance(usage.get(k),int):audit[k]+=usage[k]
    audit['seconds']=round(audit['seconds']+(usage.get('seconds') or 0),3)

def _review(data,k,candidates,cfg,rules,cache,audit):
    """Ask about one metric's M1 candidates and review items, then apply the answers."""
    m=data['metrics'][k]
    src,gen=data['observations']['src'],data['observations']['gen']
    qs=qa.collect(k,m,candidates)
    skipped=max(0,len(qs)-int(rules['max_questions']))
    qs=qs[:int(rules['max_questions'])]
    v=dict(status='answered' if qs else 'skipped',baseline=m.get('baseline',m['score']),local=m['score'],
           attempts=0,questions=[dict(q['item'],axis=q['axis'],check=q['check']) for q in qs],
           answers=[None]*len(qs),not_asked=skipped)
    review,candidate_qs,candidate_as=[],[],[]
    batch=int(rules['batch'])
    for start in range(0,len(qs),batch):
        part=qs[start:start+batch]
        prompt,images=qa.request(part,src,gen,cfg.get('text_only',False))
        try:
            text,usage=models.ask(cfg,qa.RULES,prompt,images,cache)
            _spent(audit,usage)
            v['attempts']+=1
            try:got=qa.answers(models.answer_json(text),part)
            except ValueError:
                # A malformed answer is asked once more with a reminder (a new request and cache entry).
                text,usage=models.ask(cfg,qa.RULES,prompt+qa.AGAIN,images,cache)
                _spent(audit,usage)
                v['attempts']+=1
                got=qa.answers(models.answer_json(text),part)
        except models.Pending as wait:
            audit['pending']+=1
            v.setdefault('waiting',[]).append(str(wait))
            continue
        except MODEL_ERRORS as err:
            audit['failed']+=1
            v.setdefault('errors',[]).append(f'{type(err).__name__}: {err}'[:300])
            continue
        for i,(q,a) in enumerate(zip(part,got)):
            if k=='M1':a=m1_rules.guard(dict(q['item'],axis=q['axis']),a)
            v['answers'][start+i]=a
            if 'priority' in q['item']:
                candidate_qs.append(q['item'])
                candidate_as.append(a)
            else:
                review.extend((it,a) for it in q['items'])
    if v.get('waiting'):v['status']='pending'
    elif v.get('errors'):v['status']='failed' if not v['attempts'] else 'partial'
    result=settle(m,{id(it):a for it,a in review}) if review else m
    if candidate_qs:result=m1_rules.resolve(result,candidate_qs,candidate_as)
    data['metrics'][k]=dict(result,verification=v)

def judge(src,gen,metrics=('M1','M2','M3'),settings=None,cache=None,m1_base=False):
    """Evaluate one observed pair as configured (settings from core/config.load).

    m1_base keeps the M1 base judgement only (no local enhancement, no model). cache is
    the folder for model requests and answers; it is required when a model is configured.
    """
    from astra_eval.core.config import load
    settings=settings or load()
    cfg,rules=settings['model'],settings['review']
    asking=cfg['backend']!='local' and not m1_base
    if asking and cache is None:raise ValueError('A model backend needs a cache folder')
    audit=dict(backend=cfg['backend'],model=cfg['model'],calls=0,cached=0,pending=0,failed=0,
               input_tokens=0,output_tokens=0,seconds=0)
    vocab=dict(fields=[],roles=[])
    if asking and settings['schema']['enabled'] and _usable(src):
        try:
            fields,roles,record=schemas.extract(src,cfg,cache)
            _spent(audit,record.pop('usage'))
            vocab=dict(fields=fields,roles=roles)
            audit['schema']=dict(record,status='answered')
        except models.Pending as wait:
            audit['pending']+=1
            audit['schema']=dict(status='pending',request=str(wait))
        except MODEL_ERRORS as err:
            audit['failed']+=1
            audit['schema']=dict(status='failed',error=f'{type(err).__name__}: {err}'[:300])
    with vocabulary(vocab['fields'],vocab['roles']), recording() as hits:
        data=evaluate(src,gen,metrics)
        candidates=[]
        if 'M1' in metrics and not m1_base:
            candidates=m1_rules.local(data,int(rules['m1_candidates']) if asking else 3)
        if asking and not data['issues']:
            for k in metrics:
                if k in rules['metrics']:_review(data,k,candidates if k=='M1' else [],cfg,rules,cache,audit)
        if 'M1' in metrics and not m1_base and 'verification' not in data['metrics']['M1']:
            m=data['metrics']['M1']
            data['metrics']['M1']['verification']=dict(
                status='planned' if candidates else 'skipped',baseline=m['baseline'],local=m['local'],attempts=0,
                questions=[dict(c,check=qa.check('M1',c)) for c in candidates],answers=[None]*len(candidates))
    data['model']=audit
    # Labels the field and role dictionaries accepted in this judgement, and by which rule.
    data['rules']={k:[dict(key=key,rule=rule) for key,rule in sorted(v.items())] for k,v in hits.items()}
    return data
