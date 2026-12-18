"""Shared evidence schema and per-axis scoring.

score      counts confirmed defects only, so with open review items it is the best case.
score_low  also counts every open review item as a defect: the worst case. Review items
           without a location, or that only report a skipped check, are gaps in the
           measurement rather than possible defects and are left out of score_low.
"""

# Review reasons that report missing measurement, not a possible defect.
GAPS=frozenset({'verification budget','insufficient field observations','no reliable relation evidence'})

def event(reason,x=None,y=None,**detail):
    def ref(t):
        return dict(page=t['page'],box=t['box'],id=t['id']) if t else None
    return dict(reason=reason,src=ref(x),gen=ref(y),**detail)

def possible_defects(review):
    """How many defects the review items would add if all were confirmed."""
    return sum(t.get('loss_count',1) for t in review if isinstance(t,dict)
               and t.get('reason') not in GAPS and (t.get('src') or t.get('gen')))

def score(n):
    return round(7/(7+3*n),6)

def part(events,review,observed):
    n=sum(t.get('count',1) for t in events)
    measured=bool(observed or n)
    return dict(defects=n,score=score(n) if measured else None,
                open=possible_defects(review),score_low=score(n+possible_defects(review)) if measured else None,
                observed=observed,events=events,review=review,
                status='review' if review else ('measured' if n or observed else 'unobserved'))

def metric(a,b):
    n=a['defects']+b['defects']
    status='review' if 'review' in (a['status'],b['status']) else 'measured'
    if a['score']==b['score']==None:status='unobserved'
    elif None in (a['score'],b['score']):status='partial' if status=='measured' else status
    open_=a['open']+b['open']
    return dict(score=None if status=='unobserved' else score(n),
                score_low=None if status=='unobserved' else score(n+open_),
                status=status,defects=n,open=open_,A=a,B=b)

def settle(m,answers):
    """Apply model answers to review items of one metric.

    answers maps id(review item) to {'decision': loss|keep|unknown, 'evidence': ...}.
    loss makes the item a defect (its loss_count, default 1), keep clears it, unknown keeps it
    open with the model's note. Items without an answer stay as they were.
    """
    parts={}
    for ax in 'AB':
        p=m[ax]
        events,review,cleared=list(p['events']),[],list(p.get('cleared',[]))
        for r in p['review']:
            answer=answers.get(id(r))
            if not answer:
                review.append(r)
                continue
            note=dict(r,decision=answer['decision'],evidence=answer.get('evidence',''),source='model')
            if answer['decision']=='loss':events.append(dict(note,count=r.get('loss_count',1)))
            elif answer['decision']=='keep':cleared.append(note)
            else:review.append(note)
        parts[ax]=dict(part(events,review,p['observed']),cleared=cleared)
    return {**m,**metric(parts['A'],parts['B'])}
