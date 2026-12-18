"""Reconstruct the scope of column headers."""
from collections import Counter
from astra_eval.core.scoring import event
from astra_eval.core.vision import center, clean, inside, size
from .nodes import ref

def table_rows(pages):
    """Make repeated record nodes and connect them only across continuous rails."""
    for p in pages:
        rows=[]
        cells=sorted((b for r in p['blocks'] for b in r['cells']),key=lambda b:b[1])
        for b in cells:
            if not rows or b[1]-rows[-1][0][1]>4:rows.append([])
            rows[-1].append(b)
        for cells in rows:
            if len(cells)<3:continue
            cells.sort()
            y=min(c[1] for c in cells)
            v=sorted(c[3] for c in cells)[len(cells)//2]
            x,u=cells[0][0],max(c[2] for c in cells)
            if v-y<9 or u-x<p['shape'][1]*.28:continue
            box=[x,y,u,v]
            ws=[w for w in p['words'] if inside(center(w['box']),box)]
            tokens=[clean(w['text']) for w in sorted(ws,key=lambda t:t['box'][0])]
            data=any(sum(c.isdigit() for c in t)>=3 for t in tokens)
            yield dict(page=p['page'],id=f"{p['page']}/row{y}",box=box,cols=cells,values=tokens,
                       data=data and len(tokens)>=3,header=not data and sum(t.isalpha() for t in tokens)>=2)

def rails(a,b):
    return [z for z in a['cols'] if any(abs(z[0]-t[0])<=5 and abs(z[2]-t[2])<=5 for t in b['cols'])]

def compatible(a,b):
    a1=[t for t in a['values'] if len(t)>1]
    b1=[t for t in b['values'] if len(t)>1]
    common=Counter(a1)&Counter(b1)
    return sum(common.values())>=2 and any(any(c.isdigit() for c in t) for t in common)

def headless(src,gen):
    """Look for an entire uninterrupted data cohort cut off from its column
    labels. A single moved row or a gap without matching records is insufficient."""
    old=list(table_rows(src))
    if sum(v['data'] for v in old)<4:return [],[]
    new=list(table_rows(gen))
    for j in range(2,len(new)-1):
        run=new[j-2:j+2]
        if not all(z['data'] for z in run):continue
        a,b=run[1:3]
        gap=b['box'][1]-a['box'][3]
        h=size(a['box'])[1]
        separate=b['page']!=a['page']
        if not separate and not max(8,h*.22)<gap<h*2.5:continue
        aligned=rails(a,b)
        if len(aligned)<3 or len(rails(b,run[3]))<3:continue
        # Reject repeated headings, intervening text, and connected column rules.
        p=gen[b['page']-1]
        top=a['box'][3]+2 if not separate else max(0,b['box'][1]-3*h)
        bottom=b['box'][1]-2
        x,u=b['box'][0],b['box'][2]
        if any(inside(center(w['box']),[x,top,u,bottom]) for w in p['words']):continue
        if not separate:
            if bottom<=top:continue
            mask=p['_gray'][int(top):bottom]
            if any((mask[:,max(0,z[0]-5):z[0]+2]<190).mean(axis=0).max()>.8 for z in aligned[1:]):continue
        for i in range(2,len(old)-1):
            block=old[i-2:i+2]
            if not all(t['data'] and compatible(t,q) for t,q in zip(block,run)):continue
            if not all(t['page']==block[0]['page'] for t in block):continue
            before,after=block[1:3]
            if abs(after['box'][1]-before['box'][3])>7 or len(rails(before,after))<3:continue
            heads=[z for z in old[:i-2] if z['header'] and z['page']==before['page']
                   and 0<block[0]['box'][1]-z['box'][1]<h*5 and len(rails(z,block[0]))>=2]
            if not heads:continue
            head=heads[-1]
            if not any(z['header'] and z['page']==a['page'] and 0<run[0]['box'][1]-z['box'][1]<h*5
                       and len(set(z['values'])&set(head['values']))>=2 for z in new[:j-2]):continue
            # Restrict the finding to the first isolated group, not one per cell.
            return [event('detached record header',after,b,axis='B',key=' '.join(head['values'][:5]),
                          old_header=ref(head),src_cells=[z['box'] for z in block[2:]],
                          gen_cells=[z['box'] for z in run[2:]],columns=len(aligned),
                          evidence='four corresponding rows; a separated continuation has no repeated header')],[]
    return [],[]
