"""Compare old physical-only M5 on two new semantic-rearrangement fixtures.
Run with --legacy-dir pointing to the existing repo skills/docgen-eval/scripts directory.
The anonymous M4 grids/axes are authored from the same known test geometry.
"""
import argparse,copy,json,sys
from pathlib import Path
from m5_component_diversity import pair
P=Path(__file__).resolve().parent

def old_read(c):
 tables=[];regs=[]
 for q in c['components']:
  xs=sorted({round(z,9) for b in q['anchors'].values() for z in (b[0],b[2])});ys=sorted({round(z,9) for b in q['anchors'].values() for z in (b[1],b[3])});grid=[]
  for y,Y in zip(ys,ys[1:]):
   row=[]
   for x,X in zip(xs,xs[1:]):
    midx=(x+X)/2;midy=(y+Y)/2
    hits=[k for k,b in q['anchors'].items() if b[0]<midx<b[2] and b[1]<midy<b[3]]
    if len(hits)!=1:raise ValueError('fixture must tile its physical grid')
    row.append(hits[0])
   grid.append(row)
  tables.append({'id':q['id'],'grid':grid,'x_edges':xs,'y_edges':ys});regs.append({'type':'table','bbox':q['bbox']})
 return {'id':c['id'],'input_id':c['input_id'],'grid':{'complete':True,'unknown_ids':[],'tables':tables},'layout':{'complete':True,'pages':[{'regions':regs}]}}

def main():
 p=argparse.ArgumentParser();p.add_argument('--legacy-dir',required=True);a=p.parse_args();sys.path.insert(0,a.legacy_dir)
 from m5_diversity import pair as old_pair
 cs={c['id']:c for g in json.loads((P/'groups.json').read_text()) for c in g['candidates']}
 rows=[]
 for x,y in [('u_vertical','u_reorder'),('p_horizontal','p_role_swap'),('p_horizontal','p_vertical')]:
  a,b=cs[x],cs[y];old=old_pair(old_read(a),old_read(b));new=pair(a,b);rows.append({'a':x,'b':y,'old':old,'new':{k:new[k] for k in ('inventory','local_pattern','placement','relation')}})
 (P/'legacy_comparison.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n');print(json.dumps(rows,indent=2))
if __name__=='__main__':main()
