"""Frozen-input old/new development comparison. No raw correction or image regeneration."""
import hashlib,itertools,json,sys
from copy import deepcopy
from pathlib import Path
R=Path(__file__).resolve().parents[1];OLD=R.parent;S=OLD/'m2_sensitivity';REPO=OLD.parents[3]
sys.path[:0]=[str(REPO/'skills/docgen-m2-local/scripts'),str(REPO/'skills/docgen-m3-global/scripts'),str(OLD/'scripts')]
from m2_physical import score_bundle as physical
from m3_identity import compare_documents as anchored
from m6_layout import compare_documents as occupancy
from evaluate_dom_oracle import local,table_scope
def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def dump(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(d,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def stats(v):
    v=[x for x in v if x is not None]
    return {'n':len(v),'min':min(v) if v else None,'max':max(v) if v else None,'mean':sum(v)/len(v) if v else None}
def compare(a,b):
    try:return physical(a,b)
    except (ValueError,KeyError,TypeError) as e:return {'status':'invalid','structure_score':None,'geometry_score':None,'tables':{},'error':str(e)}
def oracle(p,tid):
    t=next(t for t in load(p)['tables'] if t['id']==tid)
    return {'complete':True,'unknown_ids':[],'tables':[{'id':'target','grid':t['slots'],'x_edges':t['x_edges'],'y_edges':t['y_edges']}]}
def adapt(d):
    d=deepcopy(d)
    if len(d.get('tables',[]))==1 and not d.get('unknown_ids'):
        d['tables'][0]['id']='target';return d
    return {'complete':False,'unknown_ids':['target'],'tables':[]}
def table_result(result):return next(iter(result.get('tables',{}).values()),{})
def freeze():
    files=[REPO/'skills/docgen-m2-local/scripts/m2_physical.py',REPO/'skills/docgen-m3-global/scripts/m3_identity.py',R/'PLAN.md',R/'READER.md']
    record={'files':[{'path':p.relative_to(REPO).as_posix(),'sha256':sha(p)} for p in files]}
    p=R/'calculator_freeze.json'
    if p.exists() and load(p)!=record:raise RuntimeError('Calculator changed after scoring freeze; version experiment instead')
    if not p.exists():dump(p,record)
    # Verify both historical independent raw boundaries rather than modifying them.
    for root,name in ((S,'raw_freeze.json'),(OLD,'raw_freeze_v3.json')):
        for item in load(root/'reads'/name)['files']:
            if sha(root/item['path'])!=item['sha256']:raise RuntimeError('Historical raw changed: '+item['path'])
def sensitivity():
    prev=load(S/'results/summary.json');plan=load(S/'reader_jobs/plan.json');reads={}
    for job in plan['jobs']:
        for key,bid in zip(job['documents'],job['blind_ids']):reads[key,job['replicate']]=adapt(load(S/'reads/independent'/job['job_id']/(bid+'.json')))
    noise={};noise_rows=[]
    for form in sorted({x['document'] for x in prev['rows']}):
        pairs=[compare(reads[form+'__C0',i],reads[form+'__C0',j]) for i,j in itertools.combinations((1,2,3),2)]
        noise[form]={m:stats([1-x[m] if x[m] is not None else None for x in pairs]) for m in ('structure_score','geometry_score')}
        noise_rows.append({'document':form,'pairs':pairs,'loss_stats':noise[form]})
    rows=[]
    for old in prev['rows']:
        exact=compare(oracle(S/old['source_oracle'],old['target']),oracle(S/old['candidate_oracle'],old['target']))
        key=old['id'];base=old['document']+'__C0'
        cross=[compare(reads[base,i],reads[key,j]) for i in (1,2,3) for j in (1,2)]
        repeated=compare(reads[key,1],reads[key,2]);assays={}
        for metric in ('structure_score','geometry_score'):
            values=stats([x[metric] for x in cross]);loss=stats([1-x[metric] if x[metric] is not None else None for x in cross])
            bn=noise[old['document']][metric]['max'];cn=1-repeated[metric] if repeated[metric] is not None else None
            bound=max(bn,cn) if bn is not None and cn is not None else None
            assays[metric]={'scores':values,'loss':loss,'baseline_repeat_loss_max':bn,'candidate_repeat_loss':cn,
                'separated':loss['min']>bound+1e-9 if loss['n']==6 and bound is not None else None}
        rows.append({'id':key,'document':old['document'],'operation':old['operation'],'severity_k':old['severity_k'],
          'source_image':old['source_table_png'],'candidate_image':old['candidate_table_png'],
          'old_oracle':old['oracle'],'old_assays':old['assays'],'new_oracle':exact,'new_cross':cross,'new_repeat':repeated,'assays':assays,
          'new_extraction_vs_truth':[compare(oracle(S/old['candidate_oracle'],old['target']),reads[key,j]) for j in (1,2)],
          'truth_affected_source_cells':old['touched_source_physical_cell_count'],
          'truth_affected_candidate_cells':old['touched_result_physical_cell_count']})
    summary={'rows':rows,'baseline_noise':noise_rows,'variants':len(rows),'raw_reads':59,
      'limitations':['Development sample used to motivate metric; not held-out validation','Geometry is conditional; structural signal separation is not expected from new geometry',
       'Significant-overlap correspondence is geometry-dependent when partitions differ','Observed repeat bounds are not calibrated thresholds']}
    dump(R/'results/m2_sensitivity.json',summary)
    print('M2 sensitivity:',len(rows),'conditions; structure separated',sum(x['assays']['structure_score']['separated'] is True for x in rows))
def main_cases():
    rows=load(OLD/'results/independent_summary.json')['rows'];paths={p.stem:p for p in (OLD/'reads/independent').rglob('*.json')};output=[]
    plans=load(R/'reader_plan.json')['jobs'];mapping={d['old_id']:d for j in plans for d in j['documents']}
    missing=[d['blind_id'] for d in mapping.values() if not (R/'reads'/(d['blind_id']+'.json')).exists()]
    replacement_paths=list((R/'reads_replacement').glob('B*.json')) if (R/'reads_replacement').exists() else []
    def read_path(bid):
        replacement=R/'reads_replacement'/(bid+'.json')
        return replacement if replacement.exists() else R/'reads'/(bid+'.json')
    if not missing:
        all_paths=sorted((R/'reads').glob('B*.json'))+sorted(replacement_paths)
        frozen={'files':[{'path':str(p.relative_to(R)).replace('\\','/'),'sha256':sha(p)} for p in all_paths]}
        f=R/('new_raw_freeze_replacement.json' if replacement_paths else 'new_raw_freeze.json')
        if f.exists() and load(f)!=frozen:raise RuntimeError('New independent read changed after freeze')
        if not f.exists():dump(f,frozen)
    for old in rows:
        inputs=[]
        for side in ('reference','candidate'):
            bid=old['m2_'+side];raw=load(paths[bid])
            if bid=='RLFUCEPV2F' and raw.get('unknown_ids')==['local_2'] and len(raw.get('tables',[]))==1:raw['unknown_ids']=[]
            inputs.append(adapt(raw))
        new=compare(*inputs);m3=None;same_read_old=None
        if not missing:
            raw=[load(read_path(mapping[old['m3_'+side]]['blind_id'])) for side in ('reference','candidate')]
            m3=anchored(*raw);same_read_old=occupancy(*raw)
            only_tables=[{'complete':x['complete'],'pages':[{'regions':[v for v in p['regions'] if v['type']=='table']} for p in x['pages']]} for x in raw]
            m3['exploratory_table_only']=anchored(*only_tables)
        exact=None;layout_oracle=None
        if old['track']=='native':
            ora=load(OLD/old['operation_record']['oracle']);pair=[]
            for side in ('before','after'):
                d=local(ora[side]);d['tables']=[t for t in d['tables'] if t['id']==old['target']];pair.append(d)
            exact=compare(*pair)
            layout_pair=[]
            for side in ('before','after'):
                block_doc=table_scope(ora[side])
                for region,table in zip(block_doc['pages'][0]['regions'],ora[side]['tables']):
                    region['identity']=table['id']
                layout_pair.append(block_doc)
            layout_oracle={'old':occupancy(*layout_pair),'new':anchored(*layout_pair),
              'scope':'Privileged stable DOM table IDs and actual table bboxes. Table-only calculator diagnostic, never an independent image read.'}
        output.append({'id':old['id'],'form':old['form'],'operation':old['operation'],'group':old['group'],
          'reference_images':old['reference_images'],'candidate_images':old['candidate_images'],
          'reference_html':old['reference_html'],'candidate_html':old['candidate_html'],
          'old_m2':{'topology':old['topology'],'geometry':old['geometry']},'new_m2':new,'new_m2_oracle':exact,
          'old_m3':old['global_score'],'old_m3_on_new_reads':same_read_old,'new_m3':m3,'m3_table_oracle':layout_oracle,
          'm3_blind_ids':[mapping[old['m3_'+side]]['blind_id'] for side in ('reference','candidate')]})
    dump(R/'results/main_cases.json',{'cases':len(output),'rows':output,'m3_pending':missing})
    print('Main cases:',len(output),'M3 pending:',len(missing))
if __name__=='__main__':freeze();sensitivity();main_cases()
