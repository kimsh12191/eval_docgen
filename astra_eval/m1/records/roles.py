"""Intra-record attributes and opposed temporal roles."""
import re
from collections import Counter, defaultdict
from difflib import SequenceMatcher
from itertools import combinations
from astra_eval.core.scoring import event
from astra_eval.core.vision import center, size
from .nodes import join, ref, same_line
from .people import people

def similarity(a,b):
    return SequenceMatcher(None,a,b,autojunk=False).ratio()

def role_changes(ws,wt):
    """A role repeated beside the same typed attribute migrates to another slot.
    Compare name-relative positions only within independently aligned records."""
    def unique(rows):
        counts=Counter(p['name']['key'] for p in rows)
        return {r['name']['key']:r['name'] for r in rows if counts[r['name']['key']]==1}
    left,right=unique(people(ws)),unique(people(wt))
    shared=sorted(set(left)&set(right))
    if len(shared)<2:return [],[]
    result=[]
    notes=[]
    def vicinity(seq,n):
        x,y=center(n['box'])
        h=size(n['box'])[1]
        return [w for w in seq if w['page']==n['page'] and -h<center(w['box'])[1]-y<3*h]
    windows={k:vicinity(ws,left[k]) for k in shared}
    counts=Counter(word for win in windows.values() for word in set(w['key'] for w in win))
    for person in shared:
        a,b=left[person],right[person]
        h=size(a['box'])[1]
        src=windows[person]
        gen=vicinity(wt,b)
        for label in src:
            name=label['key']
            if counts[name]<2 or len(name)<3 or not name.isalpha():continue
            originals=[w for w in same_line(label,src) if w['box'][0]-label['box'][2]<4*h]
            if not originals or not originals[0]['key'].isdigit() or len(originals[0]['key'])<4:continue
            original=originals[0]
            targets=[w for w in gen if w['key']==original['key']]
            if len(targets)!=1:continue
            value=targets[0]
            dx,dy=[v-u for u,v in zip(center(original['box']),center(value['box']))]
            if any(abs(v-u-d)>h for u,v,d in zip(center(a['box']),center(b['box']),(dx,dy))):continue
            def projected(n):
                x,y,u,v=n['box']
                section=[w for w in gen if x+dx-h*.6<=center(w['box'])[0]<=u+dx+h*.6
                         and y+dy-h*.25<=center(w['box'])[1]<=v+dy+h*.25]
                return join(sorted(section,key=lambda t:t['box'][0])) if section else None
            other=projected(label)
            if not other or len(other['key'])<3 or similarity(other['key'],name)>.55:continue
            for alt in src:
                if counts[alt['key']]<2 or alt['key']==name or not alt['key'].isalpha():continue
                # Trailing OCR digits often come from a damaged bracket.
                if similarity(alt['key'],other['key'].rstrip('0123456789'))<.73:continue
                moved=projected(alt)
                if moved and moved['key']!=name:continue
                if not moved and (any(w['key']==name for w in gen) or counts[name]<3):continue
                result.append(event('role exchange within record',label,other,key=name,other=alt['key'],axis='B',
                    src_cells=[label['box'],alt['box']],gen_cells=[other['box']]+([moved['box']] if moved else []),
                    owner_edges=[dict(src_name=ref(a),gen_name=ref(b),src_value=ref(original),gen_value=ref(value),
                                      src_attribute=ref(label),gen_attribute=ref(other))],
                    evidence='another repeated role appears next to an unchanged value of the same person'))
                break
    return result,notes

def parallel_groups(ws):
    """Read sibling before/after roles without assuming an order or fixed column."""
    groups=[]
    for w in ws:
        k=w['key']
        if len(k)>10:continue
        if len(k)>=3 and k[-1] in ('전','후'):
            groups.append((k[:-1],k[-1],w))
        elif k in ('전','후'):
            prefix=[t for t in ws if t['page']==w['page'] and 0<=w['box'][0]-t['box'][2]<size(w['box'])[1]
                    and abs(center(w['box'])[1]-center(t['box'])[1])<size(w['box'])[1]*.45
                    and re.fullmatch('[가-힣]{2,7}',t['key'])]
            if len(prefix)==1:groups.append((prefix[0]['key'],k,join(prefix+[w])))
    out=defaultdict(list)
    for (base,one,a),(other,two,b) in combinations(groups,2):
        h=size(a['box'])[1]
        if base!=other or one==two or a['page']!=b['page']:continue
        if abs(center(a['box'])[1]-center(b['box'])[1])>h:continue
        width=abs(a['box'][0]-b['box'][0])
        if width<6*h:continue
        records={}
        for role,n in [(one,a),(two,b)]:
            x,y=n['box'][:2]
            options=[w for w in ws if w['page']==n['page'] and n['box'][2]<=center(w['box'])[0]<x+width-h*.75
                     and abs(center(w['box'])[1]-center(n['box'])[1])<=h*2.3]
            if not options:break
            first=min(options,key=lambda w:w['box'][0])
            line=[w for w in options if abs(center(w['box'])[1]-center(first['box'])[1])<h*.6]
            value=join(sorted(line,key=lambda w:w['box'][0]))
            if len(value['key'])<6 or len(line)<2:break
            records[role]=dict(name=n,role=n,value=value,direction='right')
        if len(records)==2:out[base].append(records)
    return out

def parallel_changes(ws,wt):
    groups,others=parallel_groups(ws),parallel_groups(wt)
    found=[]
    traces=[]
    for base,items in groups.items():
        if len(items)!=1 or len(others.get(base,[]))!=1:continue
        a,b=items[0],others[base][0]
        roles=sorted(a)
        def score(i,j):
            return similarity(a[roles[i]]['value']['key'],b[roles[j]]['value']['key'])
        cross=min(score(0,1),score(1,0))
        direct=max(score(0,0),score(1,1))
        trace=dict(role=base,exchange=round(cross,3),same_role=round(direct,3),decision='review')
        traces.append(trace)
        if min(score(0,0),score(1,1))>.86 and cross<.65:
            trace['decision']='preserved'
            trace['preserved_areas']=[ref(r[k]) for r in a.values() for k in ('name','value')]
        if cross<.86 or cross-direct<.34:continue
        trace['decision']='loss'
        links=[]
        for i in range(2):
            left,right=a[roles[i]],b[roles[1-i]]
            links.append({side+'_'+k:ref(row[k]) for side,row in [('src',left),('gen',right)] for k in ['name','value']})
        found.append(event('opposed roles exchanged',links[0]['src_value'],links[0]['gen_value'],axis='B',
                   key=base,owner_edges=links,evidence='both distinct values survive under opposite temporal roles'))
    return found,traces
