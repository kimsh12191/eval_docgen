"""Shared evidence schema and per-axis scoring."""

def event(reason,x=None,y=None,**detail):
    def ref(t):
        return dict(page=t['page'],box=t['box'],id=t['id']) if t else None
    return dict(reason=reason,src=ref(x),gen=ref(y),**detail)

def part(events,review,observed):
    n=sum(t.get('count',1) for t in events)
    return dict(defects=n,score=round(7/(7+3*n),6) if observed or n else None,
                observed=observed,events=events,review=review,
                status='review' if review else ('measured' if n or observed else 'unobserved'))

def metric(a,b):
    n=a['defects']+b['defects']
    status='review' if 'review' in (a['status'],b['status']) else 'measured'
    if a['score']==b['score']==None:status='unobserved'
    elif None in (a['score'],b['score']):status='partial' if status=='measured' else status
    return dict(score=None if status=='unobserved' else round(7/(7+3*n),6),
                status=status,defects=n,A=a,B=b)
