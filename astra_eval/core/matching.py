"""Geometry utilities and one-to-one matching with dummy assignments."""
import numpy as np
from scipy.optimize import linear_sum_assignment
from difflib import SequenceMatcher
from astra_eval.core.vision import clean, size, center

def assign(a,b,weight,minimum):
    if not a or not b: return [],a,b
    mat=np.array([[weight(x,y) for y in b] for x in a])
    rows,cols=linear_sum_assignment(np.maximum(mat-minimum,0),maximize=True)
    good=[(int(i),int(j)) for i,j in zip(rows,cols) if mat[i,j]>minimum]
    return ([(a[i],b[j],round(float(mat[i,j]),4)) for i,j in good],
            [x for i,x in enumerate(a) if i not in {p for p,q in good}],
            [y for j,y in enumerate(b) if j not in {q for p,q in good}])

def similarity(x,y):
    """Text similarity in [0,1]; exactly 1 for equal non-empty strings, 0 if either is empty."""
    if not x or not y:return 0
    if x==y:return 1
    return SequenceMatcher(None,x,y,autojunk=False).ratio()

def sequence_ratio(x,y):
    """Plain SequenceMatcher ratio (always a float), 0 if either string is empty."""
    if not x or not y:return 0
    return SequenceMatcher(None,x,y,autojunk=False).ratio()

def ratio(x,y):
    return min(x,y)/max(1e-6,x,y)

def norm(r):
    h,w=r['shape']
    a,b,c,d=r['box']
    return (a/w,b/h+r['page']-1,c/w,d/h+r['page']-1)

def distance(a,b):
    return max(abs(x-y) for x,y in zip(a,b))

def annotate(pages):
    for p in pages:
        for r in p['blocks']:
            r['shape']=p['shape']
            r['_gray']=p['_gray']
            r['text']=' '.join(clean(a['text']) for a in r['labels'])
            r['_tokens']=set(r['text'].split())
            r['_gram']={r['text'][i:i+2] for i in range(len(r['text'])-1)}

def affinity(a,b,global_mode):
    if a['digest']==b['digest']:return 1.5-.01*distance(center(norm(a)),center(norm(b)))
    def dice(x,y):return 2*len(x&y)/max(1,len(x)+len(y))
    text=max(dice(a['_tokens'],b['_tokens']),dice(a['_gram'],b['_gram']))
    ax,ay,bx,by=norm(a)
    cx,cy,dx,dy=norm(b)
    shape=ratio(bx-ax,dx-cx)*ratio(by-ay,dy-cy)
    grid=ratio(len(a['cells']),len(b['cells'])) if a['cells'] or b['cells'] else 1
    location=max(0,1-3*distance(center(norm(a)),center(norm(b))))
    if global_mode:
        return .58*text+.18*shape+.10*grid+.14*location
    return .50*text+.21*shape+.23*grid+.06*location
