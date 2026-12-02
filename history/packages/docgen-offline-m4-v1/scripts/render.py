"""Offline static HTML screenshot. Only render trusted HTML in authorized isolation."""
import argparse, os, re, shutil, subprocess, tempfile, struct, json, hashlib
from html.parser import HTMLParser
from pathlib import Path
class Check(HTMLParser):
    banned={'script','iframe','frame','frameset','object','embed','base','link','svg','math','audio','video','source','form','input','button','textarea','select'}
    def handle_starttag(self, tag, attrs):
        if tag in self.banned: raise ValueError('unsupported active/external tag: '+tag)
        for k,v in attrs:
            v=v or ''
            if k.startswith('on') or k in ('srcdoc','action','formaction','ping','srcset','background','xlink:href'): raise ValueError('unsupported attribute: '+k)
            if k in ('src','href','poster'):
                if k=='src' and tag=='img' and re.match(r'^data:image/(png|jpeg|webp|gif);base64,',v,re.I):continue
                if k=='href' and v.startswith('#'):continue
                raise ValueError('external or unsupported resource: '+k)
            if tag=='meta' and k=='http-equiv': raise ValueError('http-equiv is reserved')
    handle_startendtag=handle_starttag
def checked_html(s):
    if re.search(r'@import|url\s*\(|\\[0-9a-fA-F]{1,6}',s,re.I):raise ValueError('CSS resource loading/escapes not supported')
    Check().feed(s)
    head=re.search(r'<head(?:\s[^>]*)?>',s,re.I)
    if not head:raise ValueError('complete HTML with <head> required')
    csp='<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'; img-src data:; font-src \'none\'; script-src \'none\'; connect-src \'none\'; object-src \'none\'; base-uri \'none\'; form-action \'none\'">'
    return s[:head.end()]+csp+s[head.end():]
def browser_path(explicit=None):
    v=explicit or os.getenv('CHROMIUM_BIN')
    if v:
        p=shutil.which(v) or (str(Path(v).resolve()) if Path(v).is_file() else None)
        if p:return p
        raise FileNotFoundError(v)
    for name in ('chromium','chromium-browser','google-chrome','google-chrome-stable','chrome','msedge'):
        p=shutil.which(name)
        if p:return p
    if os.name=='nt':
        for env in ('PROGRAMFILES','PROGRAMFILES(X86)','LOCALAPPDATA'):
            for s in ('Google/Chrome/Application/chrome.exe','Microsoft/Edge/Application/msedge.exe'):
                p=Path(os.getenv(env,''))/s
                if p.is_file():return str(p)
    raise FileNotFoundError('Chromium not found; set CHROMIUM_BIN or --chromium')
def render(source,out,width,height,chromium=None,timeout=60):
    source=Path(source).resolve();out=Path(out).resolve()
    if not (100<=width<=5000 and 100<=height<=5000):raise ValueError('viewport must be 100..5000px')
    raw=source.read_bytes();safe=checked_html(raw.decode('utf-8'));browser=browser_path(chromium);out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='docgen-render-') as td:
        tmp=Path(td);html=tmp/'page.html';html.write_text(safe,encoding='utf-8');png=tmp/'page.png'
        cmd=[browser,'--headless','--disable-gpu','--disable-background-networking','--disable-component-update','--disable-sync','--no-first-run','--no-default-browser-check','--disable-extensions','--force-device-scale-factor=1','--hide-scrollbars','--host-resolver-rules=MAP * ~NOTFOUND',f'--user-data-dir={tmp/"profile"}',f'--window-size={width},{height}',f'--screenshot={png}','--virtual-time-budget=1000',html.as_uri()]
        p=subprocess.run(cmd,capture_output=True,text=True,errors='replace',timeout=timeout)
        if p.returncode or not png.is_file():raise RuntimeError('Chromium render failed: '+p.stderr[-2500:])
        data=png.read_bytes()
        if data[:8]!=b'\x89PNG\r\n\x1a\n' or struct.unpack('>II',data[16:24])!=(width,height):raise RuntimeError('unexpected PNG dimensions')
        out.write_bytes(data)
    return {'status':'rendered','input_sha256':hashlib.sha256(raw).hexdigest(),'image_sha256':hashlib.sha256(data).hexdigest(),'viewport':[width,height],'chromium':browser,'note':'Viewport screenshot, inspect raster for clipping.'}
def main():
    p=argparse.ArgumentParser();p.add_argument('html');p.add_argument('png');p.add_argument('--width',type=int,default=794);p.add_argument('--height',type=int,default=1123);p.add_argument('--chromium');p.add_argument('--log');a=p.parse_args()
    r=render(a.html,a.png,a.width,a.height,a.chromium)
    if a.log:Path(a.log).write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(r,ensure_ascii=False))
if __name__=='__main__':main()
