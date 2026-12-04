"""Separate exact DOM response, repeated-read noise, and cross-read signal."""
import hashlib,itertools,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
REPO=ROOT.parents[4]
sys.path.insert(0,str(REPO/'skills/docgen-m2-local/scripts'))
from m4_geometry import score_bundle
def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def dump(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(d,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def oracle(path,tid):
    t=next(t for t in load(path)['tables'] if t['id']==tid)
    return {'complete':True,'unknown_ids':[],'tables':[{'id':'target','grid':t['slots'],'x_edges':t['x_edges'],'y_edges':t['y_edges']}]}
def adapt(raw):
    tables=raw.get('tables',[]);unknown=raw.get('unknown_ids',[])
    if len(tables)==1 and not unknown:
        t=dict(tables[0]);t['id']='target'
        return {'complete':raw.get('complete',False),'unknown_ids':[],'tables':[t]}
    return {'complete':False,'unknown_ids':['target'],'tables':[]}
def compare(a,b):
    try:
        r=score_bundle(a,b)
        return {'topology':r['topology']['score'],'geometry':r['geometry']['score'],'status':r['status']}
    except (ValueError,KeyError,TypeError) as e:return {'topology':None,'geometry':None,'status':'invalid','error':str(e)}
def stats(values):
    values=[v for v in values if v is not None]
    return {'n':len(values),'min':min(values) if values else None,'max':max(values) if values else None,'mean':sum(values)/len(values) if values else None}

def main():
    manifest=load(ROOT/'manifest.json');oro=[]
    for rec in manifest['records']:
        r=compare(oracle(ROOT/rec['source_oracle'],rec['target']),oracle(ROOT/rec['candidate_oracle'],rec['target']))
        oro.append({**rec,'oracle':r})
    dump(ROOT/'results/oracle_rows.json',oro)
    if '--oracle-only' in sys.argv:
        print(json.dumps([{'id':r['id'],'topology':r['oracle']['topology'],'geometry':r['oracle']['geometry'],'shape':r['candidate_grid_shape']} for r in oro],ensure_ascii=False,indent=2));return
    plan=load(ROOT/'reader_jobs/plan.json');lookup={};missing=[]
    for j in plan['jobs']:
        for key,bid in zip(j['documents'],j['blind_ids']):
            p=ROOT/'reads/independent'/j['job_id']/(bid+'.json')
            if not p.exists():missing.append(str(p.relative_to(ROOT)))
            else:lookup[key,j['replicate']]=(bid,p)
    if missing:dump(ROOT/'results/pending.json',{'missing':missing});print('pending',len(missing),'of',plan['planned_reads']);return
    files=[{'path':str(p.relative_to(ROOT)),'sha256':sha(p)} for bid,p in sorted(lookup.values(),key=lambda x:str(x[1]))]
    freeze=ROOT/'reads/raw_freeze.json'
    if freeze.exists():
        if load(freeze)['files']!=files:raise RuntimeError('Raw changed after freeze')
    else:dump(freeze,{'files':files,'adapter_sha256':sha(__file__),'stage':'before_first_repeated_read_score'})
    observed={key:adapt(load(path)) for key,(bid,path) in lookup.items()}
    baseline_noise={};noise_rows=[]
    for form in sorted({r['document'] for r in oro}):
        key=form+'__C0';pairs=[]
        for i,j in itertools.combinations((1,2,3),2):
            r=compare(observed[key,i],observed[key,j]);pairs.append({'replicates':[i,j],**r})
        baseline_noise[form]={m:stats([1-r[m] if r[m] is not None else None for r in pairs]) for m in ('topology','geometry')}
        noise_rows.append({'document':form,'pairs':pairs,'loss_stats':baseline_noise[form]})
    results=[];extraction=[]
    for rec in oro:
        key=rec['id'];base=rec['document']+'__C0';cross=[]
        for i in (1,2,3):
            for j in (1,2):cross.append({'baseline_rep':i,'candidate_rep':j,**compare(observed[base,i],observed[key,j])})
        repeated=compare(observed[key,1],observed[key,2])
        assays={}
        for met in ('topology','geometry'):
            scores=stats([r[met] for r in cross]);signal=stats([1-r[met] if r[met] is not None else None for r in cross])
            baseline_max=baseline_noise[rec['document']][met]['max'];candidate_noise=1-repeated[met] if repeated[met] is not None else None
            bound=max(baseline_max,candidate_noise) if baseline_max is not None and candidate_noise is not None else None
            separate=signal['min']>bound+1e-9 if signal['min'] is not None and bound is not None and scores['n']==6 else None
            assays[met]={'scores':scores,'signal_loss':signal,'baseline_noise_max_loss':baseline_max,
              'candidate_repeat_loss':candidate_noise,'observed_noise_bound':bound,'separated_conservatively':separate,
              'oracle_loss':1-rec['oracle'][met] if rec['oracle'][met] is not None else None,
              'mean_vs_oracle_abs_error':abs(scores['mean']-rec['oracle'][met]) if scores['mean'] is not None and rec['oracle'][met] is not None else None}
        for rep in (1,2):
            extraction.append({'id':key,'replicate':rep,**compare(oracle(ROOT/rec['candidate_oracle'],rec['target']),observed[key,rep])})
        results.append({**rec,'cross_reads':cross,'candidate_repeat':repeated,'assays':assays})
    grouped={}
    for r in results:grouped.setdefault((r['document'],r['operation']),[]).append(r)
    ladders=[]
    for (form,op),items in sorted(grouped.items()):
        items.sort(key=lambda r:r['severity_k'])
        row={'document':form,'operation':op,'levels':[r['severity_k'] for r in items]}
        for met in ('topology','geometry'):
            vals=[r['oracle'][met] for r in items];means=[r['assays'][met]['scores']['mean'] for r in items]
            row[met]={'oracle_scores':vals,'oracle_nonincreasing':all(b<=a+1e-9 for a,b in zip(vals,vals[1:])),
              'image_means':means,'image_nonincreasing':all(a is not None and b is not None and b<=a+1e-9 for a,b in zip(means,means[1:]))}
        ladders.append(row)
    summary={'scope':'actual same-table merge/split ladders and fresh-context repeated M2 reads',
       'variants':len(results),'raw_reads':plan['planned_reads'],'baseline_repeats':3,'candidate_repeats':2,
       'baseline_noise':noise_rows,'rows':results,'ladders':ladders,'extraction_vs_truth':extraction,
       'separation_rule':'minimum cross-read loss > max(observed baseline repeat loss, candidate repeat loss); all 6 cross comparisons must be available',
       'limitations':['small repeated-read sample, no calibrated acceptance threshold or population CI',
                      'same model family only','no new M3 independent performance test',
                      'selection of edited cells is deterministic, not representative random sampling',
                      'new intermediate split boundaries can refine the global atomic lattice; reported explicitly']}
    dump(ROOT/'results/summary.json',summary);dump(ROOT/'results/pending.json',{'missing':[],'status':'complete'})
    print(json.dumps({'variants':len(results),'raw_reads':plan['planned_reads'],'baseline_noise':baseline_noise,
        'separated':{m:sum(r['assays'][m]['separated_conservatively'] is True for r in results) for m in ('topology','geometry')},
        'oracle_ladder_violations':[r for r in ladders if not all(r[m]['oracle_nonincreasing'] for m in ('topology','geometry'))]},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
