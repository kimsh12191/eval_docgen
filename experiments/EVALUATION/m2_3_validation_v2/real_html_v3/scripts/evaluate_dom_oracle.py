"""Actual HTML DOM grid comparison. Privileged oracle, never VLM observations."""
import json
from pathlib import Path
from statistics import median
import sys

ROOT=Path(__file__).resolve().parents[1]
REPO=ROOT.parents[3]
sys.path.insert(0,str(REPO/'skills/docgen-m2-local/scripts'))
sys.path.insert(0,str(REPO/'skills/docgen-m3-global/scripts'))
from m4_geometry import score_bundle
from m6_layout import compare_documents


def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def save(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(d,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')


def local(a):
    tables=[]
    for t in a['tables']:
        if t['errors']:raise ValueError(f'Invalid DOM grid {t["id"]}: {t["errors"]}')
        xs=[[] for _ in range(t['cols']+1)];ys=[[] for _ in range(t['rows']+1)]
        for c in t['cells']:
            b=c['bbox'];xs[c['col']].append(b['x']);xs[c['col']+c['colspan']].append(b['x']+b['width'])
            ys[c['row']].append(b['y']);ys[c['row']+c['rowspan']].append(b['y']+b['height'])
        if any(not v for v in xs+ys):raise ValueError('Unobserved logical boundary')
        xx=[median(v) for v in xs];yy=[median(v) for v in ys]
        if any(b<=a for a,b in zip(xx,xx[1:])) or any(b<=a for a,b in zip(yy,yy[1:])):raise ValueError('Non-increasing actual boundaries')
        tables.append({'id':t['id'],'grid':t['slots'],'x_edges':xx,'y_edges':yy})
    return {'complete':True,'unknown_ids':[],'tables':tables}


def table_scope(a):
    page=a['page'];w,h=page['width'],page['height'];ox,oy=page['x'],page['y']
    return {'complete':True,'pages':[{'regions':[{'type':'table','bbox':[
        (t['bbox']['x']-ox)/w*100,(t['bbox']['y']-oy)/h*100,
        (t['bbox']['x']+t['bbox']['width']-ox)/w*100,
        (t['bbox']['y']+t['bbox']['height']-oy)/h*100]} for t in a['tables']]}]}


def main():
    manifest=load(ROOT/'native_dom/manifest.json');rows=[]
    for item in manifest['records']:
        if not item['supported']:continue
        evidence=load(ROOT/item['oracle']);before,after=evidence['before'],evidence['after']
        row={'document':item['document'],'operation':item['operation'],'tier':'privileged_actual_DOM_oracle'}
        try:
            lref,lcand=local(before),local(after);m2=score_bundle(lref,lcand)
            row.update(topology=m2['topology']['score'],geometry=m2['geometry']['score'],M2_local=m2)
            folder=ROOT/'oracle_native'/item['document']/item['operation']
            save(folder/'reference_local.json',lref);save(folder/'candidate_local.json',lcand)
            save(folder/'m2.json',m2)
        except (ValueError,KeyError,TypeError) as e:row['m2_error']=str(e)
        try:
            m3=compare_documents(table_scope(before),table_scope(after))
            row['table_occupied_area_iou']=m3['score']
            row['m3_scope_note']='Only table regions from DOM; not whole-page M3 and not an independent image read.'
        except (ValueError,KeyError,TypeError) as e:row['table_scope_error']=str(e)
        rows.append(row)
    save(ROOT/'results/dom_oracle.json',{'rows':rows,'scope':'M2 actual DOM oracle; M3 table-region-only geometric diagnostic, not full M3'})
    print(json.dumps([{k:r.get(k) for k in ['document','operation','topology','geometry','table_occupied_area_iou','m2_error']} for r in rows],ensure_ascii=False,indent=2))


if __name__=='__main__':main()
