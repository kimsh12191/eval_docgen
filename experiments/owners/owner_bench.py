"""Fixed 100+300 pair evaluation. Annotations enter only after inference."""
from itertools import chain
from pathlib import Path
import json,time
from experiments.hybrid.role_bench import more
from experiments.hybrid.bench_hybrid import corpus,hit
from astra_eval.m1.refinement import prepare
from astra_eval.engine import public

root=Path('results/hybrid/owners')
def label(m,a='B'):
    return '?' if m[a]['score'] is None else 'down' if m[a]['defects'] else 'keep'

def run():
    root.mkdir(exist_ok=True,parents=True)
    old={d['eid']:d for d in map(json.loads,Path('results/hybrid/roles/audit.jsonl').read_text().splitlines())}
    ids=(root/'ids.txt').read_text().splitlines()
    with (root/'audit.jsonl').open('w',encoding='utf8') as f:
        for group,e,doc,m,t in chain(corpus(),more()):
            src,gen=doc['src'],doc['gen']
            prior=old[e]
            start=time.perf_counter()
            model,questions=prepare(src,gen,m)
            sec=time.perf_counter()-start
            previous,old_questions=prepare(src,gen,m,owners=False)
            assert label(previous)==prior['new'] and previous['A']==model['A'],e
            proofs=[ev for ev in model['B']['events'] if 'owner_edges' in ev or 'old_header' in ev]
            refs=[r for ev in proofs for edge in ev.get('owner_edges',[])
                  for k,r in edge.items() if k in ('src_value','src_attribute','src_name')]
            hits=[any(hit(dict(src=r,axis='B'),dict(changes=[c]),doc) for r in refs)
                  for c in t.get('changes',[]) if '1' in c['keys']]
            row=dict(eid=e,group=group,target=e in ids,expected=t['expected'][1],
                     old=label(previous),new=label(model),before=bool(old_questions),after=bool(questions),
                     questions=[len(old_questions),len(questions)],change_hits=hits,
                     elapsed=round(sec,5),proofs=proofs,records=model.get('record_checks',[]))
            print(json.dumps(public(row),ensure_ascii=False),file=f,flush=True)
    assert len(old)==400
    summarize()
def summarize():
    rows=list(map(json.loads,(root/'audit.jsonl').read_text().splitlines()))
    assert len(rows)==len(set(d['eid'] for d in rows))==400
    stats={}
    for name,prefix in [('v3','P'),('external','E')]:
        group=[d for d in rows if d['eid'].startswith(prefix)]
        result=dict(n=len(group),before=sum(d['before'] for d in group),after=sum(d['after'] for d in group))
        for label_ in ['down','keep']:
            subset=[d for d in group if d['expected']==label_]
            result[label_]=dict(n=len(subset),**{key:dict(down=sum(d[key]=='down' for d in subset),
                         unknown=sum(d[key]=='?' for d in subset)) for key in ('old','new')})
        stats[name]=result
    (root/'summary.json').write_text(json.dumps(stats,indent=2))
    print(stats)
if __name__=='__main__':run()
