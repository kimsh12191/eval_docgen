"""Check image rerun against the OCR replay and verify local links."""
from pathlib import Path
import json
import numpy as np
def verify():
    import re
    root=Path('results/hybrid/owners')
    audit=list(map(json.loads,(root/'audit.jsonl').read_text().splitlines()))
    reg=list(map(json.loads,(root/'regression.jsonl').read_text().splitlines()))
    assert len(reg)==100 and all(r['structural_match'] for r in reg)
    run=Path('results/work/ownership23')
    def read(p):return json.loads(p.read_text(encoding='utf8'))
    for start in ['P','E']:
        rows=[r for r in audit if r['eid'][0]==start]
        print(start,len(rows),np.sum([r['questions'] for r in rows],axis=0),round(sum(r['elapsed'] for r in rows),3),[r['eid'] for r in rows if r['old']!=r['new']])
    saved=[]
    for d in audit:
        if not d['target']:continue
        e=d['eid']
        m=read(run/'m1'/e/'m1.json')
        key='?' if m['B']['score'] is None else 'down' if m['B']['defects'] else 'keep'
        assert key==d['new'],e
        assert m['B']['events']==d['proofs'],e
        for k in ['m2','m3']:
            file=Path(k)/e/(k+'.json')
            a=read(run/file)
            if not (Path('results/work/records23')/file).exists():continue
            b=read(Path('results/work/records23')/file)
            assert {k:v for k,v in a.items() if k!='usage'}=={k:v for k,v in b.items() if k!='usage'},(e,k,a.keys())
        saved.append(read(run/'m1'/e/'run.json')['usage'])
    assert len(saved)==23
    print({k:round(sum(d[k] for d in saved),3) for k in saved[0]})
    html=(root/'index.html').read_text(encoding='utf8')
    urls=re.findall('(?:src|href)="([^"]+)"',html)
    print(len(urls),[url for url in urls if not url.startswith('#') and not (root/url.split('#')[0]).exists()][:5])
    print((run/'combined.html').stat().st_size)
    assert all(url.startswith('#') or (root/url.split('#')[0]).exists() for url in urls)
    for case in read(root/'controls/results.json'):
        assert bool(case['current'])==(case['expected']=='down'),case['case']
        if case['expected']=='unknown':
            assert any(r.get('decision')=='review' for r in case['traces'])
if __name__=='__main__':verify()
