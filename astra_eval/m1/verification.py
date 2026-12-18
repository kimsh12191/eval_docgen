"""M1 after the base judgement: the local enhancement, and the M1 rules for model answers.

Model calls themselves are made by the engine (astra_eval/engine.py, core/model.py). This
module only decides what an M1 answer may change.
"""
from astra_eval.core.vision import clean
from .binding_roles import payload
from .refinement import prepare
from .proposals import adjudicate

RELATIONS=('owner','header','option','scope')

def local(data,limit=3):
    """Apply the local enhancement to data['metrics']['M1'] and return the candidate questions.

    limit bounds how many unresolved candidates are returned for a model to answer.
    """
    before=data['metrics']['M1']
    src,gen=[data['observations'][k] for k in ('src','gen')]
    m,questions=prepare(src,gen,before,limit=limit) if not data['issues'] else (before,[])
    data['metrics']['M1']=dict(m,baseline=before['score'],local=m['score'])
    return questions

def guard(question,answer):
    """A B loss needs an explicit pair of different structural roles, not a value change."""
    if question['axis']!='B' or answer['decision']!='loss':return answer
    old,new=answer.get('before',''),answer.get('after','')
    if (answer.get('relation') not in RELATIONS or not clean(old) or not clean(new) or clean(old)==clean(new)
            or payload(old) or payload(new) or question.get('binding',{}).get('edge')=='payload'):
        return dict(answer,decision='unknown',guard='unverified structural change')
    return answer

def resolve(m,questions,answers):
    """Apply answers to M1 candidates: losses become defects, unknowns become review items."""
    events=[dict(q,**a,source='model') for q,a in zip(questions,answers)]
    losses=[e for e in events if e['decision']=='loss']
    unknown=[e for e in events if e['decision']=='unknown']
    return adjudicate(m,losses,unknown) if losses or unknown else m
