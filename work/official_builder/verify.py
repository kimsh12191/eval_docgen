from pathlib import Path
from PIL import Image, ImageChops
import json,sys,hashlib
from collections import Counter
sys.path.insert(0,'.')
from pipelines.common.pairs import from_dirs,read_ids,select
D=Path('dataset_v3')
cases=json.loads((D/'comparison.html').read_text(encoding='utf8').split('id="data">')[1].split('</script>')[0])['cases']
pairs=from_dirs(D/'src',D/'gen')
assert len(pairs)==len(cases)==100
assert len(set(c['template'] for c in cases))==32
for file in (D/'subsets').glob('*.txt'):
 ids=read_ids(file)
 assert len(select(pairs,ids))==len(set(ids))==len(ids)>0
gen=set()
warnings=[]
for c in cases:
 p=c['id']
 images={}
 for side in ['src','gen']:
  files=sorted((D/side/p).glob('*.png'))
  assert len(files)==c['pages']
  hashes=[]
  for j,f in enumerate(files,1):
   hashes.append(hashlib.sha256(f.read_bytes()).digest())
   images[side,j]=Image.open(f).convert('RGB')
   img=images[side,j]
   assert (img.width>img.height)==bool(c.get('landscape')),(f,img.size)
   if side=='gen':assert img.size==images['src',j].size
  if side=='gen':gen.add(tuple(hashes))
 def crop(side,r):
  j,x,y,w,h=r
  im=images[side,j]
  assert min(x,y,w,h)>0 and x+w<=1121 and y+h<=1585
  return im.crop(tuple(round(v) for v in (x*im.width/1120,y*im.height/1584,(x+w)*im.width/1120,(y+h)*im.height/1584)))
 for o in c['changes']:
  for a,b in zip(o['src'],o['gen']):
   u=crop('src',a);v=crop('gen',b)
   if not ImageChops.difference(u,crop('gen',a)).getbbox():warnings.append((p,o['desc'],a[:3]))
   if '세로선 소실' in o['desc'] or '세로 경계선' in o['desc']:
    def ink(im):return sum(v<220 for v in im.convert('L').getdata())
    if ink(u)-ink(v)<u.height*.2:print('line',p,ink(u),ink(v),o['desc'])
assert len(gen)==100
print(len(gen),sum(len(c['changes']) for c in cases),Counter(c['pages'] for c in cases),sum(c['pages']*2 for c in cases))
print('warnings',len(warnings),warnings[:10])
assert not warnings

