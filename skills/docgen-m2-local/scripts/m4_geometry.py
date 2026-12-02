"""Experimental normalized GriTS-Loc using m4_grid's upstream-compatible DP.
Geometry includes topology differences; not a pure width-only metric when topology differs.
"""
import argparse
import json
import math
from pathlib import Path
from m4_grid import relspans, outer, span_reward, MAX_PAIR_WORK, score_documents


def normalize_edges(edges, count):
    if not isinstance(edges, list) or len(edges) != count+1:
        raise ValueError('edge count must equal grid dimension + 1')
    if any(type(v) not in (int,float) or not math.isfinite(v) for v in edges):
        raise ValueError('edges must be finite numbers')
    if any(a >= b for a,b in zip(edges,edges[1:])):
        raise ValueError('edges must be strictly increasing')
    start, width = edges[0], edges[-1]-edges[0]
    norm=[round((v-start)/width,12) for v in edges]
    if any(a>=b for a,b in zip(norm,norm[1:])): raise ValueError('normalized edges collapse')
    return norm


def bbox_grid(grid, x_edges, y_edges):
    spans,_=relspans(grid)
    x=normalize_edges(x_edges,len(grid[0])); y=normalize_edges(y_edges,len(grid))
    return [[(x[c+s[0]],y[r+s[1]],x[c+s[2]],y[r+s[3]]) for c,s in enumerate(row)] for r,row in enumerate(spans)]


def compare_geometry(ref, cand):
    a=bbox_grid(ref['grid'],ref['x_edges'],ref['y_edges'])
    b=bbox_grid(cand['grid'],cand['x_edges'],cand['y_edges'])
    sa,sb=len(a)*len(a[0]),len(b)*len(b[0])
    if sa*sb>MAX_PAIR_WORK: raise ValueError('GriTS pair exceeds work limit')
    rows,ru=outer(a,b); cols,cu=outer(list(zip(*a)),list(zip(*b)))
    matched=sum(span_reward(a[i][k],b[j][l]) for i,j in rows for k,l in cols)
    return {'score':2*matched/(sa+sb),'precision':matched/sb,'recall':matched/sa,'upper_bound':2*min(ru,cu)/(sa+sb),'aligned_rows':rows,'aligned_columns':cols}


def score_geometry(reference,candidate):
    top=score_documents(reference,candidate)
    a={t['id']:t for t in reference['tables']}; b={t['id']:t for t in candidate['tables']}
    tables={}
    for k,t in top['tables'].items():
        if t['status'] in ('missing','extra'):
            tables[k]={'status':t['status'],'score':0.0}
        elif t['status']=='unknown' or not all(key in table for table in (a[k],b[k]) for key in ('x_edges','y_edges')):
            tables[k]={'status':'unknown','score':None}
        else:
            tables[k]={'status':'compared',**compare_geometry(a[k],b[k]),'topology_equal':t['exact_topology']}
    known=[t['score'] for t in tables.values() if t['score'] is not None]
    n=len(tables);closed=reference['complete'] and candidate['complete']; u=n-len(known)
    return {'metric':'M4_normalized_grits_loc_v1','validated':False,'status':'compared' if closed and n and not u else 'not_applicable' if closed and not n else 'partial','score':sum(known)/n if closed and n and not u else None,'lower':sum(known)/n if closed and n else None,'upper':(sum(known)+u)/n if closed and n else None,'known_tables':len(known),'unknown_tables':u,'tables':tables,'scope':'Normalized table-local GriTS-Loc. Includes topology changes; no global position/aspect-ratio comparison. No automatic approval.'}


def score_bundle(reference, candidate, damage_evidence=None):
    """Report local topology and geometry separately; never invent a combined score."""
    topology = score_documents(reference, candidate)
    geometry = score_geometry(reference, candidate)
    status = ("not_applicable" if topology['status'] == geometry['status'] == 'not_applicable'
              else "compared" if topology['status'] == geometry['status'] == 'compared'
              else "partial")
    result = {'metric': 'M4_topology_geometry_v1', 'status': status,
              'score': None, 'validated': False, 'topology': topology, 'geometry': geometry}
    if damage_evidence is not None:
        if not isinstance(damage_evidence, dict):
            raise ValueError('damage evidence must map table IDs to observed damage reasons')
        from m4_effective import effective_score
        result['effective'] = effective_score(
            topology, geometry, damage_evidence,
            inventory_complete=reference['complete'] and candidate['complete'])
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--reference',required=True);p.add_argument('--candidate',required=True);p.add_argument('--output',required=True)
    p.add_argument('--damage-evidence',help='JSON object of table ID to confirmed visible structural damage reason; supply {} only after visual audit')
    a=p.parse_args();load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
    ref,cand=load(a.reference),load(a.candidate)
    result=score_bundle(ref,cand,load(a.damage_evidence) if a.damage_evidence else None)
    out=Path(a.output);out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    brief={k:result[k]['score'] for k in ('topology','geometry')}
    if 'effective' in result:
        brief['effective']={k:result['effective'][k] for k in ('topology','geometry','scope')}
    print(json.dumps(brief))

if __name__=='__main__':main()
