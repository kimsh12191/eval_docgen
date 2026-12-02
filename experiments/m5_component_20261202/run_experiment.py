"""Authored controlled HTML fixtures; render to PNG and inspect PDF text geometry. Not a VLM reader."""
import copy, html, itertools, json, math, shutil
from pathlib import Path
import fitz
from weasyprint import HTML
from PIL import Image
from m5_component_diversity import pair, summarize, eligibility, AXES
P=Path(__file__).resolve().parent
F=P/'fixtures';F.mkdir(exist_ok=True)
W,H=1000,650
FIELDS=['address','rrn','phone','name']
LABEL={'address':'주소','rrn':'주민등록번호','phone':'전화번호','name':'성명','signature':'서명'}
ROLES={'landlord':'임대인','tenant':'임차인'}
def values(id):
 n={'landlord:1':1,'tenant:1':2,'landlord:2':3}[id]
 return {'address':f'가상주소 {n}','rrn':f'000000-000000{n}','phone':f'010-0000-000{n}','name':f'가상인 {n}','signature':'(인)'}
def dump(path,obj):Path(path).write_text(json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
def norm(b):return [100*b[0]/W,100*b[1]/H,100*b[2]/W,100*b[3]/H]
def transform(b,x):
 a,c,A,C=b;u,v,U,V=x
 return [a+(A-a)*u,c+(C-c)*v,a+(A-a)*U,c+(C-c)*V]
def make_slots(kind):
 s={}
 def add(k,b):s[k]=b
 def field(f,l,v):add(f+'.label',l);add(f+'.value',v)
 def vert(x1,x2,x3,y0,y1,order=FIELDS):
  for i,f in enumerate(order):
   a=y0+(y1-y0)*i/len(order);b=y0+(y1-y0)*(i+1)/len(order);field(f,[x1,a,x2,b],[x2,a,x3,b])
 if kind in ('vertical','reorder','signed_right','signed_bottom','signed_inline'):
  r=.16;end=.83 if kind=='signed_right' else 1;h=.80 if kind=='signed_bottom' else 1
  add('role',[0,0,r,1]);vert(r,r+(end-r)*.42,end,0,h,['name','phone','rrn','address'] if kind=='reorder' else FIELDS)
  if kind=='signed_right':add('signature',[end,0,1,1])
  if kind=='signed_bottom':field('signature',[r,h,.51,1],[.51,h,1,1]);s['signature']=s.pop('signature.value')
  if kind=='signed_inline':
   b=s['name.value'];s['name.value']=[b[0],b[1],.82,b[3]];add('signature',[.82,b[1],1,b[3]])
 elif kind in ('header','left_header'):
  left=.15 if kind=='left_header' else 0;top=0 if kind=='left_header' else .30
  add('role',[0,0,left,1] if left else [0,0,1,top]);mid=top+(1-top)*.48
  for i,f in enumerate(FIELDS):
   x=left+(1-left)*i/4;X=left+(1-left)*(i+1)/4;field(f,[x,top,X,mid],[x,mid,X,1])
 elif kind in ('inline','implicit_name'):
  add('role',[0,0,.11,1]);order=['name','rrn','phone','address'];ws=[.21,.25,.24,.19];x=.11
  for f,w in zip(order,ws):
   if f=='name' and kind=='implicit_name':add(f+'.value',[x,0,x+w,1])
   else:field(f,[x,0,x+w*.43,1],[x+w*.43,0,x+w,1])
   x+=w
 elif kind=='two_by_two':
  add('role',[0,0,.14,1])
  for i,f in enumerate(['address','rrn','phone','name']):
   x=.14+(i%2)*.43;y=(i//2)*.5;field(f,[x,y,x+.18,y+.5],[x+.18,y,x+.43,y+.5])
 elif kind=='wide_address':
  add('role',[0,0,.14,1]);field('address',[.14,0,.29,.5],[.29,0,1,.5]);x=.14
  for f,w in zip(['phone','name','rrn'],[.30,.24,.32]):
   field(f,[x,.5,x+w*.40,1],[x+w*.40,.5,x+w,1]);x+=w
 else:raise ValueError(kind)
 return s

def card(id,kind,b):
 role=id.split(':')[0];return {'id':id,'type':role,'page':1,'bbox':norm(b),'anchors':{k:norm(transform(b,a)) for k,a in make_slots(kind).items()}}
def pix(b):return [b[0]*W/100,b[1]*H/100,b[2]*W/100,b[3]*H/100]
def text_for(c,key):
 if key=='role':return ROLES[c['type']]
 if key=='signature':return '(인)'
 f,k=key.split('.');return LABEL[f] if k=='label' else values(c['id'])[f]
def cssbox(b):
 x,y,X,Y=pix(b);return f'left:{x:.5f}px;top:{y:.5f}px;width:{X-x:.5f}px;height:{Y-y:.5f}px'
def render_fixture(name,components,input_id,*,style=False,defect=None,unknown=False):
 d=F/name;d.mkdir(exist_ok=True);cs=copy.deepcopy(components)
 if defect=='drop_field':
  cs[0]['anchors'].pop('phone.value');cs[0]['anchors'].pop('phone.label')
 if defect=='drop_signature':cs[0]['anchors'].pop('signature')
 if defect=='drop_component':cs.pop()
 parts=[];expected=[]
 for c in cs:
  parts.append(f'<div class="outline" style="{cssbox(c["bbox"])}"></div>')
  for k,b in c['anchors'].items():
   intended=text_for(c,k);shown=intended
   if defect=='wrong_values' and c is cs[0] and k in ('name.value','address.value'):
    shown=text_for(c,'address.value' if k=='name.value' else 'name.value')
   cls='label' if k.endswith('.label') or k=='role' else 'value'
   if defect=='clip' and c is cs[0] and k=='rrn.value':cls+=' clip'
   parts.append(f'<div class="slot {cls}" style="{cssbox(b)}">{html.escape(shown)}</div>')
   expected.append((c['id'],k,intended,b,shown))
 text=f'''<!doctype html><html lang="ko"><head><meta charset="utf-8"><style>
 @page{{size:{W}px {H}px;margin:0}}*{{box-sizing:border-box}}body{{margin:0;font-family:'Noto Sans CJK KR',sans-serif;font-size:11px;color:{'#153e66' if style else '#19212c'};}}
 .outline,.slot{{position:absolute;border:1px solid {'#7e9ab7' if style else '#364152'};}}
 .slot{{display:flex;align-items:center;justify-content:center;white-space:nowrap;font-size:{10 if style else 11}px;line-height:1.2;}}
 .label{{background:{'#e7f1f9' if style else '#edf0f3'};font-weight:500;}}.value{{background:white;}}.clip{{overflow:hidden;padding-right:40px;justify-content:flex-end;}}.clip::after{{content:'';position:absolute;right:0;top:0;height:100%;width:60%;background:white;}}.title{{position:absolute;top:18px;left:40px;font-size:17px;font-weight:bold;}}
 </style></head><body><div class="title">임대차계약 · 구조 대조용 가상 서식</div>{''.join(parts)}</body></html>'''
 (d/'generated.html').write_text(text,encoding='utf-8')
 pdf=HTML(string=text).write_pdf();doc=fitz.open(stream=pdf,filetype='pdf');assert len(doc)==1
 page=doc[0];page.get_pixmap(matrix=fitz.Matrix(4/3,4/3),alpha=False).save(d/'generated.png')
 # Independent text layer location check against the expected field bindings. This is not OCR or VLM.
 failures=[]
 for id,k,t,b,shown in expected:
  x,y,X,Y=[v*.75 for v in pix(b)];hits=page.search_for(t)
  ok=any(h.x0>=x-1.5 and h.y0>=y-1.5 and h.x1<=X+1.5 and h.y1<=Y+1.5 for h in hits)
  if not ok:failures.append({'component':id,'anchor':k,'expected':t,'rendered':shown,'reason':'expected text not contained in assigned rendered slot'})
 if defect=='clip':failures.append({'component':cs[0]['id'],'anchor':'rrn.value','reason':'authored opaque cover visibly obscures value; text layer alone cannot detect cover'})
 damage={cs[0]['id']:'confirmed opaque cover over resident-number value'} if defect=='clip' else {}
 audit={'fields':'fail' if defect in ('drop_field','drop_component','drop_signature') else 'pass','values':'fail' if defect=='wrong_values' else 'pass','annotation':'fail' if defect in ('drop_field','drop_component','drop_signature','wrong_values') else 'pass','render':'fail' if defect=='clip' or (failures and defect!='wrong_values') else 'pass','evidence':'authored frozen field/value map; PyMuPDF text containment check; explicit visible occlusion control (not independent VLM)'}
 c={'id':name,'input_id':input_id,'page_count':1,'complete':not unknown,'components':cs,'audit':audit,'damage':damage,'render_failures':failures,'fixture':f'fixtures/{name}/generated.png','html':f'fixtures/{name}/generated.html','defect':defect}
 dump(d/'read.json',c);return c

def schema(signed=False):
 required=['role']+[f+'.value' for f in FIELDS]+(['signature'] if signed else [])
 optional=[f+'.label' for f in FIELDS]+(['signature.label'] if signed else [])
 return {r:{'required':required,'optional':optional} for r in ROLES}
def group(name,cs,contracts,signed=False,mode='fixed_input'):
 return {'family_id':name,'mode':mode,'schema':schema(signed),'contracts':contracts,'candidates':cs}
def build():
 L='landlord:1';T='tenant:1';L2='landlord:2';one={L:'landlord'};two={L:'landlord',T:'tenant'};three={**two,L2:'landlord'}
 single=(60,80,560,320);wide=(60,80,940,230);base=card(L,'vertical',single)
 U=[]
 for n,k,b in [('vertical','vertical',single),('copy','vertical',single),('style','vertical',single),('reorder','reorder',single),('header','header',wide),('inline','inline',wide),('implicit_name','implicit_name',wide),('two_by_two','two_by_two',wide),('wide_address','wide_address',wide),('left_header','left_header',wide),('translate','vertical',(350,310,850,550)),('resize','vertical',(60,80,700,390))]:
  U.append(render_fixture('u_'+n,[card(L,k,b)],'one',style=n=='style'))
 for defect in ('drop_field','wrong_values','clip'):
  U.append(render_fixture('u_bad_'+defect,[base],'one',defect=defect))
 U.append(render_fixture('u_unknown',[base],'one',unknown=True))
 S=[render_fixture('s_'+k,[card(L,k,single)],'one_signed') for k in ('signed_right','signed_bottom','signed_inline')]
 S.append(render_fixture('s_bad_drop_signature',[card(L,'signed_right',single)],'one_signed',defect='drop_signature'))
 a=(60,80,460,250);b=(540,80,940,250);v=(60,330,460,500)
 A=card(L,'signed_right',a);B=card(T,'signed_right',b);V=card(T,'signed_right',v)
 P2=[render_fixture('p_horizontal',[A,B],'two_signed'),render_fixture('p_vertical',[A,V],'two_signed'),render_fixture('p_role_swap',[card(L,'signed_right',b),card(T,'signed_right',a)],'two_signed'),render_fixture('p_local_change',[card(L,'signed_bottom',a),B],'two_signed'),render_fixture('p_translate',[card(L,'signed_right',(60,320,460,490)),card(T,'signed_right',(540,320,940,490))],'two_signed'),render_fixture('p_bad_missing',[A,B],'two_signed',defect='drop_component')]
 C=[render_fixture('c_one',[A],'count_one'),render_fixture('c_two',[A,B],'count_two'),render_fixture('c_three',[A,B,card(L2,'signed_right',v)],'count_three')]
 return [group('unsigned',U,{'one':one}),group('signature',S,{'one_signed':one},True),group('paired',P2,{'two_signed':two},True),group('counts',C,{'count_one':one,'count_two':two,'count_three':three},True,'family_count')]

def experiment(groups):
 results={};allrows=[];checks=[]
 def check(name,ok):checks.append({'name':name,'pass':bool(ok)})
 for g in groups:
  r=summarize(g);results[g['family_id']]=r;ref=g['candidates'][0]
  for c in g['candidates']:
   q=pair(ref,c);st=r['eligibility'][c['id']]['state'];allrows.append({'group':g['family_id'],'base':ref['id'],'candidate':c['id'],'state':st,**{k:q[k] for k in AXES},'reasons':r['eligibility'][c['id']]['reasons']})
   expected='rejected' if c['defect'] else 'unverified' if not c['complete'] else 'eligible'
   check('eligibility '+c['id'],st==expected)
 R={r['candidate']:r for r in allrows}
 def near(a,b):return abs(a-b)<1e-9
 for n in ('u_vertical','u_copy','u_style'):
  check(n+' no change',all(near(R[n][k],0) for k in AXES[:3]))
 for n in ('u_reorder','u_header','u_inline','u_implicit_name','u_two_by_two','u_wide_address','u_left_header','s_signed_bottom','s_signed_inline'):
  check(n+' local variation',R[n]['local_pattern']>.1)
 for n in ('u_translate','u_resize'):
  check(n+' isolated placement',near(R[n]['local_pattern'],0) and R[n]['placement']>.1)
 check('field order change same external box',near(R['u_reorder']['placement'],0))
 for n in ('p_vertical','p_role_swap'):
  check(n+' relation response',near(R[n]['relation'],1) and near(R[n]['local_pattern'],0) and R[n]['placement']>.1)
 check('whole group translation preserves relation',near(R['p_translate']['relation'],0) and R['p_translate']['placement']>.1)
 check('local change only',R['p_local_change']['local_pattern']>.1 and near(R['p_local_change']['placement'],0) and near(R['p_local_change']['relation'],0))
 check('intentional one to two',near(R['c_two']['inventory'],.5));check('intentional one to three',near(R['c_three']['inventory'],2/3))
 check('same physical layout wrong values not diversity',near(R['u_bad_wrong_values']['local_pattern'],0) and R['u_bad_wrong_values']['state']=='rejected')
 check('unknown not diversity',R['u_unknown']['local_pattern'] is None and R['u_unknown']['state']=='unverified')
 check('single component relation N/A',R['u_vertical']['relation'] is None)
 # Five-element sets, local diversity held distinct from placement. Cloned IDs represent multiplicities.
 u=groups[0];lookup={c['id']:c for c in u['candidates']};sets={}
 for n,ids in {'copies':['u_vertical']*5,'mixed':['u_vertical']*3+['u_header','u_two_by_two'],'varied':['u_vertical','u_reorder','u_header','u_inline','u_two_by_two']}.items():
  sub=copy.deepcopy(u);sub['candidates']=[{**copy.deepcopy(lookup[k]),'id':f'{i}:{k}'} for i,k in enumerate(ids)];sets[n]=summarize(sub)
 a,b,c=[sets[n]['axes']['local_pattern'] for n in ('copies','mixed','varied')]
 check('set duplicate fraction',a['exact_duplicate_fraction']==1 and b['exact_duplicate_fraction']==.6 and c['exact_duplicate_fraction']==0)
 check('set nearest diversity ordering',a['mean_nearest']<b['mean_nearest']<c['mean_nearest'])
 check('set pairwise diversity ordering',a['mean_pairwise']<b['mean_pairwise']<c['mean_pairwise'])
 dump(P/'groups.json',groups);dump(P/'results.json',{'groups':results,'pairs_to_baseline':allrows,'sets':sets,'checks':checks})
 for r in allrows:print(r['candidate'],r['state'],*[None if r[k] is None else round(r[k],4) for k in AXES])
 print('checks',sum(x['pass'] for x in checks),'/',len(checks));print('failed:',[x['name'] for x in checks if not x['pass']]);print('set local',[(k,v['axes']['local_pattern']) for k,v in sets.items()])
 return checks
if __name__=='__main__':
 checks=experiment(build());raise SystemExit(0 if all(x['pass'] for x in checks) else 1)
