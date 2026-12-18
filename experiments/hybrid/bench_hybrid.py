"""Off-line replay for M1. Only this analysis imports v3 annotations."""
from pathlib import Path
import csv,json,time,hashlib,argparse
import numpy as np
from PIL import Image,ImageOps
from experiments.transfer.v3_eval import source,D
from astra_eval.m1.refinement import prepare

base=Path('results/hybrid')


def load_v3(root, e):
    doc=json.loads((root/(e+'.json')).read_text(encoding='utf8'))
    for s in ('src','gen'):
        for p,f in zip(doc[s],source(s,e),strict=True):
            with Image.open(f) as raw:
                bg=Image.new('RGBA',raw.size,'white')
                bg.alpha_composite(ImageOps.exif_transpose(raw).convert('RGBA'))
                p['_gray']=np.asarray(bg.convert('L'))
            assert hashlib.sha256(p['_gray'].tobytes()).hexdigest()==p['digest']
    return doc


def read_v3():
    for group in ('v3','v3-extra'):
        root=Path('results/transfer')/group
        truth={r['id']:r for r in json.loads((D/'ground_truth/v3_v7.json').read_text(encoding='utf8'))['cases']}
        for e in json.loads((root/'ids.json').read_text()):
            doc=load_v3(root,e)
            m=json.loads((root/(e+'.m1.json')).read_text(encoding='utf8'))
            yield group,e,doc,m,truth[e]
def corpus():
    yield from read_v3()
    from experiments.bench import load
    for f in sorted(Path('results/transfer/stability40').glob('*.m1.json')):
        eid=f.name.split('.')[0]
        yield 'stability40',eid,load(eid),json.loads(f.read_text(encoding='utf8')),dict(expected=['keep','keep'],kind=-1)


def hit(q,t,doc):
    # Coordinates in the research annotations are normalized to 1120 x 1584.
    from astra_eval.core.vision import inside
    r=q['src']
    h,w=doc['src'][r['page']-1]['shape']
    for change in t.get('changes',[]):
        if str('AB'.index(q['axis'])) not in change['keys']:continue
        for page,x,y,u,v in change['src']:
            if page==r['page'] and inside(((x+u/2)*w/1120,(y+v/2)*h/1584),r['box']):return True
    return False

def stats(rows):
    d=dict(pairs=len(rows),legacy_page_stage_min=sum(r['pages'] for r in rows),
           planned=sum(bool(r['audit']['questions']) for r in rows),
           questions=sum(len(r['audit']['questions']) for r in rows),
           proposal_seconds=round(sum(r['elapsed'] for r in rows),3))
    for k in ['attempts','accepted','input_tokens','output_tokens','seconds']:
        vals=[r['audit'][k] for r in rows]
        d[k]=None if None in vals else round(sum(vals),4)
    for i,a in enumerate('AB'):
        pos=[r for r in rows if r['expected'][i]=='down']
        neg=[r for r in rows if r['expected'][i]=='keep']
        d[a]=dict(down=len(pos),keep=len(neg),routed=sum(a in r['routed'] for r in pos if r['local'][i]!='down'),
                  located=sum(a in r['located'] for r in pos if r['local'][i]!='down'))
        for method in ['baseline','local','final']:
            d[a][method]=dict(tp=sum(r[method][i]=='down' for r in pos),
                              fp=sum(r[method][i]=='down' for r in neg),
                              unknown=sum(r[method][i]=='?' for r in pos+neg))
    return d

def run(config=None,text_only=False):
    import base64
    from astra_eval.m1.deepseek import settings, make_request
    from astra_eval.m1.verification import verify
    from html import escape
    cfg=settings(config) if config else None
    target=base/'owners'/('live' if cfg else 'offline')
    target.mkdir(exist_ok=True,parents=True)
    records=[]
    errors=0
    html=['<meta charset=utf-8><title>M1 후보 검토</title><style>body{max-width:1000px;margin:auto;font:16px/1.6 Malgun Gothic}img{max-width:100%}h2{border-top:2px solid #197669;padding-top:18px}</style><h1>M1 검토 후보</h1><p>왼쪽 원본, 오른쪽 생성본. 회색 테두리가 후보입니다. 정답 설명은 검증용이며 요청에 포함되지 않습니다. 결과 순서는 기존 / 로컬 보강 / 실행 후입니다.</p>']
    def labels(m):
        return ['?' if m[k]['score'] is None else 'down' if m[k]['defects'] else 'keep' for k in 'AB']
    with (target/'audit.jsonl').open('w',encoding='utf8') as f:
        for group,e,doc,m,t in corpus():
            start=time.perf_counter()
            src,gen=doc['src'],doc['gen']
            local,qs=prepare(src,gen,m)
            elapsed=time.perf_counter()-start
            request=None
            if qs:
                payload=make_request(src,gen,qs,cfg['model'] if cfg else 'preview',text_only)
                if cfg and errors<2:request=cfg,payload
                if not text_only:
                    raw=payload['messages'][1]['content'][1]['image_url']['url'].split(',')[1]
                    (target/(e+'.png')).write_bytes(base64.b64decode(raw))
            result,audit=verify(local,qs,request,text_only)
            if cfg and qs:
                if errors>=2:audit['status']='circuit_open'
                else:errors=errors+1 if audit['status']=='failed' else 0
            r=dict(eid=e,group=group,kind=t['kind'],pages=len(src)+len(gen),elapsed=round(elapsed,5),
                   expected=t['expected'][:2],baseline=labels(m),local=labels(local),final=labels(result),
                   routed=''.join(q['axis'] for q in qs),located=''.join(q['axis'] for q in qs if hit(q,t,doc)),
                   audit=audit)
            records.append(r)
            print(json.dumps(r,ensure_ascii=False),file=f,flush=True)
            missed=''.join(a for i,a in enumerate('AB') if r['expected'][i]=='down' and r['baseline'][i]!='down')
            if not missed and not qs:continue
            html.append(f'<h2 id="{e}">{e} · {escape(t.get("form","보존 대조군"))} · 기존 미탐 {missed or "없음"}</h2>')
            html.append(escape(' / '.join(' '.join(r[k]) for k in ['baseline','local','final'])))
            for c in t.get('changes',[]):
                if set(c['keys'])&{'0','1'}:html.append('<div>'+escape(c['desc'])+'</div>')
            html.append('<p>'+escape(audit['status'])+' · '+escape(' | '.join(q['axis']+' '+q['key'] for q in qs) or '검토 요청 없음')+'</p>')
            if qs and not text_only:html.append(f'<img loading="lazy" src="{e}.png">')
            if 'answers' in audit:html.append(escape(str(audit['answers'])))
    (target/'review.html').write_text(''.join(html),encoding='utf8')
    summary={name:stats([r for r in records if r['group'].startswith(name)]) for name in ('v3','stability40')}
    (target/'summary.json').write_text(json.dumps(summary,indent=2),encoding='utf8')
    print(summary)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--config',type=Path,help='opt in to private server calls for the benchmark')
    parser.add_argument('--text-only',action='store_true')
    run(**vars(parser.parse_args()))
