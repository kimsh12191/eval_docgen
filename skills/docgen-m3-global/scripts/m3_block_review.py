"""Expose local placement evidence and coverage alongside the strict document score."""
from m3_identity import compare_documents

def review(reference,candidate):
    result=compare_documents(reference,candidate)
    pages=[]
    for page in result['pages']:
        blocks=page['blocks']
        paired=[b for b in blocks if b['status']=='matched']
        pages.append({'page':page['page'],'matched_blocks':paired,
                      'matched_count':len(paired),'reference_count':page.get('reference_blocks'),
                      'candidate_count':page.get('candidate_blocks'),
                      'unresolved_correspondence':[b for b in blocks if b['status'] in ('missing','extra')],
                      'unidentified_reference':page.get('unknown_reference',[]),
                      'unidentified_candidate':page.get('unknown_candidate',[])})
    return {'strict_document_score':result['score'],'pages':pages}
