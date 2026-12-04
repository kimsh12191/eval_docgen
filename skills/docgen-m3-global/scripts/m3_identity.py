"""Experimental M3 v2: literal role-anchored block layout, no score-maximizing alignment."""
import argparse,json,re,unicodedata
from pathlib import Path
from m6_layout import validate,compare_documents as occupancy

def identity(value):
    if value is None:return None
    if not isinstance(value,str):raise ValueError('identity must be a string or null')
    value=unicodedata.normalize('NFKC',value).casefold()
    return ''.join(c for c in value if c.isalnum()) or None
def iou(a,b):
    inter=max(0,min(a[2],b[2])-max(a[0],b[0]))*max(0,min(a[3],b[3])-max(a[1],b[1]))
    union=(a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-inter
    return inter/union
def inventory(page):
    indexed={};unknown=[]
    for i,r in enumerate(page['regions']):
        role=identity(r.get('identity'))
        if role is None:unknown.append({'region':i,'reason':'missing_identity'});continue
        key=(r['type'],role)
        indexed.setdefault(key,[]).append((i,r))
    for key,items in indexed.items():
        if len(items)>1:unknown.append({'identity':list(key),'reason':'duplicate_identity','regions':[i for i,r in items]})
    return indexed,unknown

def compare_documents(reference,candidate):
    a,b=validate(reference),validate(candidate);pages=[]
    for j in range(max(len(a['pages']),len(b['pages']))):
        if j>=len(a['pages']) or j>=len(b['pages']):
            pages.append({'page':j+1,'status':'missing_page' if j>=len(b['pages']) else 'extra_page','score':0.0,'blocks':[]});continue
        ar,au=inventory(a['pages'][j]);br,bu=inventory(b['pages'][j]);blocks=[]
        for key in sorted(set(ar)|set(br)):
            aa,bb=ar.get(key,[]),br.get(key,[])
            if len(aa)>1 or len(bb)>1:continue
            if aa and bb:
                score=iou(aa[0][1]['bbox'],bb[0][1]['bbox']);status='matched'
            else:score=0.0;status='missing' if aa else 'extra'
            blocks.append({'type':key[0],'identity':key[1],'score':score,'status':status,
                           'reference_region':aa[0][0] if aa else None,'candidate_region':bb[0][0] if bb else None})
        values=[x['score'] for x in blocks];blank=not a['pages'][j]['regions'] and not b['pages'][j]['regions']
        known_score=sum(values)/len(values) if values else 1.0 if blank else None
        pages.append({'page':j+1,'status':'partial' if au or bu else 'compared','score':None if au or bu else known_score,
          'known_identity_score':known_score,'blocks':blocks,'unknown_reference':au,'unknown_candidate':bu,
          'reference_blocks':len(a['pages'][j]['regions']),'candidate_blocks':len(b['pages'][j]['regions'])})
    complete=a['complete'] and b['complete'] and all(x['score'] is not None for x in pages)
    blank=all(not p['regions'] for p in a['pages']+b['pages'])
    scores=[p['score'] for p in pages if p['score'] is not None]
    return {'metric':'M3_role_anchored_layout_v2','validated':False,'status':'not_applicable' if complete and blank else 'compared' if complete else 'partial',
      'score':sum(scores)/len(pages) if complete and not blank else None,'worst_page_score':min(scores) if complete and not blank else None,
      'pages':pages,'occupancy_diagnostic':occupancy(a,b),
      'notes':['Literal normalized role identities; exact matching, no position/score-based identity matching.',
               'Equal block weights per page, equal page weights. Identity protocol differs from legacy occupancy.',
               'Unanchored or duplicate blocks withhold main score; no inferred identities.',
               'Field values and internal table cells are outside this metric; cross-page moves count missing plus extra.']}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('reference','candidate','output'):p.add_argument('--'+name,required=True)
    args=p.parse_args();load=lambda s:json.loads(Path(s).read_text(encoding='utf-8-sig'))
    out=compare_documents(load(args.reference),load(args.candidate));target=Path(args.output);target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text(json.dumps(out,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8');print(out['score'])
if __name__=='__main__':main()
