"""Experimental M6: typed page occupancy IoU; no region identity or cell reading."""
import argparse
import json
import math
from pathlib import Path

KINDS = ('heading', 'table', 'text', 'graphic')


def validate(doc):
    if not isinstance(doc, dict) or type(doc.get('complete')) is not bool:
        raise ValueError('complete must be a boolean')
    pages = doc.get('pages')
    if not isinstance(pages, list) or not pages or len(pages) > 100:
        raise ValueError('pages must be a nonempty ordered list (max 100)')
    for p in pages:
        if not isinstance(p, dict) or not isinstance(p.get('regions'), list) or len(p['regions']) > 200:
            raise ValueError('invalid page region inventory (max 200)')
        for r in p['regions']:
            if r.get('type') not in KINDS:
                raise ValueError('unknown region type')
            b = r.get('bbox')
            if not isinstance(b, list) or len(b) != 4 or any(type(v) not in (int, float) or not math.isfinite(v) or not 0 <= v <= 100 for v in b):
                raise ValueError('bbox must contain four finite coordinates in [0,100]')
            if not (b[0] < b[2] and b[1] < b[3]):
                raise ValueError('degenerate bbox')
    return doc


def union_length(intervals):
    total = 0.0
    end = None
    for lo, hi in sorted(intervals):
        if end is None or lo > end:
            total += hi - lo
            end = hi
        elif hi > end:
            total += hi - end
            end = hi
    return total


def area(rects):
    xs = sorted({v for x1, y1, x2, y2 in rects for v in (x1, x2)})
    return sum((hi-lo)*union_length([(y1,y2) for x1,y1,x2,y2 in rects if x1 < hi and x2 > lo]) for lo,hi in zip(xs,xs[1:]))


def compare_page(a, b):
    types = {}
    for k in KINDS:
        ar = [r['bbox'] for r in a['regions'] if r['type'] == k]
        br = [r['bbox'] for r in b['regions'] if r['type'] == k]
        aa, ba, u = area(ar), area(br), area(ar+br)
        i = max(0.0, min(u, aa+ba-u))
        types[k] = {'reference_area':aa, 'candidate_area':ba, 'intersection':i, 'union':u, 'score':i/u if u else None}
    i = sum(t['intersection'] for t in types.values())
    u = sum(t['union'] for t in types.values())
    return {'score':i/u if u else 1.0, 'types':types, 'blank_pair':not u}


def compare_documents(reference, candidate):
    a,b=validate(reference),validate(candidate)
    ap,bp=a['pages'],b['pages']
    n=max(len(ap),len(bp)); pages=[]
    for j in range(n):
        if j>=len(ap) or j>=len(bp):
            pages.append({'page':j+1,'status':'missing_page' if j>=len(bp) else 'extra_page','score':0.0})
        else:
            pages.append({'page':j+1,'status':'compared',**compare_page(ap[j],bp[j])})
    closed=a['complete'] and b['complete']
    blank=all(not p['regions'] for p in ap+bp)
    observed=sum(p['score'] for p in pages)/n
    return {'metric':'M6_typed_layout_iou_v1','validated':False,'status':'partial' if not closed else 'not_applicable' if blank else 'compared','score':observed if closed and not blank else None,'observed_scope_score':observed if not blank else None,'reference_pages':len(ap),'candidate_pages':len(bp),'pages':pages,'note':'Area-weighted typed IoU per page, equal page weights; no internal cells, semantic identity, aspect-ratio or render-quality guarantee.'}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--reference',required=True);p.add_argument('--candidate',required=True);p.add_argument('--output',required=True);a=p.parse_args()
    load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
    r=compare_documents(load(a.reference),load(a.candidate));out=Path(a.output);out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(r,indent=2,allow_nan=False)+'\n',encoding='utf-8');print(r['score'])

if __name__=='__main__':main()
