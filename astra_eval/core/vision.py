"""Page observations. All public coordinates are xyxy in original pixels."""
import subprocess, tempfile, base64, json, hashlib, re
from pathlib import Path
import numpy as np
import cv2 as cv
from PIL import Image, ImageOps

cv.setNumThreads(1)

def center(b):
    return ((b[0]+b[2])/2,(b[1]+b[3])/2)

def inside(p,b):
    return b[0]<=p[0]<=b[2] and b[1]<=p[1]<=b[3]

def size(b):
    return max(1,b[2]-b[0]), max(1,b[3]-b[1])

def crop(img,b):
    return img[b[1]:b[3],b[0]:b[2]]

def local(b,outer):
    x,y=center(b)
    w,h=size(outer)
    return ((x-outer[0])/w,(y-outer[1])/h)

def enclosing(boxes):
    return [int(f(b[i] for b in boxes)) for i,f in enumerate((min,min,max,max))]

def clean(s):
    return re.sub('[^가-힣a-z0-9]','',s.lower())

class OCR:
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
            data=json.loads(self.proc.stdout.readline().decode())
        if isinstance(data,str): raise RuntimeError(data)
        return [dict(text=t,box=[round(v/scale) for v in (x,y,x+w,y+h)]) for t,x,y,w,h in data if clean(t)]
    def close(self):
        if self.proc:
            self.proc.stdin.close()
            self.proc.wait()
            self.proc.stdout.close()
            self.proc=None

def rect(c):
    x,y,w,h=cv.boundingRect(c)
    return [x,y,x+w,y+h]

def lines(gray):
    # Both edges of a shaded header count as rules. Collapse double edges.
    H,W=gray.shape
    masks=[]
    for a in (gray,gray.T):
        edge=cv.morphologyEx(a,cv.MORPH_GRADIENT,np.ones((3,1),np.uint8))
        edge=(edge>18).astype('uint8')*255
        edge=cv.morphologyEx(edge,cv.MORPH_CLOSE,np.ones((1,3),np.uint8))
        m=cv.morphologyEx(edge,cv.MORPH_OPEN,np.ones((1,max(17,int(W*.023))),np.uint8))
        m=cv.morphologyEx(m,cv.MORPH_CLOSE,np.ones((5,7),np.uint8))
        masks.append(m)
    return cv.dilate(masks[0]|masks[1].T,np.ones((3,3),np.uint8))

def grids(mask):
    H,W=mask.shape
    cs,hier=cv.findContours(mask,cv.RETR_CCOMP,cv.CHAIN_APPROX_SIMPLE)
    parents={}
    for k,c in enumerate(cs):
        parent=int(hier[0,k,3])
        if parent<0: continue
        b=rect(c)
        w,h=size(b)
        if min(w,h)<max(6,W*.006) or cv.contourArea(c)<.80*w*h: continue
        parents.setdefault(parent,[]).append(b)
    out=[]
    for k,cells in parents.items():
        b=enclosing(cells)
        w,h=size(b)
        if len(cells)>=2 and w>.11*W and h>.009*H:
            out.append(dict(box=b,cells=sorted(cells,key=lambda a:(a[1],a[0]))))
    return out

def blocks(gray,regions,words):
    H,W=gray.shape
    ink=(gray<190).astype('uint8')
    for r in regions:
        a,b,c,d=r['box']
        ink[max(0,b-7):d+7,max(0,a-7):c+7]=0
    # Horizontal runs followed by whitespace grouping of prose.
    m=cv.morphologyEx(ink,cv.MORPH_OPEN,np.ones((2,2),np.uint8))
    m=cv.dilate(m,np.ones((max(3,int(H*.009)),max(7,int(W*.04))),np.uint8))
    out=[]
    for c in cv.findContours(m,cv.RETR_EXTERNAL,cv.CHAIN_APPROX_SIMPLE)[0]:
        x,y,u,v=rect(c)
        yy,xx=np.where(ink[y:v,x:u])
        if len(xx)<W*.045: continue
        b=[x+int(xx.min()),y+int(yy.min()),x+int(xx.max())+1,y+int(yy.max())+1]
        w,h=size(b)
        if w<.07*W or h<.005*H: continue
        out.append(dict(box=b,cells=[]))
    return sorted(regions+out,key=lambda r:(r['box'][1],r['box'][0]))

def group(words):
    rows=[]
    for a in sorted(words,key=lambda a:center(a['box'])[1]):
        h=size(a['box'])[1]
        if not rows or abs(center(rows[-1][0]['box'])[1]-center(a['box'])[1])>.55*h:
            rows.append([])
        rows[-1].append(a)
    out=[]
    for row in rows:
        prev=None
        for a in sorted(row,key=lambda a:a['box'][0]):
            b=a['box']
            if prev and b[0]-prev['box'][2] < .74*size(b)[1]:
                prev['text']+=a['text']
                prev['box']=enclosing([prev['box'],b])
            else:
                prev=a.copy()
                out.append(prev)
    return out

def observe(path,i,ocr):
    with Image.open(path) as f:
        rgb=ImageOps.exif_transpose(f).convert('RGBA')
        bg=Image.new('RGBA',rgb.size,'white')
        bg.alpha_composite(rgb)
        gray=np.asarray(bg.convert('L'))
    mask=lines(gray)
    regions=grids(mask)
    error=None
    try: words=ocr.read(gray)
    except Exception as e:
        words=[]
        error=str(e)
    bs=blocks(gray,regions,words)
    for k,r in enumerate(bs):
        r.update(id=f'{i}.{k}',page=i)
        b=r['box']
        ww=[a for a in words if inside(center(a['box']),b)]
        r['labels']=[]
        for j,cell in enumerate(r['cells'] or [b]):
            for a in group([a for a in ww if inside(center(a['box']),cell)]):
                r['labels'].append(dict(a,cell=j))
        r['digest']=hashlib.sha256(crop(gray,b).tobytes()).hexdigest()
    return dict(page=i,shape=list(gray.shape),blocks=bs,words=words,error=error,
                digest=hashlib.sha256(gray.tobytes()).hexdigest(),_gray=gray)
