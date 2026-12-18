"""Full v3 re-evaluation of all metrics from digest-verified OCR snapshots."""
import json
from experiments.hybrid.bench_hybrid import read_v3,base
from astra_eval.engine import evaluate,public
from astra_eval.m1.verification import apply

def run():
    from astra_eval.m1.refinement import prepare
    (base/'owners').mkdir(exist_ok=True,parents=True)
    prior=[]
    with (base/'owners/regression.jsonl').open('w',encoding='utf8') as f:
        for group,e,doc,old,t in read_v3():
            result=evaluate(doc['src'],doc['gen'])
            metrics=result['metrics']
            same=all(old[k]['defects']==metrics['M1'][k]['defects'] for k in 'AB')
            def structures():
                return json.dumps(public([metrics['M2'],metrics['M3']]),sort_keys=True)
            before=structures()
            previous,qs=prepare(doc['src'],doc['gen'],metrics['M1'],owners=False)
            prior.append(dict(eid=e,baseline_match=same,structural_match=before==structures(),
                              planned=bool(qs),defects=[previous[k]['defects'] for k in 'AB']))
            assert prior[-1]['structural_match']
            apply(result)
            line=dict(eid=e,baseline_match=same,structural_match=before==structures(),
                      planned=bool(metrics['M1']['verification']['questions']),
                      defects=[metrics['M1'][k]['defects'] for k in 'AB'])
            print(json.dumps(line),file=f,flush=True)
            assert same and line['structural_match'],e

    (base/'owners/prior_regression.jsonl').write_text(''.join(json.dumps(row)+'\n' for row in prior),encoding='utf8')

if __name__=='__main__':run()
