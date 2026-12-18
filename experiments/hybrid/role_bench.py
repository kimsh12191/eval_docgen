"""Image-level audits and controlled counterfactuals. Never imported for inference."""
from experiments.hybrid.audit_misses import tile
from PIL import Image,ImageDraw
from experiments.hybrid.bench_hybrid import base,corpus,D,hit
import json
from pathlib import Path
root=base/'roles'
def sheets():
    ids=(root/'ids.txt').read_text().splitlines()
    truth={t['id']:t for t in json.loads((D/'ground_truth/v3_v7.json').read_text())['cases']}
    changes=[(e,c) for e in ids for c in truth[e]['changes'] if '1' in c['keys']]
    for start in range(0,len(changes),16):
        sheet=Image.new('RGB',(1220,8*126),'white')
        for i,(e,c) in enumerate(changes[start:start+16]):
            x,y=610*(i%2),126*(i//2)
            for k,s in enumerate(('src','gen')):
                region=tile(e,s,c[s])
                region.thumbnail((302,110))
                sheet.paste(region,(x+k*304,y+15))
            ImageDraw.Draw(sheet).text((x+2,y),e,fill='black')
        sheet.save(root/f'sheet{start//16+1}.png')
    print(len(changes))


def more():
    import csv
    from experiments.bench import load
    for group in ['final201','final92']:
        folder=Path('results/transfer')/group
        with (folder/'audit.csv').open(encoding='utf-8-sig') as f:
            labels={}
            for r in csv.DictReader(f):
                labels.setdefault(r['eid'],{})[r['axis']]=r['truth']
        for e,lab in labels.items():
            if lab.get('B') not in ['keep','down']:continue
            yield group,e,load(e),json.loads((folder/(e+'.m1.json')).read_text(encoding='utf8')),dict(expected=[lab['A'],lab['B']])

def run():
    import time
    from itertools import chain
    from astra_eval.m1.refinement import prepare
    old={r['eid']:r for r in map(json.loads,(base/'relations/offline/audit.jsonl').read_text().splitlines())}
    ids=(root/'ids.txt').read_text().splitlines()
    with (root/'audit.jsonl').open('w',encoding='utf8') as f:
        for group,e,d,m,t in chain(corpus(),more()):
            src,gen=d['src'],d['gen']
            if e in old:
                initial=old[e]['local']
                before=bool(old[e]['routed'])
            else:
                local,q=prepare(src,gen,m,roles=False)
                initial=['?' if local[k]['score'] is None else 'down' if local[k]['defects'] else 'keep' for k in 'AB']
                before=bool(q)
            start=time.perf_counter()
            local,questions=prepare(src,gen,m,owners=False)
            sec=time.perf_counter()-start
            final=['?' if local[k]['score'] is None else 'down' if local[k]['defects'] else 'keep' for k in 'AB']
            assert initial[0]==final[0]
            proofs=[c for c in local['B']['events'] if 'binding' in c]
            def at(c):
                return any(hit(dict(c,src=dict(c['src'],box=b)),t,d)
                           for b in c['binding']['label_boxes'])
            trace=[dict(edge=c['binding']['edge'],decision=c['binding']['decision'],key=c['key'],
                        reason=c['binding']['reason'],located=at(c)) for c in local.get('role_checks',[])]
            row=dict(group=group,eid=e,target=e in ids,expected=t['expected'][1],old=initial[1],new=final[1],
                     before=before,after=bool(questions),seconds=round(sec,5),checks=trace,
                     proofs=proofs,located=any(at(c) for c in proofs))
            print(json.dumps(row,ensure_ascii=False),file=f,flush=True)
if __name__=='__main__':run()
