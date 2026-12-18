"""Apply local evidence first. Only an explicit private configuration allows a request."""
import http.client
import time

from . import deepseek
from .refinement import prepare
from .proposals import adjudicate


def verify(local,qs,config=None,text_only=False):
    # config is (validated settings, payload), or None for disconnected planning.
    audit=dict(status='planned' if qs else 'skipped',questions=qs,attempts=0,accepted=0,
               input_tokens=0,output_tokens=0,seconds=0)
    if not qs or config is None:return local,audit
    cfg,payload=config
    start=time.perf_counter()
    audit.update(attempts=1,model=cfg['model'],text_only=text_only,input_tokens=None,output_tokens=None)
    try:
        reply=deepseek.post(cfg,payload)
        usage=reply.get('usage') or {}
        for k,t in [('input','prompt_tokens'),('output','completion_tokens')]:
            v=usage.get(t)
            if type(v)==int and v>=0:audit[k+'_tokens']=v
        answers=deepseek.parse(reply,len(qs))
    except (OSError,http.client.HTTPException,KeyError,ValueError,TypeError,IndexError,AttributeError) as err:
        audit.update(status='failed',error=type(err).__name__)
        if isinstance(err,ConnectionError) and str(err).startswith('HTTP '):audit['http']=str(err)
        return local,audit
    finally:audit['seconds']=round(time.perf_counter()-start,4)
    # Do not authorize a B deduction from a value comparison or a single
    # unsupported assertion. Only an explicit pair of different roles qualifies.
    from astra_eval.m1.binding_roles import payload
    from astra_eval.core.vision import clean
    for q,item in zip(qs,answers):
        if q['axis']!='B' or item['decision']!='loss':continue
        old,new=item.get('before',''),item.get('after','')
        if (item.get('relation') not in ('owner','header','option','scope')
                or not clean(old) or not clean(new) or clean(old)==clean(new)
                or payload(old) or payload(new)
                or q.get('binding',{}).get('edge')=='payload'):
            item.update(decision='unknown',guard='unverified structural change')
    audit.update(status='answered',accepted=1,answers=answers)
    events=[dict(q,**answer,source='deepseek') for q,answer in zip(qs,answers)]
    losses=[e for e in events if e['decision']=='loss']
    unknown=[e for e in events if e['decision']=='unknown']
    return (adjudicate(local,losses,unknown) if losses or unknown else local),audit

def apply(data,cfg=None,text_only=False):
    before=data['metrics']['M1']
    src,gen=[data['observations'][k] for k in ('src','gen')]
    local,qs=prepare(src,gen,before) if not data['issues'] else (before,[])
    request=(cfg,deepseek.make_request(src,gen,qs,cfg['model'],text_only)) if qs and cfg else None
    m,audit=verify(local,qs,request,text_only)
    audit.update(baseline=before['score'],local=local['score'])
    data['metrics']['M1']=dict(m,verification=audit)
    return dict(llm_calls=audit['attempts'],vlm_calls=0 if text_only else audit['attempts'],
                accepted=audit['accepted'],input_tokens=audit['input_tokens'],output_tokens=audit['output_tokens'])


