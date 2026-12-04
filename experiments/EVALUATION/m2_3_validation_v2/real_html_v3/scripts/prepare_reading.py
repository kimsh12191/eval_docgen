"""Freeze actual edited-document pilot and image-only tasks.

M2 reads the corresponding edited table crop (scope: one actual table).
M3 reads the entire real page sequence (scope: whole document).
No privileged HTML/operation/oracle files are reader inputs.
"""
import hashlib,json,random,shutil
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
REPO=ROOT.parents[3]

NATIVE=[
 ('health_insurance_qualification','values_only'),
 ('health_insurance_qualification','merge_columns'),
 ('family_relation_certificate','merge_rows'),
 ('corporate_registry','merge_rows'),
 ('health_insurance_qualification','delete_row'),
 ('family_relation_certificate','delete_column'),
 ('health_insurance_qualification','move_table'),
 ('family_relation_certificate','reorder_table_sections'),
 ('building_register','reorder_table_sections'),
 ('corporate_registry','swap_body_contents'),
]
HANA=[('hana_official_058','values'),('hana_official_058','merge'),
      ('hana_official_001','delete_row'),('hana_official_001','delete_col'),
      ('hana_official_058','move'),('hana_official_058','swap')]
GROUP={'values_only':'values','values':'values','merge_columns':'merge_columns','merge':'merge_columns',
       'merge_rows':'merge_rows','delete_row':'delete_rows','delete_column':'delete_columns','delete_col':'delete_columns',
       'move_table':'move_table','move':'move_table','reorder_table_sections':'swap_tables','swap':'swap_tables',
       'swap_body_contents':'swap_body_contents'}


def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def dump(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def crop(src,box,out,scale=1):
    with Image.open(src) as im:
        coords=[round(x*scale) for x in box]
        coords=[max(0,coords[0]-3),max(0,coords[1]-3),min(im.width,coords[2]+3),min(im.height,coords[3]+3)]
        if coords[2]<=coords[0] or coords[3]<=coords[1]:raise ValueError('Invalid actual-table crop')
        out.parent.mkdir(parents=True,exist_ok=True);im.crop(coords).save(out)
    return coords
def xyxy(b):return [b['x'],b['y'],b['x']+b['width'],b['y']+b['height']]


def main():
    if (ROOT/'reader_jobs/selection.json').exists():raise SystemExit('Selection frozen; do not overwrite')
    native=load(ROOT/'native_dom/manifest.json');hana=load(ROOT/'hana_svg/manifest.json')
    nr={(r['document'],r['operation']):r for r in native['records'] if r['supported']}
    hr={(r['form_id'],r['operation']):r for r in hana['cases']}
    docs={};cases=[]
    rng=random.Random(4122026)
    def add_doc(key,metric,paths):
        if key in docs:return docs[key]['blind_id']
        bid='R'+''.join(rng.choices('23456789ABCDEFGHJKLMNPQRSTUVWXYZ',k=9))
        d=ROOT/'blind'/metric/bid;d.mkdir(parents=True,exist_ok=True)
        for n,p in enumerate(paths):shutil.copy2(p,d/f'page_{n+1}.png')
        docs[key]={'key':key,'metric':metric,'blind_id':bid,'images':[str((d/f'page_{n+1}.png').relative_to(ROOT)) for n in range(len(paths))]}
        return bid
    for form,op in NATIVE:
        r=nr[form,op];e=load(ROOT/r['oracle']);target=r['target']
        before=next(t for t in e['before']['tables'] if t['id']==target)
        after=next(t for t in e['after']['tables'] if t['id']==target)
        base=ROOT/'native_dom'/form/'baseline.png';candidate=ROOT/r['png']
        refcrop=ROOT/'table_crops/native'/form/(target+'_C0.png')
        candcrop=ROOT/'table_crops/native'/form/(op+'.png')
        refbox=crop(base,xyxy(before['bbox']),refcrop);candbox=crop(candidate,xyxy(after['bbox']),candcrop)
        m2ref=add_doc('m2/'+form+'/'+target+'/C0','m2',[refcrop])
        m2cand=add_doc('m2/'+form+'/'+target+'/'+op,'m2',[candcrop])
        m3ref=add_doc('m3/'+form+'/C0','m3',[base]);m3cand=add_doc('m3/'+form+'/'+op,'m3',[candidate])
        cases.append({'id':form+'__'+op,'form':form,'operation':op,'group':GROUP[op],'track':'native',
          'reference_images':[str(base.relative_to(ROOT))],'candidate_images':[r['png']],
          'reference_html':f'native_dom/{form}/baseline.html','candidate_html':r['html'],
          'm2_reference':m2ref,'m2_candidate':m2cand,'m3_reference':m3ref,'m3_candidate':m3cand,
          'm2_scope':'one actual table identified by generator edit target; no whole-document aggregation',
          'target':target,'crop_boxes_px':[refbox,candbox],'operation_record':r})
    for form,op in HANA:
        r=hr[form,op];e=load(ROOT/r['operation_json']);b=hr[form,'C0']
        reference_box=e.get('m2_reference_bbox');candidate_box=e.get('m2_candidate_bbox')
        if not reference_box or not candidate_box:
            raise ValueError(f'Full actual-table M2 boxes required: {form}/{op}')
        base=ROOT/b['images'][0];candidate=ROOT/r['images'][0]
        refcrop=ROOT/'table_crops/hana'/form/(op+'_C0.png');candcrop=ROOT/'table_crops/hana'/form/(op+'.png')
        scale=e['output_device_scale_factor'];refbox=crop(base,reference_box,refcrop,scale);candbox=crop(candidate,candidate_box,candcrop,scale)
        # Coalesce genuinely identical source crop images, never align by tested values/scores.
        refkey='m2/'+form+'/source_crop/'+sha(refcrop)
        m2ref=add_doc(refkey,'m2',[refcrop]);m2cand=add_doc('m2/'+form+'/'+op,'m2',[candcrop])
        m3ref=add_doc('m3/'+form+'/C0','m3',[ROOT/p for p in b['images']])
        m3cand=add_doc('m3/'+form+'/'+op,'m3',[ROOT/p for p in r['images']])
        cases.append({'id':form+'__'+op,'form':form,'operation':op,'group':GROUP[op],'track':'hana',
          'reference_images':b['images'],'candidate_images':r['images'],
          'reference_html':b['html'],'candidate_html':r['html'],
          'm2_reference':m2ref,'m2_candidate':m2cand,'m3_reference':m3ref,'m3_candidate':m3cand,
          'm2_scope':'one corresponding actual table crop; whole-page M3 read independently',
          'crop_boxes_px':[refbox,candbox],'operation_record':e})
    # One blind document per source form per job, to avoid source/candidate leakage.
    jobs=[]
    for metric in ('m2','m3'):
        pool=[d for d in docs.values() if d['metric']==metric];by_form={}
        for d in pool:by_form.setdefault(d['key'].split('/')[1],[]).append(d)
        batches=[[] for _ in range(max(map(len,by_form.values())))];rng.shuffle(batches)
        for values in by_form.values():
            rng.shuffle(values)
            for n,d in enumerate(values):batches[n].append(d)
        prompt=REPO/('skills/docgen-m2-local/references/reader_prompt.md' if metric=='m2' else 'skills/docgen-m3-global/references/reader_prompt.md')
        (ROOT/'reader_jobs').mkdir(exist_ok=True);shutil.copy2(prompt,ROOT/'reader_jobs'/f'{metric}_prompt.md')
        for n,batch in enumerate(batches):
            name=f'{metric}_{n+1:02d}';jobs.append({'job_id':name,'metric':metric,'blind_ids':[d['blind_id'] for d in batch]})
            lines=[f'# Independent {metric} blind image read',
              f'Read ONLY this job, ../{metric}_prompt.md, and the exact images below.',
              'Do not inspect other jobs/reads, source HTML, edit logs, manifests, results, scripts or oracle files.',
              'View every image with view_image. Each document is independent. Do not compare images.',
              'M2: input is a crop of a REAL document table. Read all visible cells in that crop only; do not infer outside content. Include estimated image-pixel x_edges/y_edges and local table IDs. Unknown is allowed.',
              'M3: read every full page, ordered; heading/table/text/graphic boxes in 0..100 xyxy. Do not equate missing observation with blank.',
              f'Write raw JSON under reads/independent/{name}/<blind_id>.json. Include reader_provenance: context_independence=true, method=visual_image_read, image_paths.',
              'No scores, no expected IDs, no other readers, no subagents. Save each read before the next.','']
            for d in batch:
                lines.append('## '+d['blind_id']);lines.extend(str((ROOT/p).resolve()) for p in d['images']);lines.append('')
            jobfile=ROOT/'reader_jobs/jobs'/(name+'.md');jobfile.parent.mkdir(exist_ok=True);jobfile.write_text('\n'.join(lines),encoding='utf-8')
    dump(ROOT/'reader_jobs/selection.json',{'cases':cases,'documents':list(docs.values()),'jobs':jobs,
       'm2_scope':'one edited/corresponding actual table per case','m3_scope':'all document pages',
       'selection_stage':'before first independent score; actual source HTML edits only'})
    paths=[ROOT/'PREREGISTRATION.md',Path(__file__),ROOT/'native_dom/manifest.json',ROOT/'hana_svg/manifest.json']
    paths+=list((ROOT/'reader_jobs').rglob('*.md'))
    dump(ROOT/'reader_jobs/freeze.json',{'files':[{'path':str(p.relative_to(ROOT)),'sha256':sha(p)} for p in paths]})
    print(json.dumps({'cases':len(cases),'blind_documents':len(docs),'jobs':jobs},ensure_ascii=False,indent=2))


if __name__=='__main__':main()
