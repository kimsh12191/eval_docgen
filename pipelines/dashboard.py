"""Static reports. Only this reporting module reads optional external truth."""
from pathlib import Path
from urllib.parse import quote
import json,os,re
from PIL import Image

def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))

def save(path,obj):
    temp=path.with_suffix('.tmp')
    temp.write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf8')
    temp.replace(path)

def truth_of(path):
    if not path:return {}
    text=Path(path).read_text(encoding='utf-8-sig')
    if text.lstrip().startswith('<'):
        text=re.search(r"""<script[^>]*\bid=["']data["'][^>]*>(.*?)</script>""",text,re.S|re.I)[1]
    obj=json.loads(text)
    if isinstance(obj,dict) and obj.get('labels'):
        return {r['id']:dict(r,_labels=obj['labels']) for r in obj['cases']}
    return {r['id']:r for r in (obj['cases'] if isinstance(obj,dict) else obj)}

def relative(path,out):
    try:return quote(Path(os.path.relpath(path,out)).as_posix())
    except ValueError:return Path(path).as_uri()

def rebuild(out,keys,single):
    truth={} if single else truth_of(read(out/'combined.json').get('truth'))
    root=out if single else out/keys[0]
    rows=[json.loads(l) for l in (root/'inputs.jsonl').read_text(encoding='utf8').splitlines()]
    packets=[]
    for r in rows:
        eid=r['pair_id']
        item=dict(id=eid,raw={},pages={},truth=truth.get(eid,{}))
        for side in ('src','gen'):
            item['pages'][side]=[]
            for path in r[side]:
                with Image.open(path) as im:
                    w,h=im.size
                    if im.getexif().get(274,1) in [5,6,7,8]:w,h=h,w
                item['pages'][side].append(dict(path=path,w=w,h=h))
        for k in keys:
            path=(out if single else out/k)/eid
            f=path/(k+'.json')
            if f.exists():
                item['raw'][k]=read(f)
            else:
                state=read(path/'run.json') if (path/'run.json').exists() else {'status':'pending'}
                item['raw'][k]=state
        packets.append(item)
    from .details import publish as details
    from .overview import publish as combined_report
    for k in keys:
        details(out if single else out/k,k,packets,relative)
    if not single:
        combined_report(out,packets,bool(read(out/'combined.json').get('truth')),relative)
