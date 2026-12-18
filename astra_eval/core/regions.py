"""Region grouping and geometric evidence for M2 and M3."""
import hashlib
from astra_eval.core.vision import crop, enclosing, size

def regions(pages):
    result=[]
    for p in pages:
        h,w=p['shape']
        group=[]
        def flush():
            if not group:return
            if len(group)==1:
                result.append(group[0])
                return
            b=enclosing([r['box'] for r in group])
            r=group[0].copy()
            r.update(box=b,labels=[a for g in group for a in g['labels']],
                     text=' '.join(g['text'] for g in group),kv=True,
                     digest=hashlib.sha256(crop(p['_gray'],b).tobytes()).hexdigest())
            for k in ('_tokens','_gram'):r[k]=set.union(*(g[k] for g in group))
            result.append(r)
        for r in p['blocks']:
            x,y,u,v=r['box']
            if r['cells']:
                flush()
                group=[]
                result.append(r)
                continue
            if group:
                base=group[0]['box']
                gap=y-max(z['box'][3] for z in group)
                # Only merge below a wide section band, never across a grid.
                if size(base)[0]<.60*w or gap>.046*h or (u-x>.69*w and gap>.01*h) or x<base[0]-.02*w:
                    flush()
                    group=[]
            group.append(r)
        flush()
    return result

def overlap(a,b):
    return min(a[2],b[2])>max(a[0],b[0]) and min(a[3],b[3])>max(a[1],b[1])

def empty(r,pages):
    if r['page']>len(pages):return False
    p=pages[r['page']-1]
    if p['shape']!=r['shape']:return False
    area=crop(p['_gray'],r['box'])
    return area.std()<6 and area.mean()>230 and crop(r['_gray'],r['box']).std()>12
