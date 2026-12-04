"""Experimental M2 v2: physical-cell correspondence, structural events and conditional geometry.

Not GriTS, not a semantic edit distance. Geometry-dependent correspondence when
combinatorial lattices differ. Legacy engines remain available unchanged.
"""
import argparse
import json
from pathlib import Path
from m4_grid import relspans, score_documents
from m4_geometry import normalize_edges

OVERLAP_THRESHOLD = 0.5

def cells(table):
    grid=table['grid'];relspans(grid)
    x=normalize_edges(table['x_edges'],len(grid[0]));y=normalize_edges(table['y_edges'],len(grid))
    spans={}
    for r,row in enumerate(grid):
        for c,label in enumerate(row):
            if label not in spans:spans[label]=[c,r,c+1,r+1]
            else:spans[label][2]=max(c+1,spans[label][2]);spans[label][3]=max(r+1,spans[label][3])
    return [{'span':s,'bbox':[x[s[0]],y[s[1]],x[s[2]],y[s[3]]]} for s in spans.values()]

def area(b):return (b[2]-b[0])*(b[3]-b[1])
def intersection(a,b):return max(0,min(a[2],b[2])-max(a[0],b[0]))*max(0,min(a[3],b[3])-max(a[1],b[1]))

def compare_table(a,b):
    ac,bc=cells(a),cells(b);na,nb=len(ac),len(bc)
    # Same anonymous physical lattice: no geometry-based remapping is needed.
    same=relspans(a['grid'])[0]==relspans(b['grid'])[0]
    near=[]
    if same:
        reverse={tuple(c['span']):j for j,c in enumerate(bc)}
        components=[([i],[reverse[tuple(c['span'])]]) for i,c in enumerate(ac)]
        method='identical_combinatorial_partition'
    else:
        links=[set() for _ in range(na+nb)]
        for i,c in enumerate(ac):
            for j,d in enumerate(bc):
                fraction=intersection(c['bbox'],d['bbox'])/min(area(c['bbox']),area(d['bbox']))
                if abs(fraction-OVERLAP_THRESHOLD)<1e-8:near.append([i,j])
                if fraction>=OVERLAP_THRESHOLD-1e-10:
                    links[i].add(na+j);links[na+j].add(i)
        seen=set();components=[]
        for start in range(na+nb):
            if start in seen:continue
            todo=[start];seen.add(start);group=[]
            while todo:
                v=todo.pop();group.append(v)
                for other in links[v]-seen:seen.add(other);todo.append(other)
            components.append((sorted(v for v in group if v<na),sorted(v-na for v in group if v>=na)))
        method='normalized_physical_overlap_components'
    events=[];unchanged=[]
    counts={'merge_groups':0,'split_groups':0,'repartition_groups':0,'missing_cells':0,'extra_cells':0,'merge_units':0,'split_units':0}
    for aa,bb in components:
        n,m=len(aa),len(bb)
        if n==m==1:unchanged.append((aa[0],bb[0]));continue
        if n>1 and m==1:kind='merge';counts['merge_groups']+=1;counts['merge_units']+=n-1
        elif n==1 and m>1:kind='split';counts['split_groups']+=1;counts['split_units']+=m-1
        elif not n:kind='extra';counts['extra_cells']+=m
        elif not m:kind='missing';counts['missing_cells']+=n
        else:kind='repartition';counts['repartition_groups']+=1
        events.append({'kind':kind,'reference_cells':aa,'candidate_cells':bb})
    displacements=[sum(abs(u-v) for u,v in zip(ac[i]['bbox'],bc[j]['bbox']))/4 for i,j in unchanged]
    error=sum(displacements)/len(displacements) if displacements else None
    return {'status':'ambiguous' if near else 'compared','structure_score':None if near else 2*len(unchanged)/(na+nb),
      'reference_cells':na,'candidate_cells':nb,'preserved_1to1_cells':len(unchanged),
      'affected_reference_cells':na-len(unchanged),'affected_candidate_cells':nb-len(unchanged),
      'affected_reference_fraction':1-len(unchanged)/na,'affected_candidate_fraction':1-len(unchanged)/nb,
      'event_counts':counts,'events':events,'correspondence':method,'threshold_boundary_pairs':near,
      'geometry':{'score':None if near or error is None else 1-error,'mean_edge_displacement':None if near else error,
        'max_cell_mean_edge_displacement':max(displacements) if displacements else None,
        'matched_cells':len(unchanged),'coverage_reference':len(unchanged)/na,'coverage_candidate':len(unchanged)/nb,
        'scope':'Conditional on 1:1 physical cells; structural edits excluded, never interpreted as full-table structural quality.'}}

def score_bundle(reference,candidate):
    legacy=score_documents(reference,candidate) # schema/inventory validation only; no legacy score used
    aa={t['id']:t for t in reference['tables']};bb={t['id']:t for t in candidate['tables']};tables={}
    for key,item in legacy['tables'].items():
        if item['status'] in ('missing','extra'):
            tables[key]={'status':item['status'],'structure_score':0.0,'geometry':{'score':None,'matched_cells':0}}
        elif item['status']=='unknown' or not all('x_edges' in t and 'y_edges' in t for t in (aa[key],bb[key])):
            tables[key]={'status':'unknown','structure_score':None,'geometry':{'score':None,'matched_cells':0}}
        else:tables[key]=compare_table(aa[key],bb[key])
    closed=reference['complete'] and candidate['complete'];n=len(tables)
    values=[t['structure_score'] for t in tables.values()]
    structure=sum(values)/n if closed and n and all(v is not None for v in values) else None
    gs=[t['geometry']['score'] for t in tables.values()];valid=[v for v in gs if v is not None]
    # A geometry mean over only known tables is explicitly diagnostic if coverage incomplete.
    geometry=sum(valid)/n if closed and n and len(valid)==n else None
    return {'metric':'M2_physical_cells_v2','validated':False,'status':'not_applicable' if closed and not n else 'compared' if structure is not None else 'partial',
      'structure_score':structure,'geometry_score':geometry,'tables':tables,
      'geometry_tables_scored':len(valid),'declared_tables':n,
      'notes':['physical-cell macro average, no combined score','event counts are overlap correspondence diagnostics, not exact semantic edit counts',
               'when topology differs, large internal shifts may confound correspondence; threshold is uncalibrated',
               'geometry uses table-local independent-axis normalization and excludes structurally changed cells']}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('reference','candidate','output'):p.add_argument('--'+name,required=True)
    args=p.parse_args();load=lambda s:json.loads(Path(s).read_text(encoding='utf-8-sig'))
    out=score_bundle(load(args.reference),load(args.candidate));target=Path(args.output);target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text(json.dumps(out,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    print(json.dumps({k:out[k] for k in ('status','structure_score','geometry_score')}))
if __name__=='__main__':main()
