"""OCR tokens and spatial joins."""
from astra_eval.core.vision import center, clean

def order(n):
    return (n['page'],center(n['box'])[1],n['box'][0])

def words(pages):
    return sorted([dict(w,page=p['page'],id=f"{p['page']}/w{i}",key=clean(w['text']))
                   for p in pages for i,w in enumerate(p['words']) if clean(w['text'])],key=order)

def join(nodes):
    return dict(nodes[0],box=[f(v) for f,v in zip((min,min,max,max),zip(*(n['box'] for n in nodes)))],
                key=''.join(n['key'] for n in nodes))

def same_line(n,all_words):
    x,y,u,v=n['box']
    return sorted((w for w in all_words if w['page']==n['page'] and w['box'][0]>=u-1
                   and abs(center(w['box'])[1]-(y+v)/2)<.55*(v-y)),key=lambda n:n['box'][0])

def ref(word):
    return {k:word[k] for k in ('page','id','box')}
