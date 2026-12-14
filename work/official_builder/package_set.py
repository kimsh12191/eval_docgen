from pathlib import Path
import json,collections
B=Path(__file__).parent
D=Path('dataset_v3')
cases=json.loads((B/'cases.json').read_text(encoding='utf8'))
cases+=json.loads((B/'extra.json').read_text(encoding='utf8'))
assert len(cases)==100
subs=collections.defaultdict(list)
keys='m1_field m1_schema m1_instance m2_label m2_cell m3_position m3_relation'.split()
for c in cases:
 if c['kind']==1:
  for o in c['changes'][:2]:
   _,x,y,w,h=o['src'][0]
   pos=('상단' if y<528 else '중단' if y<1056 else '하단')+(' 왼쪽' if x<370 else ' 가운데' if x<750 else ' 오른쪽')
   if '세로 경계선' in o['desc']:
    label=o['desc'].split(' 부근의')[0]
    o['desc']=pos+' 표 · '+(label+' 주변 ' if len(label)<14 else '')+'세로 경계선이 사라져 두 칸이 이어짐'
   else:o['desc']=pos+' 표 · '+o['desc']
  a,b=c['changes'][:2]
  if a['desc']==b['desc']:
   for o,direction in zip(sorted([a,b],key=lambda o:o['src'][0][1]),['왼쪽','오른쪽']):
    o['desc']=o['desc'].replace('세로 경계선',direction+' 세로 경계선')
 if c['kind']==1 and '0' in c['keys']:c['group']='M1 + M2 + M3'
 for s in ['all','government' if c['sector']=='정부' else 'hana',['fields','layout','focus_m1','focus_m2','focus_m3','mixed','severe'][c['kind']],f"page_{c['pages']}",c['group'].lower().replace(' + ','_')]+[keys[int(j)] for j in c['keys']]:
  subs[s].append(c['id'])
 if any(o.get('op')=='align' for o in c['changes']):subs['column_align'].append(c['id'])
 if c['kind']>=2:subs['extended'].append(c['id'])
 if c.get('landscape'):subs['landscape'].append(c['id'])
 if any(o['gen'] and o['src'][0][0]!=o['gen'][0][0] for o in c['changes']):subs['cross_page'].append(c['id'])
subs['smoke']=['P0001','P0016','P0021','P0034','P0041','P0054','P0057','P0100']
(D/'subsets').mkdir(exist_ok=True)
for key,v in subs.items():(D/'subsets'/f'{key}.txt').write_text(''.join(s+'\n' for s in v),encoding='utf8')
labels=['M1 필드','M1 관계','M1 기록','M2 라벨','M2 셀','M3 위치','M3 배치']
view=Path('work/v2_builder/view.html').read_text(encoding='utf8').replace('V2','V3').replace('180쌍','100쌍').replace('합성 서식 15종','정부 14종 · 하나은행 18종').replace(' / 180',' / 100').replace('12개 변형 유형','전체 변형 유형').replace("['경미','중간','복잡','심각']","['경미','중간','복잡']").replace("cur.type+'　·　'+cur.group+'　·　'+cur.size","cur.sector+' · '+cur.template+' · '+cur.group").replace('c.id,c.form','c.id,c.template,c.form').replace('ID · 서식명 · 변경 내용 검색','정부 / 하나은행 / 서식 검색').replace('항목별 예상 반응','항목별 예상 반응').replace('</style>', 'h1{font-size:16px;line-height:1.3;overflow-wrap:anywhere}.bar .nav{flex-shrink:0}.paper img{height:100%;width:100%}</style>')
view=view.replace("[[1,'1쪽'],[2,'2쪽']]","[1,2,3,5,9].map(n=>[n,n+'쪽'])")
view=view.replace('style="width:\'+zoom', '''style="aspect-ratio:'+ (cur.landscape?'1.414':'0.707') +';width:'+zoom''')
view=view.replace('y/1120*v.clientWidth*zoom','y/1584*v.querySelector(".paper").clientHeight')
view=view.replace('cur.sector+','cur.type+" · "+cur.sector+').replace('id="query"','id="query"').replace("c.id,c.template","c.id,c.kind>=2?'추가분':'기존',c.template")
view=view.replace('</style>', 'h1{max-height:43px;overflow:auto}.bar{min-height:84px}.nav{white-space:nowrap}#pages{flex-wrap:wrap}.tools{flex-wrap:wrap}#pages button{padding:4px 6px}#caption{font-size:12px}</style>')
view=view.replace('let list=[]','let part=0,list=[]').replace('focus=n;const c=', 'focus=n;part=0;const c=')
view=view.replace('const chosen=cur.changes[focus];', '''const raw=cur.changes[focus];
 const split=raw&&new Set(raw.gen.map(r=>r[0])).size>1;
 const chosen=split?{src:[raw.src[part]],gen:[raw.gen[part]]}:raw;
 if(split){
  $('pages').innerHTML=raw.gen.map((r,j)=>'<button data-part="'+j+'" class="'+(part===j?'active':'')+'">값 '+(j+1)+' → '+r[0]+'쪽</button>').join('');
  $('pages').querySelectorAll('[data-part]').forEach(btn=>btn.onclick=()=>{part=+btn.dataset.part;draw()})
 }else ''')
view=view.replace("c.gen[0][0]+'쪽'","[...new Set(c.gen.map(r=>r[0]))].join('·')+'쪽'")
view=view.replace("c.kind>=2?'추가분':'기존'","c.kind>=2?'추가분':'기존',c.landscape?'가로형':'세로형',c.changes.some(o=>o.src[0][0]!==o.gen[0][0])?'쪽 이동':''")
view=view.replace('정부 / 하나은행 / 서식 검색','추가분 · 가로형 · 쪽 이동 검색')
data=dict(cases=cases,types=[c['type'] for c in [cases[0],cases[1],*cases[40:45]]],labels=labels)
(D/'comparison.html').write_text(view.replace('__DATA__',json.dumps(data,ensure_ascii=False).replace('<','\\u003c')),encoding='utf8')
print({k:len(v) for k,v in subs.items()})
