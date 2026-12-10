"""Experimental semantic component M5. Stdlib; no HTML execution or model calls."""
import argparse
import itertools
import json
import math
import statistics
from collections import Counter
from pathlib import Path

AXES = ('inventory', 'local_pattern', 'placement', 'relation')
CHECKS = ('fields', 'values', 'annotation', 'render')


def box(b):
    if not isinstance(b, list) or len(b) != 4 or any(type(x) not in (int, float) or not math.isfinite(x) or not 0 <= x <= 100 for x in b):
        raise ValueError('bbox must be four finite numbers in [0,100]')
    if not (b[0] < b[2] and b[1] < b[3]):
        raise ValueError('degenerate bbox')
    return b


def iou(a, b):
    i = max(0, min(a[2], b[2])-max(a[0], b[0])) * max(0, min(a[3], b[3])-max(a[1], b[1]))
    u = (a[2]-a[0])*(a[3]-a[1]) + (b[2]-b[0])*(b[3]-b[1]) - i
    return min(1., max(0., i/u))


def local_box(a, outer):
    x,y,X,Y = outer
    return [100*(a[0]-x)/(X-x),100*(a[1]-y)/(Y-y),100*(a[2]-x)/(X-x),100*(a[3]-y)/(Y-y)]


def component_map(c):
    if type(c.get('complete')) is not bool or type(c.get('page_count')) is not int or c['page_count'] < 1:
        raise ValueError('complete and positive page_count required')
    out = {}
    for q in c['components']:
        k = q['id']
        if not isinstance(k,str) or not k or k in out or not isinstance(q['type'],str) or not q['type']:
            raise ValueError('invalid or duplicate component ID/type')
        if type(q['page']) is not int or not 1 <= q['page'] <= c['page_count']:
            raise ValueError('invalid page index')
        b = box(q['bbox'])
        if not isinstance(q['anchors'],dict):raise ValueError('anchors must be an object')
        for a in q['anchors'].values():
            box(a)
            if a[0]<b[0]-1e-9 or a[1]<b[1]-1e-9 or a[2]>b[2]+1e-9 or a[3]>b[3]+1e-9:
                raise ValueError('anchor outside declared component')
        out[k] = q
    return out


def validate_group(g):
    if not g.get('family_id') or g.get('mode') not in ('fixed_input','family_count'):
        raise ValueError('family_id and explicit comparison mode required')
    schema, contracts = g['schema'], g['contracts']
    if not schema or not contracts:raise ValueError('frozen schema/contracts required')
    for t,s in schema.items():
        r,o=s['required'],s['optional']
        if not r or len(set(r))!=len(r) or len(set(o))!=len(o) or set(r)&set(o) or any(not isinstance(k,str) or not k for k in r+o):
            raise ValueError('invalid anchor schema '+t)
    for key,inventory in contracts.items():
        if not inventory or any(t not in schema for t in inventory.values()):raise ValueError('invalid expected inventory '+key)
    cs=g['candidates'];ids=[c['id'] for c in cs];inputs={c['input_id'] for c in cs}
    if not cs or len(ids)!=len(set(ids)) or any(not isinstance(k,str) or not k for k in ids) or not inputs<=set(contracts):raise ValueError('invalid candidate IDs or missing frozen input contract')
    if g['mode']=='fixed_input' and len(inputs)!=1:raise ValueError('fixed_input cannot mix input IDs')
    return cs


def eligibility(c, schema, contract):
    m=component_map(c);audit=c.get('audit') or {};states=[audit.get(k,'unknown') for k in CHECKS]
    if any(s not in ('pass','fail','unknown') for s in states):raise ValueError('invalid audit state')
    damage=c.get('damage')
    if damage is not None and (not isinstance(damage,dict) or any(not isinstance(v,str) or not v.strip() for v in damage.values())):raise ValueError('damage requires explicit textual evidence')
    reasons=[]
    if 'fail' in states:reasons.extend(k+' audit failed' for k in CHECKS if audit.get(k)=='fail')
    if damage:reasons.append('confirmed damage')
    if reasons:return {'state':'rejected','reasons':reasons}
    if not c['complete']:reasons.append('incomplete component read')
    if {k:v['type'] for k,v in m.items()}!=contract:reasons.append('inventory does not match frozen contract')
    for k,v in m.items():
        if v['type'] not in schema:reasons.append('unrecognized type '+v['type']);continue
        s=schema[v['type']];a=set(v['anchors']);r=set(s['required']);o=set(s['optional'])
        if not r<=a:reasons.append(k+': missing required anchor(s) '+','.join(sorted(r-a)))
        if a-r-o:reasons.append(k+': unknown anchor(s) '+','.join(sorted(a-r-o)))
    if any(s!='pass' for s in states) or not isinstance(audit.get('evidence'),str) or not audit['evidence'].strip() or damage!={}:reasons.append('independent audit not complete')
    return {'state':'unverified' if reasons else 'eligible','reasons':reasons}


def component_local(a,b):
    ks=set(a['anchors'])|set(b['anchors'])
    vals={k:1-iou(local_box(a['anchors'][k],a['bbox']),local_box(b['anchors'][k],b['bbox'])) if k in a['anchors'] and k in b['anchors'] else 1. for k in sorted(ks)}
    return (statistics.mean(vals.values()) if vals else None),vals


def relation(a,b):
    if a['page']!=b['page']:return 'next_page' if a['page']<b['page'] else 'previous_page'
    x,y,X,Y=a['bbox'];u,v,U,V=b['bbox']
    ox=max(0,min(X,U)-max(x,u))/min(X-x,U-u)
    oy=max(0,min(Y,V)-max(y,v))/min(Y-y,V-v)
    dx=(u+U-x-X)/2;dy=(v+V-y-Y)/2
    if ox>=.5 and oy>=.5:return 'overlap'
    if oy>=.5:return 'right' if dx>=0 else 'left'
    if ox>=.5:return 'below' if dy>=0 else 'above'
    return ('right' if dx>=0 else 'left')+'_'+('below' if dy>=0 else 'above')


def pair(a,b):
    A,B=component_map(a),component_map(b)
    if not a['complete'] or not b['complete']:
        return {**dict.fromkeys(AXES), 'common_components':[], 'details':{},'status':'incomplete_read'}
    ac,bc=Counter(v['type'] for v in A.values()),Counter(v['type'] for v in B.values())
    den=sum((ac|bc).values());inventory=1-sum((ac&bc).values())/den if den else None
    ids=sorted(k for k in A.keys()&B.keys() if A[k]['type']==B[k]['type'])
    loc={};pos={};relations=[]
    for k in ids:
        score,anchors=component_local(A[k],B[k]);loc[k]={'distance':score,'anchors':anchors}
        pos[k]=1-iou(A[k]['bbox'],B[k]['bbox']) if A[k]['page']==B[k]['page'] else 1.
    for i,j in itertools.combinations(ids,2):
        ra,rb=relation(A[i],A[j]),relation(B[i],B[j]);relations.append({'ids':[i,j],'a':ra,'b':rb,'distance':float(ra!=rb)})
    # Unmatched instances belong to inventory, not an invented local/placement penalty.
    lv=[v['distance'] for v in loc.values() if v['distance'] is not None]
    return {'inventory':inventory,'local_pattern':statistics.mean(lv) if lv and len(lv)==len(ids) else None,'placement':statistics.mean(pos.values()) if pos else None,'relation':statistics.mean(x['distance'] for x in relations) if relations else None,'common_components':ids,'details':{'local':loc,'placement':pos,'relations':relations},'status':'compared'}


def summarize(g):
    cs=validate_group(g);states={c['id']:eligibility(c,g['schema'],g['contracts'][c['input_id']]) for c in cs}
    good=[c for c in cs if states[c['id']]['state']=='eligible'];n=len(good);expected=n*(n-1)//2
    pairs=[{'a':a['id'],'b':b['id'],**pair(a,b)} for a,b in itertools.combinations(good,2)]
    axes={}
    for k in AXES:
        known=[p for p in pairs if p[k] is not None];vs=[p[k] for p in known];full=expected>0 and len(known)==expected
        nn=[min(p[k] for p in known if c['id'] in (p['a'],p['b'])) for c in good] if full else []
        axes[k]={'mean_pairwise':statistics.mean(vs) if full else None,'mean_nearest':statistics.mean(nn) if full else None,'exact_duplicate_fraction':sum(d<=1e-12 for d in nn)/n if full else None,'applicable_pair_mean':statistics.mean(vs) if vs else None,'known_pairs':len(known),'expected_pairs':expected,'status':'compared' if full else 'insufficient_eligible' if n<2 else 'not_applicable' if not known else 'partial_scope'}
    return {'metric':'M5_semantic_component_v2','validated':False,'score':None,'family_id':g['family_id'],'mode':g['mode'],'n_total':len(cs),'n_eligible':n,'valid_yield':n/len(cs),'eligibility':states,'axes':axes,'pairs':pairs}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--input',required=True);p.add_argument('--output',required=True);a=p.parse_args();result=summarize(json.loads(Path(a.input).read_text(encoding='utf-8')));out=Path(a.output);out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')

if __name__=='__main__':main()
