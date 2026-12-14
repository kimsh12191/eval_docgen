from pathlib import Path
import sys,json,hashlib,re
from PIL import Image,ImageChops
from collections import Counter,defaultdict
sys.path.insert(0,str(Path.cwd()))
from pipelines.common.pairs import from_dirs,read_ids,select
D=Path('dataset_v2')
data=json.loads((D/'comparison.html').read_text(encoding='utf8').split('id="data">')[1].split('</script>')[0])
cases=data['cases']
assert len(cases)==len(set(c['id'] for c in cases))==180
assert sorted(Counter(c['form'] for c in cases).values())==[12]*15
assert sorted(Counter(c['kind'] for c in cases).values())==[15]*12
pairs=from_dirs(D/'src',D/'gen')
assert len(pairs)==180
for p in (D/'subsets').glob('*.txt'):
 ids=read_ids(p)
 assert len(select(pairs,ids))==len(set(ids))==len(ids)>0
assert read_ids(D/'subsets/all.txt')==[c['id'] for c in cases]
originals=defaultdict(set);allgen=set();warnings=[];bad=[]
def digest(f):return hashlib.sha256(f.read_bytes()).hexdigest()
for c in cases:
 imgs={};hashes=[]
 for side in ['src','gen']:
  pp=sorted((D/side/c['id']).glob('*.png'))
  assert len(pp)==c['pages']
  hashes.append(tuple(map(digest,pp)))
  for j,f in enumerate(pp,1):
   with Image.open(f) as im:
    assert im.size==(1120,1584)
    imgs[side,j]=im.convert('RGB')
    assert imgs[side,j].getextrema()[0][0]<100
 originals[c['form'],any(o['op']=='align' for o in c['changes'])].add(hashes[0])
 assert hashes[0]!=hashes[1] and hashes[1] not in allgen,c['id']
 allgen.add(hashes[1])
 for o in c['changes']:
  assert o['src'] and (o['gen'] or o['op']=='drop')
  for side in ['src','gen']:
   for n,x,y,w,h in o[side]:
    assert n<=c['pages'] and min(x,y,w,h)>0 and x+w<=1121 and y+h<=1585
  if o['op'] in ['order','swap','next','drift']:
   assert o['src']!=o['gen'],(c['id'],o)
  if o['op']=='drift':
   a,b=o['src'][0],o['gen'][0]
   if a[2]+a[4]>b[2]:bad.append((c['id'],o['desc']))
  if o['op'] in ['align','bad','split','merge','choice','empty','extra']:
   def sample(side):
    n,x,y,w,h=o[side][0]
    return imgs[side,n].crop((int(x),int(y),int(x+w),int(y+h))).resize((180,55))
   if not ImageChops.difference(sample('src'),sample('gen')).getbbox(): warnings.append((c['id'],o['desc']))
assert len(originals)==20
assert all(len(v)==1 for v in originals.values())
print('PNG checks complete',len(allgen), 'distinct candidates,',sum(c['pages'] for c in cases)*2,'images')
print('unchanged local edits',warnings[:10],'overlapping shifts',bad[:10])
assert not warnings and not bad
print('types',Counter(c['type'] for c in cases),'total edits',sum(len(c['changes']) for c in cases))

