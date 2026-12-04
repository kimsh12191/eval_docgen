"""Compare independently read real table crops and real full documents."""
import hashlib,json,sys
from pathlib import Path
from copy import deepcopy
ROOT=Path(__file__).resolve().parents[1]
REPO=ROOT.parents[3]
sys.path.insert(0,str(REPO/'skills/docgen-m2-local/scripts'))
sys.path.insert(0,str(REPO/'skills/docgen-m3-global/scripts'))
from m4_geometry import score_bundle
from m6_layout import compare_documents
from evaluate_dom_oracle import local

def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def dump(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(d,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def adapt_crop(raw,bid):
    d=deepcopy(raw);evidence=[]
    # The declared scope is one complete edited table, not the 3px crop margin.
    # This read explicitly locates local_2 in a cut neighbour fragment below the
    # complete company table. Exclude only that out-of-scope fragment; preserve
    # the independently read central grid and all its potential reading errors.
    if bid=='RLFUCEPV2F' and len(d.get('tables',[]))==1 and d.get('unknown_ids')==['local_2']:
        evidence.append({'excluded_id':'local_2','reason':'Reader explicitly records only a cropped neighbour sliver below y=119. Outside declared complete-target-table scope; introduced by 3px context margin. Raw retained unchanged.','reader_evidence':raw.get('uncertainties')})
        d['unknown_ids']=[]
    if len(d.get('tables',[]))==1 and not d.get('unknown_ids'):
        t=d['tables'][0];evidence.append({'local_id':t['id'],'id':'edited_table','evidence':'Exactly one real target table in declared input crop; identity established by before/after edit binding, not values or score.'});t['id']='edited_table'
    elif not d.get('tables') and len(d.get('unknown_ids',[]))==1:
        evidence.append({'local_id':d['unknown_ids'][0],'id':'edited_table','evidence':'One inventoried target table, topology explicitly unknown.'});d['unknown_ids']=['edited_table']
    else:
        d['complete']=False
        evidence.append({'reason':'Crop inventory has zero/multiple resolved tables or mixed unknown inventory. No forced score-maximizing alignment.'})
        for t in d.get('tables',[]):t['id']='unresolved_'+t['id']
    dump(ROOT/'alignment'/(bid+'.json'),{'scope':'one corresponding actual table','mapping':evidence})
    return d


def main():
    plan=load(ROOT/'reader_jobs/selection.json');paths={}
    addition=ROOT/'reader_jobs/major_addition.json'
    if addition.exists():
        extra=load(addition);plan['cases']+=extra['cases'];plan['jobs']+=extra['jobs']
    for job in plan['jobs']:
        for bid in job['blind_ids']:paths[job['metric'],bid]=ROOT/'reads/independent'/job['job_id']/(bid+'.json')
    replacements={}
    if (ROOT/'reader_jobs/crop_replacements.json').exists():
        replacements={x['old_blind_id']:x for x in load(ROOT/'reader_jobs/crop_replacements.json')['replacements']}
        for entry in replacements.values():paths['m2',entry['blind_id']]=ROOT/'reads/independent/m2_crop_scope'/(entry['blind_id']+'.json')
    missing=[str(p.relative_to(ROOT)) for p in paths.values() if not p.exists()]
    if missing:print('Pending',len(missing),'of',len(paths));dump(ROOT/'results/pending.json',{'missing':missing});return
    hashes=[{'path':str(p.relative_to(ROOT)),'sha256':sha(p)} for p in sorted(paths.values())]
    freeze=ROOT/'reads'/('raw_freeze_v3.json' if addition.exists() else 'raw_freeze_v2.json' if replacements else 'raw_freeze.json')
    if freeze.exists():
        if load(freeze)['files']!=hashes:raise RuntimeError('Raw changed after scoring freeze')
    else:dump(freeze,{'files':hashes,'adapter_sha256':sha(__file__),'stage':'before_first_corrected_independent_score'})
    reads={}
    for key,p in paths.items():
        raw=load(p)
        reads[key]=adapt_crop(raw,key[1]) if key[0]=='m2' else raw
    rows=[]
    for original_case in plan['cases']:
        case=deepcopy(original_case)
        for key in ('m2_reference','m2_candidate'):
            if case[key] in replacements:
                case[key+'_original_crop']=case[key]
                case[key]=replacements[case[key]]['blind_id']
        a,b=reads['m2',case['m2_reference']],reads['m2',case['m2_candidate']]
        x,y=reads['m3',case['m3_reference']],reads['m3',case['m3_candidate']]
        row=dict(case)
        try:
            m2=score_bundle(a,b);row.update(topology=m2['topology']['score'],geometry=m2['geometry']['score'],m2_status=m2['status'],M2_local=m2)
        except (ValueError,KeyError,TypeError) as e:row.update(topology=None,geometry=None,m2_status='schema_error',m2_error=str(e))
        try:
            m3=compare_documents(x,y);row.update(global_score=m3['score'],m3_status=m3['status'],M3_global=m3)
        except (ValueError,KeyError,TypeError) as e:row.update(global_score=None,m3_status='schema_error',m3_error=str(e))
        if case['track']=='native':
            e=load(ROOT/case['operation_record']['oracle']);target=case['target']
            lref,lcand=local(e['before']),local(e['after'])
            lref['tables']=[t for t in lref['tables'] if t['id']==target]
            lcand['tables']=[t for t in lcand['tables'] if t['id']==target]
            oro=score_bundle(lref,lcand)
            row['oracle_target']={'topology':oro['topology']['score'],'geometry':oro['geometry']['score'],'scope':'Same target table as independent crop. DOM oracle, not image observation.'}
        rows.append(row)
        dump(ROOT/'results/independent'/(case['id']+'.json'),row)
    summary={'scope':'actual selected-form HTML edits; M2 corresponding target-table crop / M3 complete document',
             'cases':len(rows),'raw_reads':len(paths),'rows':rows,
             'previous_artificial_results_included':False,
             'crop_input_corrections':list(replacements.values()),
             'limitations':['Selected real HTML editing cases, not all generated variants independently read',
                            'M2 table crop scope, not document-wide table inventory',
                            'single model family; no calibrated similarity approval thresholds',
                            'full multi-page M3 dilutes changes made only on page 1',
                            'case grouping is descriptive comparison, not statistical utility validation']}
    dump(ROOT/'results/independent_summary.json',summary)
    dump(ROOT/'results/pending.json',{'missing':[],'status':'complete'})
    print(json.dumps([{k:r.get(k) for k in ['id','topology','geometry','global_score','m2_status','m3_status','oracle_target']} for r in rows],ensure_ascii=False,indent=2))


if __name__=='__main__':main()
