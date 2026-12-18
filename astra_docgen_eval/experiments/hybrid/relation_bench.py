"""Validation of the subcell relation pass against frozen snapshots."""
from experiments.hybrid.bench_hybrid import base,corpus,D,source,hit
from astra_eval.m1.relation_graph import offsets,residuals,stitched,pairs
from astra_eval.m1.proposals import anchors
from pathlib import Path
from PIL import Image
import json,numpy as np
root=base/'relations'

def probe():
    truth={t['id']:t for t in json.loads((D/'ground_truth/v3_v7.json').read_text())['cases']}
    out={}
    for e in sorted(json.loads((root/'ids.json').read_text())):
        f=next(Path('results/transfer').glob('v3*/'+e+'.json'))
        j=json.loads(f.read_text())
        m=json.loads(f.with_name(e+'.m1.json').read_text())
        for s in ('src','gen'):
            for p,fn in zip(j[s],source(s,e)):p['_gray']=np.asarray(Image.open(fn).convert('L'))
        _,_,o=anchors(m)
        z=[]
        for p in j['src']:
            for k,x,y in offsets(p,j['gen'],o[p['page']]):
                g=j['gen'][k-1]
                runs=list(stitched(residuals(p,g,x,y),p,g,x,y))
                z.extend(runs)
                for r,b,ev in pairs(runs,p,g):
                    print(e, r['key'][:6],b['key'][:6],*ev.values())
        out[e]=z
        if e in ['P0077','P0005','P0025','P0031','P0080']:print(e,len(z),' '.join(str((a['key'][:7],a['now'][:7],*a['ink'],a['src']['box'][0:2],a['gen']['page'])) for a in z if hit(dict(a,axis='B'),truth[e],j))[:185])
    (root/'probe.json').write_text(json.dumps(out,ensure_ascii=False))


def run():
    from astra_eval.m1.refinement import prepare
    old={r['eid']:r for r in map(json.loads,(base/'offline/audit.jsonl').read_text().splitlines())}
    ids=json.loads((root/'ids.json').read_text())
    with (root/'audit.jsonl').open('w',encoding='utf8') as f:
        for group,e,d,m,t in corpus():
            local,qs=prepare(d['src'],d['gen'],m)
            assert local['A']['defects']==0 if old[e]['local'][0]!='down' else local['A']['defects']>0
            b=local['B']
            events=[c for c in b['events'] if c.get('proven')]
            def at(c):
                if 'src_cells' not in c:return hit(c,t,d)
                return any(hit(dict(c,src=dict(c['src'],box=rect)),t,d) for rect in c['src_cells'])
            rec=dict(eid=e,target=e in ids,expected=t['expected'][:2],prior=old[e]['local'],
                     previous_route=old[e]['routed'],previous_hit=old[e]['located'],
                     found=bool(b['defects']),proof=[(c['reason'],c['key'],at(c)) for c in events],
                     hit=any(at(c) for c in events+qs if c['axis']=='B'),
                     A_hit=any(at(c) for c in qs if c['axis']=='A'),route=''.join(c['axis'] for c in qs),
                     questions=[(c['reason'],c['key']) for c in qs])
            print(json.dumps(rec,ensure_ascii=False),file=f,flush=True)
if __name__=='__main__':run()

def verify_combined(out=Path('results/work/relations19')):
    """Both ends must cover at least one annotated centre of the same change."""
    from astra_eval.core.vision import inside
    truth={r['id']:r for r in json.loads((D/'ground_truth/v3_v7.json').read_text())['cases']}
    rows=list(map(json.loads,(out/'m1/inputs.jsonl').read_text().splitlines()))
    records=[]
    for row in rows:
        e=row['pair_id']
        m=json.loads((out/'m1'/e/'m1.json').read_text())
        qs=m['B']['events']+[q for q in m['verification']['questions'] if q['axis']=='B']
        def covers(c,q,s):
            for n,x,y,w,h in c[s]:
                if not q[s] or q[s]['page']!=n:continue
                with Image.open(row[s][n-1]) as im:
                    pt=((x+w/2)*im.width/1120,(y+h/2)*im.height/1584)
                if any(inside(pt,b) for b in q.get(s+'_cells',[q[s]['box']])):return True
            return False
        pairs=[(q,c) for q in qs for c in truth[e]['changes'] if '1' in c['keys'] and covers(c,q,'src')]
        records.append(dict(eid=e,src_hit=bool(pairs),both_hit=any(covers(c,q,'gen') for q,c in pairs),
                            down=bool(m['B']['defects'])))
    (root/'fresh.json').write_text(json.dumps(records,indent=2))
    print({k:sum(r[k] for r in records) for k in ('src_hit','both_hit','down')})
