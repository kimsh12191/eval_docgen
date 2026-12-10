"""Experimental set diversity using raw M4/M6. No automatic semantic approval."""
import argparse,json,itertools,statistics,math
from pathlib import Path
from m4_grid import score_documents
from m4_geometry import score_geometry
from m6_layout import compare_documents
KEYS=('topology','geometry','global')
CHECKS=('fields','values','annotation','render')

def eligible(c):
    audit=c.get('audit') or {}
    states=[audit.get(k,'unknown') for k in CHECKS]
    if any(x not in ('pass','fail','unknown') for x in states):raise ValueError('invalid audit state')
    if 'fail' in states or c.get('damage'):return 'rejected'
    if all(x=='pass' for x in states) and c.get('damage')=={} and audit.get('evidence'):return 'eligible'
    return 'unverified'

def symmetric_distance(fn,a,b):
    r,s=fn(a,b),fn(b,a)
    if r['score'] is None or s['score'] is None:return None
    return min(1.,max(0.,1-(r['score']+s['score'])/2))

def pair(a,b):
    if not a.get('input_id') or a.get('input_id')!=b.get('input_id'):raise ValueError('same frozen input required')
    return {k:symmetric_distance(fn,a[field],b[field]) for k,fn,field in [('topology',score_documents,'grid'),('geometry',score_geometry,'grid'),('global',compare_documents,'layout')]}

def summarize(candidates):
    if not candidates:raise ValueError('empty candidate set')
    ids=[c['id'] for c in candidates];inputs={c.get('input_id') for c in candidates}
    if len(ids)!=len(set(ids)) or len(inputs)!=1 or not next(iter(inputs)):raise ValueError('unique IDs and one known input required')
    states={c['id']:eligible(c) for c in candidates};good=[c for c in candidates if states[c['id']]=='eligible']
    n=len(good);pairs=[{'a':a['id'],'b':b['id'],**pair(a,b)} for a,b in itertools.combinations(good,2)]
    expected=n*(n-1)//2;axes={}
    for k in KEYS:
        known=[p for p in pairs if p[k] is not None];v=[p[k] for p in known]
        # Do not silently compute nearest neighbours from incomplete distance matrices.
        full=expected>0 and len(known)==expected
        nn=[min(p[k] for p in known if c['id'] in (p['a'],p['b'])) for c in good] if full else []
        axes[k]={'mean_pairwise':statistics.mean(v) if full else None,'mean_nearest':statistics.mean(nn) if full else None,'exact_duplicate_fraction':sum(d<=1e-12 for d in nn)/n if full else None,'known_pairs':len(known),'expected_pairs':expected,'status':'compared' if full else 'insufficient_eligible' if n<2 else 'unmeasured_or_partial'}
    return {'metric':'M5_structural_set_v1','validated':False,'score':None,'input_id':next(iter(inputs)),'n_total':len(candidates),'n_eligible':n,'valid_yield':n/len(candidates),'eligibility':states,'axes':axes,'pairs':pairs}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--input',required=True);p.add_argument('--output',required=True);a=p.parse_args();r=summarize(json.loads(Path(a.input).read_text(encoding='utf-8')));Path(a.output).write_text(json.dumps(r,indent=2,ensure_ascii=False,allow_nan=False)+'\n',encoding='utf-8')
if __name__=='__main__':main()
