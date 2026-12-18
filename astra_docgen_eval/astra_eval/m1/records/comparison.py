"""Compare distinct owner, role and value nodes."""
from collections import Counter
from astra_eval.core.scoring import event
from .nodes import ref, words
from .people import align_names, column_groups, complete_split, person_groups
from .roles import parallel_changes, role_changes
from .tables import headless

def signature(value):
    return value['key']

def cycles(mapping):
    """Only closed, nontrivial permutations, never a partial disappearance."""
    seen=set()
    for name in sorted(mapping):
        if name in seen:continue
        seq=[]
        while name not in seen and name in mapping:
            seq.append(name)
            seen.add(name)
            name=mapping[name]
        if name in seq:
            cycle=seq[seq.index(name):]
            if len(cycle)>1:yield cycle

def inspect_group(role,src,gen):
    def unique(rows):
        counts=Counter(r['name']['key'] for r in rows)
        return {r['name']['key']:r for r in rows if counts[r['name']['key']]==1 and 'value' in r}
    a,b=unique(src),unique(gen)
    shared=set(a)&set(b)
    def catalog(rows):
        counts=Counter(signature(r['value']) for r in rows if 'value' in r)
        return {signature(r['value']):r['name']['key'] for r in rows
                if 'value' in r and counts[signature(r['value'])]==1 and r['name']['key'] in shared}
    first,second=catalog(src),catalog(gen)
    movement={first[v]:second[v] for v in first.keys()&second.keys()}
    events=[]
    trace=dict(role=role,source=len(src),generated=len(gen),unique_owners=len(shared),
               stable=sum(v==k for k,v in movement.items()),cycles=[])
    trace['bindings']=[
        dict(src_name=ref(a[k]['name']),src_value=ref(a[k]['value']),
             gen_name=ref(b[k]['name']),gen_value=ref(b[k]['value']))
        for k in sorted(shared) if movement.get(k)==k]
    for cycle in cycles(movement):
        links=[]
        for name in cycle:
            x,y=a[name],b[movement[name]]
            links.append(dict(src_name=ref(x['name']),src_attribute=ref(x['role']),src_value=ref(x['value']),
                              gen_name=ref(y['name']),gen_attribute=ref(y['role']) if y['role'] else None,gen_value=ref(y['value']),
                              src_method=x['direction'],gen_method=y['direction']))
            if y.get('registration'):links[-1]['registration']=y['registration']
        first_link=links[0]
        trace['cycles'].append(links)
        events.append(event('owner permutation',first_link['src_value'],first_link['gen_value'],
                            key=role,axis='B',owner_edges=links,
                            evidence='distinct name anchors, repeated attribute and closed identifier permutation'))
    # Report coverage separately from loss. A name can be fully aligned
    # while the identifier was simply replaced, with no evidence of transfer.
    reasons=[]
    for side,rows in [('src',src),('gen',gen)]:
        names=Counter(r['name']['key'] for r in rows)
        values=Counter(signature(r['value']) for r in rows if 'value' in r)
        if any(n>1 for n in names.values()):reasons.append(side+'_duplicate_name')
        if any(n>1 for n in values.values()):reasons.append(side+'_duplicate_value')
        if any('value' not in r for r in rows):reasons.append(side+'_missing_value')
    if set(a)!=set(b):reasons.append('unmatched_owner')
    if len(movement)-trace['stable']>sum(map(len,trace['cycles'])):
        reasons.append('partial_transfer')
    trace['unresolved']=reasons
    trace['decision']=('loss' if events else 'review' if reasons else
                       'preserved' if trace['stable']==len(shared) else 'changed_value')
    return events,trace

def compare(src,gen):
    ws,wt=words(src),words(gen)
    a,b=person_groups(ws),person_groups(wt)
    # A repeated header with row values can also be reshaped into cards.
    for rows,pages in [(a,src),(b,gen)]:
        for key,group in column_groups(pages).items():
            if len(group)>len(rows.get(key,[])):rows[key]=group
    events=[]
    traces=[]
    for key in sorted(a.keys()&b.keys()):
        if not a[key] or not b[key]:continue
        aligned,repaired=align_names(src,gen,a[key],b[key])
        aligned=complete_split(ws,wt,a[key],aligned)
        found,t=inspect_group(key,a[key],aligned)
        t['visual_identity_links']=repaired
        events.extend(found)
        traces.append(t)
    for fn in (role_changes,parallel_changes):
        more,notes=fn(ws,wt)
        events.extend(more)
        traces.extend(notes)
    more,_=headless(src,gen)
    return events+more,traces
