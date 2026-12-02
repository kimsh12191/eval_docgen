"""Synthetic controls. Draw known tables with stdlib or optionally render authored HTML."""
import argparse,json,struct,zlib,unittest,sys
from pathlib import Path
from score_m4 import score
from render import render
from build_report import build
ROOT=Path(__file__).resolve().parents[1]
def write(p,v):p.write_text(json.dumps(v,indent=2),encoding='utf-8')
def cells(t):
 g=t['grid'];x=t['x_edges'];y=t['y_edges'];seen={}
 for i,row in enumerate(g):
  for j,v in enumerate(row):seen.setdefault(v,[]).append((i,j))
 for v,pts in seen.items():
  r=min(i for i,j in pts);c=min(j for i,j in pts);R=max(i for i,j in pts)+1;C=max(j for i,j in pts)+1
  yield v,x[c],y[r],x[C],y[R]
def markup(t,damage):
 rects=''.join(f'<div style="position:absolute;left:{x}px;top:{y}px;width:{X-x}px;height:{Y-y}px;border:1px solid #64748b;padding:8px;box-sizing:border-box">{v}</div>' for v,x,y,X,Y in cells(t))
 cover='<div style="position:absolute;left:450px;top:90px;width:150px;height:400px;background:white"></div>' if damage else ''
 return '<!doctype html><html><head><meta charset="utf-8"></head><body style="margin:0;font-family:Arial"><h2 style="margin:20px">Synthetic control</h2>'+rects+cover+'</body></html>'
def png(path,t,damage=False):
 W,H=600,600;pix=bytearray([255])*(W*H)
 def line(x,y,X,Y,v=90):
  for r in range(max(0,y),min(H,Y)):
   for c in range(max(0,x),min(W,X)):pix[r*W+c]=v
 for v,x,y,X,Y in cells(t):
  line(x,y,X,y+2);line(x,Y-2,X,Y);line(x,y,x+2,Y);line(X-2,y,X,Y)
  # Simple visual marks. These are synthetic schematic PNGs, not Chromium screenshots.
  for k in range(3):line(x+12,y+14+k*6,min(X-4,x+42),y+17+k*6,140)
 if damage:line(450,90,600,490,255)
 def chunk(k,d):return struct.pack('>I',len(d))+k+d+struct.pack('>I',zlib.crc32(k+d)&0xffffffff)
 raw=b''.join(b'\0'+pix[i*W:(i+1)*W] for i in range(H))
 path.write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',W,H,8,0,0,0,0))+chunk(b'IDAT',zlib.compress(raw))+chunk(b'IEND',b''))
def doc(t=None,unknown=False):
 return {'complete':True,'tables':[t] if t else [],'unknown_ids':['details'] if unknown else []}
def main():
 p=argparse.ArgumentParser();p.add_argument('--run',default='output/smoke_test');p.add_argument('--render',action='store_true');p.add_argument('--chromium');a=p.parse_args()
 suite=unittest.defaultTestLoader.discover(str(ROOT/'tests'));res=unittest.TextTestRunner(verbosity=2).run(suite)
 if not res.wasSuccessful():raise SystemExit(1)
 ref={'id':'details','grid':[['a','a','a'],['b','c','d'],['e','f','g']], 'x_edges':[30,210,390,570],'y_edges':[100,160,230,310]}
 wide={**ref,'x_edges':[30,360,440,570]};split={**ref,'grid':[['a','m','n'],['b','c','d'],['e','f','g']]}
 run=Path(a.run);run.mkdir(parents=True,exist_ok=False);cases=[];obs={}
 for name,t,dam in [('01_exact',ref,False),('02_width_shift',wide,False),('03_split',split,False),('04_damage',ref,True)]:
  d=run/name;d.mkdir();(d/'generated.html').write_text(markup(t,dam),encoding='utf-8');(d/'original.html').write_text(markup(ref,False),encoding='utf-8')
  if a.render:
   render(d/'original.html',d/'original.png',600,600,a.chromium);write(d/'render.json',render(d/'generated.html',d/'generated.png',600,600,a.chromium))
  else:png(d/'original.png',ref);png(d/'generated.png',t,dam);write(d/'render.json',{'status':'synthetic_drawing_not_browser'})
  ar=doc(ref);br=doc(None,True) if dam else doc(t);damage={'details':'synthetic cover obscures rightmost cells'} if dam else {}
  write(d/'original_grid.json',ar);write(d/'generated_grid.json',br);write(d/'damage.json',damage)
  s=score(ar,br,damage);write(d/'scores.json',s);e=s['effective'];obs[name]=(e['topology']['score'],e['geometry']['score'])
  cases.append({'id':name,'source_name':'Synthetic control','original':name+'/original.png','generated':name+'/generated.png','html':name+'/generated.html','scores':name+'/scores.json','status':'scored'})
 assert obs['01_exact']==(1,1),obs
 assert obs['02_width_shift'][0]==1 and obs['02_width_shift'][1]<.95,obs
 assert obs['03_split'][0]<1,obs
 assert obs['04_damage']==(0,0),obs
 write(run/'experiment.json',{'cases':cases,'intent':'synthetic_control','generator_model':'authored fixture','reader_model':'known grid; no VLM'})
 build(run,run/'report.html');print(json.dumps(obs,indent=2));print(f'PASS: {res.testsRun} unit tests, 4 synthetic controls. {run}/report.html')
if __name__=='__main__':main()
