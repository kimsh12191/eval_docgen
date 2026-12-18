"""Model calls for review answers and source-form schemas.

Backends (the "backend" value of the config file):
  local              No model. Nothing is asked; review items stay open.
  openai_compatible  A private vLLM/OpenAI-compatible server, e.g. the internal DeepSeek
                     (section "openai_compatible": base_url .../v1, model, api_key_env,
                     timeout_s, temperature, max_tokens, extra_body). Only loopback and
                     private addresses are allowed.
  relay              No server. Each request is written as request.md + images; an agent
                     (or a person) writes response.txt next to it, and the next run reads it.

Every request is stored under a cache folder by the hash of everything sent, with the
answer. A request already answered there is not sent again, so a run can be repeated
with the same answers, and a relay run continues where the answers stop.
"""
import base64, hashlib, ipaddress, json, os, re, time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
import cv2 as cv

BACKENDS=('local','openai_compatible','relay')

def settings(data):
    """Model settings from a loaded config dict (None or {} means no model)."""
    data=data or {}
    backend=data.get('backend','local')
    if backend not in BACKENDS:raise ValueError(f'Unknown model backend {backend!r}; use one of {BACKENDS}')
    if backend!='openai_compatible':return dict(backend=backend,model=backend)
    cfg=data.get('openai_compatible') or {}
    url=urlsplit(cfg.get('base_url',''))
    try:ip=ipaddress.ip_address(url.hostname or '')
    except ValueError:ip=None
    private=ip is not None and (ip.is_loopback or any(ip in ipaddress.ip_network(net) for net in
                                                     ('10.0.0.0/8','172.16.0.0/12','192.168.0.0/16')))
    if (not private or url.scheme not in ('https','http') or url.username is not None
            or url.query or url.fragment or url.path.rstrip('/')!='/v1'):
        raise ValueError('openai_compatible.base_url must be a private IP or loopback http(s)://host:port/v1')
    if not cfg.get('model'):raise ValueError('openai_compatible.model is required')
    return dict(backend=backend,url=cfg['base_url'].rstrip('/'),model=cfg['model'],
                key_env=cfg.get('api_key_env','DOCGEN_VLLM_API_KEY'),
                timeout=float(cfg.get('timeout_s',600)),temperature=float(cfg.get('temperature',0)),
                max_tokens=int(cfg.get('max_tokens',8000)),extra_body=cfg.get('extra_body') or {},
                text_only=bool(cfg.get('text_only',False)))

class Pending(Exception):
    """A relay request has no answer yet."""

def png(image):
    return cv.imencode('.png',image)[1].tobytes()

def ask(cfg,system,prompt,images,cache):
    """Return (answer text, usage) for one request, or raise Pending for an unanswered relay request.

    images are grayscale arrays. cache is the folder that keeps requests and answers.
    """
    blobs=[png(im) for im in images]
    h=hashlib.sha256(json.dumps([cfg['model'],system,prompt],ensure_ascii=False).encode())
    for b in blobs:h.update(hashlib.sha256(b).digest())
    folder=Path(cache)/h.hexdigest()[:24]
    answer=folder/'response.txt'
    if answer.exists():
        meta=folder/'meta.json'
        usage=json.loads(meta.read_text(encoding='utf-8')) if meta.exists() else {}
        return answer.read_text(encoding='utf-8'),dict(usage,cached=True)
    folder.mkdir(parents=True,exist_ok=True)
    names=[]
    for i,b in enumerate(blobs,1):
        names.append(f'image{i}.png')
        (folder/names[-1]).write_bytes(b)
    (folder/'request.md').write_text(
        '# System\n\n'+system+'\n\n# User\n\n'+prompt+'\n\n# Images\n\n'+'\n'.join(f'- {n}' for n in names)
        +('\n\n# How to answer\n\nLook at every image above, then write only the JSON answer to response.txt '
          'in this folder.\n' if cfg['backend']=='relay' else '\n'),encoding='utf-8')
    if cfg['backend']=='relay':raise Pending(str(folder))
    text,usage=post(cfg,system,prompt,blobs)
    (folder/'meta.json').write_text(json.dumps(usage,ensure_ascii=False),encoding='utf-8')
    answer.write_text(text,encoding='utf-8')
    return text,usage

def post(cfg,system,prompt,blobs):
    content=[dict(type='text',text=prompt)]+[
        dict(type='image_url',image_url=dict(url='data:image/png;base64,'+base64.b64encode(b).decode('ascii')))
        for b in blobs]
    body=dict(model=cfg['model'],temperature=cfg['temperature'],max_tokens=cfg['max_tokens'],stream=False,
              messages=[dict(role='system',content=system),dict(role='user',content=content)],**cfg['extra_body'])
    headers={'Content-Type':'application/json'}
    key=os.environ.get(cfg['key_env'])
    if key:headers['Authorization']='Bearer '+key
    start=time.perf_counter()
    req=Request(cfg['url']+'/chat/completions',json.dumps(body,ensure_ascii=False).encode(),headers)
    try:
        with urlopen(req,timeout=cfg['timeout']) as res:
            data=json.loads(res.read())
    except HTTPError as err:
        raise ConnectionError(f'HTTP {err.code}: '+err.read().decode('utf-8','replace')[:300]) from err
    except (URLError,TimeoutError) as err:
        raise ConnectionError(f'{cfg["url"]} unreachable: {err}') from err
    choice=data['choices'][0]
    if choice.get('finish_reason')!='stop':raise ValueError('answer cut: '+str(choice.get('finish_reason')))
    usage=data.get('usage') or {}
    return choice['message'].get('content') or '',dict(
        input_tokens=usage.get('prompt_tokens'),output_tokens=usage.get('completion_tokens'),
        seconds=round(time.perf_counter()-start,3))

def answer_json(text):
    """The JSON object in an answer; a <think> block and code fences are dropped first."""
    t=re.sub(r'<think>.*?</think>','',text,flags=re.S).strip()
    s,e=t.find('{'),t.rfind('}')
    if s<0 or e<s:raise ValueError('no JSON object in the answer')
    return json.loads(t[s:e+1])
