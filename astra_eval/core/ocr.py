"""OCR backends. Every backend returns the words of one page as
[{'text': str, 'box': [x0, y0, x1, y1]}] in the page's own pixels.

windows   Windows.Media.Ocr (Korean) through a reused PowerShell process. Windows only.
internal  The in-house OCR HTTP API (POST <base_url>/ocr, multipart field "file").

Settings come from the "ocr" section of a JSON file (--ocr-config, or the path in
ASTRA_OCR_CONFIG). The internal server address may also come from
INTERNAL_OCR_BASE_URL, the variable the in-house adapter already reads. Without a
backend setting, Windows uses "windows" and every other system uses "internal".
"""
import base64, json, os, subprocess, tempfile, time, uuid
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
import numpy as np
import cv2 as cv
from astra_eval.core.vision import clean, OCRUnavailable

BACKENDS=('windows','internal')

def settings(path=None, env=os.environ, platform=os.name):
    path=path or env.get('ASTRA_OCR_CONFIG')
    cfg={}
    if path:
        data=json.loads(Path(path).read_text(encoding='utf-8-sig'))
        if not isinstance(data.get('ocr'),dict):raise ValueError(f'{path} has no "ocr" section')
        cfg=data['ocr']
    backend=cfg.get('backend') or ('windows' if platform=='nt' else 'internal')
    if backend not in BACKENDS:raise ValueError(f'Unknown OCR backend {backend!r}; use one of {BACKENDS}')
    if backend=='windows':
        if platform!='nt':raise ValueError('Windows OCR runs only on Windows; use the internal backend')
        return dict(backend='windows')
    url=cfg.get('base_url') or env.get('INTERNAL_OCR_BASE_URL')
    if not url:raise ValueError('Internal OCR needs "base_url" in the ocr settings or INTERNAL_OCR_BASE_URL')
    try:parts=urlsplit(url);parts.port
    except ValueError:parts=None
    if not parts or parts.scheme not in ('http','https') or not parts.hostname:
        raise ValueError(f'Internal OCR address {url!r} is not an http(s)://host:port address')
    return dict(backend='internal',base_url=url.rstrip('/'),timeout=float(cfg.get('timeout_s',300)),
                scale=float(cfg.get('scale',1.0)),min_confidence=float(cfg.get('min_confidence',0.0)))

def make(cfg):
    if cfg['backend']=='windows':return WindowsOCR()
    return InternalOCR(cfg['base_url'],cfg['timeout'],cfg['scale'],cfg['min_confidence'])

class WindowsOCR:
    name='windows'
    def __init__(self):
        self.proc=None
        self.calls=0
    def read(self,im):
        if not self.proc:
            self.proc=subprocess.Popen(['powershell.exe','-NoProfile','-ExecutionPolicy','Bypass',
                '-File',str(Path(__file__).with_name('ocr.ps1'))],stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW)
        scale=min(2.5,2450/im.shape[1],3800/max(im.shape))
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/'page.png'
            f.write_bytes(cv.imencode('.png',cv.resize(im,None,fx=scale,fy=scale,interpolation=cv.INTER_CUBIC))[1])
            self.proc.stdin.write(base64.b64encode(str(f).encode())+b'\n')
            self.proc.stdin.flush()
            self.calls+=1
            line=self.proc.stdout.readline()
            if not line:raise OCRUnavailable('Windows OCR stopped. Is the Korean OCR language pack installed?')
            data=json.loads(line.decode())
        if isinstance(data,str): raise RuntimeError(data)
        return [dict(text=t,box=[round(v/scale) for v in (x,y,x+w,y+h)]) for t,x,y,w,h in data if clean(t)]
    def close(self):
        if self.proc:
            self.proc.stdin.close()
            self.proc.wait()
            self.proc.stdout.close()
            self.proc=None

class InternalOCR:
    name='internal'
    attempts,wait=3,2.0
    def __init__(self,base_url,timeout=300.0,scale=1.0,min_confidence=0.0):
        self.base_url,self.timeout,self.scale,self.min_confidence=base_url.rstrip('/'),timeout,scale,min_confidence
        self.calls=0
    def read(self,im):
        if self.scale!=1:im=cv.resize(im,None,fx=self.scale,fy=self.scale,interpolation=cv.INTER_CUBIC)
        boundary=uuid.uuid4().hex
        body=(f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="page.png"\r\n'
              f'Content-Type: image/png\r\n\r\n').encode()+cv.imencode('.png',im)[1].tobytes()+f'\r\n--{boundary}--\r\n'.encode()
        req=Request(self.base_url+'/ocr',data=body,headers={'Content-Type':f'multipart/form-data; boundary={boundary}'})
        self.calls+=1
        for attempt in range(1,self.attempts+1):
            # A refused connection, a timeout or a server error stops the run after the retries:
            # every page would otherwise be scored as if it had no text.
            try:
                with urlopen(req,timeout=self.timeout) as res:
                    data=json.loads(res.read())
                break
            except HTTPError as err:
                if err.code<500 or attempt==self.attempts:
                    raise OCRUnavailable(f'Internal OCR {self.base_url}/ocr answered HTTP {err.code}') from err
            except (URLError,TimeoutError,ConnectionError) as err:
                if attempt==self.attempts:raise OCRUnavailable(f'Internal OCR {self.base_url} unreachable: {err}') from err
            time.sleep(self.wait*attempt)
        return words(data,self.scale,self.min_confidence)
    def close(self):
        pass

def words(data,scale=1.0,min_confidence=0.0):
    """Words of an internal OCR response: data.basicData is a list of lines, each a list of words."""
    if not isinstance(data,dict) or data.get('success')!='Y':
        raise RuntimeError('Internal OCR failed: '+json.dumps(data,ensure_ascii=False)[:300])
    out=[]
    for line in data['data']['basicData']:
        for w in (line if isinstance(line,list) else [line]):
            if not clean(w.get('text','')) or w.get('confidence',1)<min_confidence:continue
            xs=[v['x'] for v in w['bounding']['vertices']]
            ys=[v['y'] for v in w['bounding']['vertices']]
            out.append(dict(text=w['text'],box=[round(v/scale) for v in (min(xs),min(ys),max(xs),max(ys))]))
    return out

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description='Read one image with the configured OCR and print what came back.')
    p.add_argument('--probe',type=Path,required=True)
    p.add_argument('--ocr-config',type=Path)
    a=p.parse_args()
    cfg=settings(a.ocr_config)
    engine=make(cfg)
    try:
        found=engine.read(cv.imdecode(np.fromfile(str(a.probe),np.uint8),cv.IMREAD_GRAYSCALE))
    finally:engine.close()
    print(json.dumps(dict(backend=cfg['backend'],words=len(found),first=found[:10]),ensure_ascii=False))
