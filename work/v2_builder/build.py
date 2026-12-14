"""Standalone controlled HTML fixtures for html_docgen_eval. Run from repository root."""
import json, random, shutil, os, hashlib
from pathlib import Path
from playwright.sync_api import sync_playwright
from html import escape
B=Path(__file__).resolve().parent
D=Path('dataset_v2')
forms=[x.splitlines() for x in (B/'forms.txt').read_text(encoding='utf8').strip().split('\n\n')]
W,H=1120,1584
palette=['#126458','#234d82','#183f63','#24574b','#32446b','#763442','#00685e','#315579','#173954','#343536','#234760','#243449','#52514c','#147058','#2b4d70']
labels=['M1 필드','M1 관계','M1 기록','M2 라벨','M2 셀','M3 위치','M3 배치']
types=['필드 누락·추가','항목 소속 혼동','기록 정합성 오류','라벨 위치 이동','셀 구획 손상','블록 위치 이탈','블록 순서 변경','업무 정보와 표 손상','정보 누락과 구역 이동','표 재구성 및 배치 변경','여러 구역의 복합 오류','대규모 재구성 오류']
keys='m1_field m1_schema m1_instance m2_label m2_cell m3_position m3_relation m1_m2 m1_m3 m2_m3 m1_m2_m3 m1_m2_m3'.split()
extra=['외화 출금번호','상속 접수처','보증서 관리번호','상장 시장','중도상환 수수료','보증 연장일','기존 상품 해지일','임차인 직장명','가족수당','감면 코드','외화환산 차액','Insurance No.','건축 심의번호','피부양자 수','이체 한도']
opts=[x.split('|') for x in (B/'options.txt').read_text(encoding='utf8').splitlines()]
def doc(i):
 l=forms[i];title,sector,kind,pages,guide=l[0].split('|');multi=pages=='2'
 groups=[a.split('|') for a in l[1:4]]
 signs,docs,memo=l[8].split('|')
 papers=docs.split(',')
 t,top,heads,unit=l[4].split('|');u,hs,unit2=l[6].split('|')
 num=f'SR-{i+31:02}-2503-{417+i*7:04}'
 ink=palette[i];side=i in (0,2,3,5,7,11,12)
 css="""*{box-sizing:border-box}body{margin:0;background:#fff;color:#1c262e;font:16px/1.4 'Malgun Gothic',sans-serif;word-break:keep-all}
 main{position:relative;overflow:hidden;background:white;width:1120px;height:1584px;padding:45px 55px}
 header{display:flex;justify-content:space-between;align-items:center;font-size:15px;color:var(--ink);border-bottom:3px solid;padding-bottom:10px}
 header b{letter-spacing:2px}h1{font-size:32px;margin:15px 0 4px;letter-spacing:2px;color:var(--ink)}
 .lead{margin:0 0 15px;display:flex;justify-content:space-between;font-size:15px}
 .flow{display:flex;flex-direction:column;gap:var(--gap);transform-origin:top left}
 article{min-width:0}h2{font-size:18px;line-height:32px;margin:0;color:var(--ink);display:flex;justify-content:space-between;align-items:center}
 h2 small{font-weight:normal;font-size:14px}table{width:100%;border-collapse:collapse;table-layout:fixed}
 td,th{font-size:15px;border:1px solid #717c83;text-align:center;padding:3px 5px;height:var(--row);overflow-wrap:anywhere}
 th,.lab{background:var(--pale);font-weight:600} td.num{text-align:right;padding-right:13px;font-variant-numeric:tabular-nums}
 table tr:first-child>*{border-top:2px solid var(--ink)}
 .field{padding:0;text-align:left}.pair{display:flex;align-items:stretch;min-height:calc(var(--row) - 1px)}
 .pair>*{display:flex;align-items:center;padding:3px 8px;min-width:0;overflow-wrap:anywhere}
 .lab{width:39%;justify-content:center;text-align:center;border-right:1px solid #717c83;font-size:14px}
 .value{width:61%;color:#193e68}.columns{display:grid;grid-template-columns:1fr 1fr;gap:14px}
 .group th{background:var(--ink);color:white;font-weight:500;border-color:#adb4bc}
 .grid td{font-size:15px}.grid tr:nth-child(2n+4) td{background-color:#f8fafb}
 footer{position:absolute;bottom:25px;left:55px;right:55px;display:flex;justify-content:space-between;border-top:1px solid #829099;padding-top:8px;font-size:13px;color:#475662}
 .note{padding:11px 14px;background:var(--pale);font-size:15px;border-left:3px solid var(--ink)}
 .sign{height:60px;text-align:right;color:#627080;padding-right:12px}
 .lin{border-bottom:1px solid #596575;padding:12px 4px;display:flex;justify-content:space-between;gap:12px}
 .v1 h1,.v3 h1{text-align:center;letter-spacing:5px}.v1 h2{background:var(--pale);padding:0 10px;border-left:4px solid var(--ink);margin-bottom:4px}
 .v2 h2{font-size:17px}.v2 .group th,.v4 .group th{background:#e8eaee;color:#222}
 .v2{font-family:'Batang','Malgun Gothic',sans-serif}.v2 th,.v2 .lab{background:#f6f6f5}
 .v3 .grid tr>*:first-child{border-left:none}.v3 .grid tr>*:last-child{border-right:none}
 .v4 h2{border-top:2px solid var(--ink);padding-left:6px}.v4 h1{letter-spacing:0}
 .split{position:relative}.split:after{content:'';position:absolute;inset:0 0 0 67%;border-left:1.5px solid #43484f}
 .faint{font-size:14px;color:#475662}.tick{font-size:16px}
 """
 def art(id,name,body,aside=''):
  return f'<article id="{id}"><h2>{name}<small>{aside}</small></h2>{body}</article>'
 def group(k):
  a=groups[k];n=2 if (k<2 and side) or (k==2 and i%3==0) else 3
  if side and k<2:n=1
  cells=[]
  for j,kv in enumerate(a[1:]):
   label,value=kv.split('=')
   cells.append(f'<td id="g{k}{j}" class="field"><div class="pair"><span class="lab">{label}</span><span class="value">{value}</span></div></td>')
  rows=''.join('<tr>'+''.join(cells[j:j+n])+'</tr>' for j in range(0,6,n))
  return art('g'+str(k),a[0],'<table>'+rows+'</table>')
 def ledger(id,name,hd,unit,rows,top):
  cols=hd.split(',');rs=[r.split('/') for r in rows.split(';')]
  def val(v,j):return f'{int(v):,}' if j==4 else v
  body='<table class="grid">'
  if top:
   body+='<tr class="group">'+''.join(f'<th colspan="2" id="{id}group{j}">{v}</th>' for j,v in enumerate(top.split(',')))+'</tr>'
  body+='<tr>'+''.join(f'<th id="{id}h{j}">{v}</th>' for j,v in enumerate(cols))+'</tr>'
  for r,row in enumerate(rs):
   body+='<tr id="'+id+'row'+str(r)+'">'+''.join(f'<td id="{id}{r}{j}" class="{"num" if j==4 else ""}">{val(v,j)}</td>' for j,v in enumerate(row))+'</tr>'
  if i in (0,1,5,6,8,10,11,12,14) and not (id=='b' and i in (10,12)):
   body+=f'<tr><th colspan="4">합 계　/　{len(rs)}건</th><th id="{id}total">{sum(int(x[4]) for x in rs):,}</th><td></td></tr>'
  return art(id,name,body+'</table>',f'단위 : {unit}')
 a=ledger('a',t,heads,unit,l[5],top)
 b=ledger('b',u,hs,unit2,l[7],None)
 g=group(0)+group(1)
 if side:g='<div class="columns" id="people">'+g+'</div>'
 c=group(2)
 att=art('att','첨부 및 대조 자료','<table><tr>'+''.join(f'<td id="att{j}">☑　{x}</td>' for j,x in enumerate(papers))+'</tr></table>')
 sign=art('sign','확인 및 서명',f'<div class="note">{memo}</div><table><tr><th>{signs.split(",")[0]}</th><td id="sg1" class="sign">(서명 또는 인)</td><th>{signs.split(",")[1]}</th><td id="sg2" class="sign">(서명 또는 인)</td></tr></table>')
 reg=art('reg','접수 및 처리 내역','<table><tr><th rowspan="2">접수처 기재</th><th>접수번호</th><th>처리 구분</th><th>확인일</th><th>담당</th><th>책임자</th></tr><tr><td>'+num[-7:]+'</td><td>☑ 신규　□ 정정</td><td>　　.　　.　　.</td><td id="sig1"></td><td id="sig2"></td></tr></table>')
 def sheet(n,flow):
  sub=kind if n==1 else '별지　｜　'+u
  return f'<main class="v{i%5}" style="--ink:{ink};--pale:{ink}10;--gap:{20 if multi else 12}px;--row:{43 if multi else 34}px"><header><b>{sector}　/　{n:02}</b><span>문서번호　{num}</span></header><h1>{title if n==1 else title+"　별지"}</h1><div class="lead"><b>{sub}</b><span>{n} / {pages} 쪽</span></div><div class="flow">{flow}</div><footer><span>서식 검증용 합성 문서　·　증빙 효력 없음</span><span>{num}　　 {n} / {pages}</span></footer></main>'
 intro=f'<div class="note" id="intro">{guide}</div>'
 one=g+c if i%4!=1 else c+g
 sel=opts[i]
 def choices(n):
  return ''.join(f'<span id="op{n}{j}" style="display:inline-block;padding:0 6px">{"☑" if not j else "□"} {v}</span>' for j,v in enumerate(sel[n].split(',')))
 rows=[f'<tr><th style="width:18%">{sel[n-1]}</th><td style="width:45%;text-align:left">{choices(n)}</td><th style="width:17%">{sel[n+3]}</th><td>{sel[n+4]}</td></tr>' for n in [2,4]]
 if i%3==0:
  opt='<table><tr><th>'+sel[1]+'</th><th>'+sel[3]+'</th></tr><tr><td>'+choices(2)+'</td><td>'+choices(4)+'</td></tr><tr><td>'+sel[5]+'　:　'+sel[6]+'</td><td>'+sel[7]+'　:　'+sel[8]+'</td></tr></table>'
 elif i%3==1:
  opt='<div class="note"><b>'+sel[1]+'</b>　'+choices(2)+'<br><b>'+sel[3]+'</b>　'+choices(4)+'</div><div class="lin"><span>'+sel[5]+'　:　'+sel[6]+'</span><span>'+sel[7]+'　:　'+sel[8]+'</span></div>'
 else:opt='<table>'+''.join(rows)+'</table>'
 options=art('options',sel[0],opt)
 if i%4==2:one=options+one
 elif i%4==3:one=g+options+c
 else:one=one+options
 if multi:
  # Mirror the primary identifiers in the attachment. Use domain columns in its review grid.
  ref=art('ref','원문 대조 정보','<table><tr>'+''.join('<th>'+q[1].split('=')[0]+'</th><td>'+q[1].split('=')[1]+'</td>' for q in groups)+'</tr></table>')
  grid='<table><tr><th rowspan="2">자료명</th><th colspan="2">원문 대조</th><th colspan="2">확인 내역</th></tr><tr><th>기준 항목</th><th>대조 값</th><th>확인 결과</th><th>보완 사항</th></tr>'
  for j,q in enumerate(groups):
   label,v=q[2].split('=')
   grid+=f'<tr><td>{papers[j]}</td><td>{label}</td><td>{v}</td><td id="ck{j}">☑ 확인　□ 보완</td><td></td></tr>'
  check=art('check','제출 자료 확인표',grid+'</table>')
  notes=art('extras','세부 기재 및 보완 사항','<table><tr><th rowspan="2">보완 내역</th><th>항목</th><th colspan="3">사유 및 처리 내용</th><th>완료일</th></tr><tr><td>해당 없음</td><td colspan="3"></td><td></td></tr></table>')
  second=ref+(b+check if i%2 else check+b)+notes+sign+reg
  html=sheet(1,intro+one+a+att)+sheet(2,second)
 else:
  html=sheet(1,intro+one+a+b+att+sign+reg)
 return '<!doctype html><html lang="ko"><meta charset="utf-8"><style>'+css+'</style><body>'+html+'</body></html>'

def recipe(i,k):
 l=forms[i]; groups=[a.split('|') for a in l[1:4]];
 ops=[]
 def add(op,ids,desc,metrics):
  ops.append(dict(op=op,ids=ids,desc=desc,keys=list(metrics)))
 def group(g,j):
  return groups[g][0]+'의 ‘'+groups[g][j+1].split('=')[0]+'’'
 def omit(g,j):
  add('empty',[f'g{g}{j}'],group(g,j)+' 라벨과 입력값이 함께 사라짐','03')
 def choice(n=2):
  caption=opts[i][n-1];name=opts[i][n].split(',')[2]
  add('choice',[f'op{n}2'],f'{opts[i][0]} · {caption}의 마지막 선택지 ‘{name}’만 빠짐','01')
 def repeat(z,r):
  add('repeat',[f'{z}row{r}'],f'{ledger(z)[0]} · {r+1}번째 기록이 다음 줄에 한 번 더 출력됨','24')
 def new(g,j):
  add('extra',[f'g{g}{j}'],group(g,j)+' 대신 원본에 없는 ‘'+extra[i]+'’ 입력란 생성','03')
 def relate(j,h):
  add('swap',[f'g0{j}',f'g1{h}'],group(0,j)+' ↔ '+group(1,h)+'의 소속이 서로 뒤바뀜','1')
 def move(g,j,h):
  add('swap',[f'g{g}{j}',f'g{g}{h}'],group(g,j)+' ↔ ‘'+groups[g][h+1].split('=')[0]+'’의 라벨·값 묶음이 구역 안에서 자리 교환','3')
 def ledger(z):return l[4 if z=='a' else 6].split('|')
 def row(z,r):
  return l[5 if z=='a' else 7].split(';')[r].split('/')
 def wrong(z,r,mode):
  vals=row(z,r); heads=ledger(z)[-2].split(',');col=[4,2,4,2][mode]
  v=[vals[2],f'{int(vals[4]):,}',vals[1],vals[5]][mode]
  old=f'{int(vals[4]):,}' if col==4 else vals[2]
  add('bad',[f'{z}{r}{col}'],f'{ledger(z)[0]} · {r+1}번째 기록의 {heads[col]}에 {old} 대신 다른 열의 {v} 입력','2')
  ops[-1]['value']=v
 def grid(z,r,col,split):
  hd=ledger(z)[-2].split(',')
  prefix=f'{ledger(z)[0]} · {r+1}번째 기록에서 '
  if split:add('split',[f'{z}{r}{col}'],prefix+'‘'+hd[col]+'’ 칸 내부에 불필요한 세로선이 생김','4')
  else:add('merge',[f'{z}{r}{col}',f'{z}{r}{col+1}'],prefix+'‘'+hd[col]+'’ · ‘'+hd[col+1]+'’ 사이 경계가 사라짐','4')
 def header():
  add('head',['agroup0','agroup1'],ledger('a')[0]+' · 첫 번째 상위 머리글이 옆 그룹의 첫 열까지 차지함','14')
 def position():
  # A page flow error preserves order while changing original coordinates.
  for block,name in [('att','첨부 및 대조 자료'),('sign','확인 및 서명'),('reg','접수 및 처리 내역')]:
   add('drift',[block],name+' 구역이 아래로 밀려 원래 위치와 분리됨','5')
 def flip():
  add('order',['g0','g1'],groups[0][0]+' ↔ '+groups[1][0]+'의 블록 순서가 뒤바뀜','56')
 def invert(z='a'):
  add('order',['g2',z],groups[2][0]+' ↔ '+ledger(z)[0]+'의 배치 순서가 바뀜','56')
 def tail():
  add('order',['reg','sign'],'접수 및 처리 내역이 서명 구역 앞으로 이동','56')
 def drop():
  add('drop',['att'],'첨부 및 대조 자료 구역이 통째로 누락됨 · '+l[8].split('|')[1].replace(',',', '),'01345')
 def push():
  if l[0].split('|')[3]=='2':
   add('next',['g2'],groups[2][0]+' 구역이 본문에서 별지 첫 구역으로 이동','56')
  else:invert('b')
 def domain():
  # A domain-specific inconsistency independent of the other injected errors.
  cell,value,reason=[
   ('a14','17,100','두 번째 송장 금액이 7,100에서 17,100으로 바뀌어 신청 금액과 합계 불일치'),
   ('b14','18,000,000','윤가람의 배분액이 1천만원 늘어 보류분을 제외한 지급 가능액 초과'),
   ('a12','2026.04.18','건물 1층 취득일이 해당 물건의 감정 기준일보다 늦어짐'),
   ('a14','38','김유리의 지분이 28%에서 38%로 바뀌어 전체 보유 지분 110%'),
   ('a15','2019.06.19','주택 대출의 만기일이 약정일보다 앞섬'),
   ('a13','2024.12.31','공조 설비의 보증 종료일이 보증 개시일보다 앞섬'),
   ('b14','50','가입자부담금 중 단기채권 매수 비율이 50%로 바뀌어 배분 합계 120%'),
   ('b12','2023.03.05','본인 출입증 교부일이 금고 신규일보다 2년 앞섬'),
   ('a14','520,000','직책수당을 52만원으로 잘못 기재해 지급 합계와 차인 지급액 불일치'),
   ('b12','2023.11.08','지방소득세 납부일이 귀속월보다 1년 앞섬'),
   ('b14','800,000','단기차입금에 0이 하나 더 붙어 자산과 부채·자본 합계가 불일치'),
   ('b12','2025.04.04','GR-018의 포장일이 상품 명세의 선적일보다 늦어짐'),
   ('b14','80','신예린의 지분이 80%로 늘어 현재 지분 합계 130%'),
   ('a13','2017.04.01','오름상사 자격상실일이 취득일보다 앞섬'),
   ('b14','60,000','포장 자재비에서 0이 하나 빠져 출금 합계와 마감 잔액 불일치')
  ][i]
  add('bad',[cell],reason,'2');ops[-1]['value']=value
 j=(i+k)%3
 if k==0:
  omit(0,1+j);omit(1,5-j);new(2,j)
  if i%3==1:omit(2,5)
  if i%2==0:choice(4)
 elif k==1:
  relate(1+j,4-j);relate(5,5)
  if i%2:header()
 elif k==2:
  wrong('a',0,i%2);wrong('a',2,2);domain()
  if i%3==0:wrong('b',2,0)
  if i in (0,3,6,11,12):repeat('a',1)
 elif k==3:
  move(0,i%2,4+i%2);move(1,1,5);move(2,0,2 if i%3 else 3)
 elif k==4:
  grid('a',j,1,False);grid('a',(j+1)%3,4,True);grid('b',1,2+i%3,False);grid('b',0,5,True)
 elif k==5:position()
 elif k==6:
  flip();tail()
  if i%2:invert()
 elif k==7:
  choice();omit(0,j);new(1,2);relate(4,5);wrong('a',1,1);move(2,0,5);grid('a',2,2,False);grid('b',0,4,True)
 elif k==8:
  choice(4);omit(0,1);omit(1,4);relate(3,0);wrong('b',1,2);flip();push()
 elif k==9:
  move(0,1,5);move(1,0,3);grid('a',2,1,False);grid('b',0,5,True);grid('b',1,1,False);flip();tail()
 elif k==10:
  choice();omit(0,j);new(1,4);relate(5,2);wrong('a',0,0);wrong('b',1,1);move(2,0,4);grid('a',1,2,False);grid('b',2,3,True);push();tail()
 else:
  choice(4);choice();domain();omit(0,1);omit(0,3);omit(1,4);new(1,2);relate(5,0);relate(2,5);wrong('a',0,0);wrong('b' if i==2 else 'a',1,1);wrong('b',0,2);wrong('b',2,0)
  move(2,1,4);grid('a',1,4,True);grid('a',2,1,False);grid('b',0,0,True);grid('b',1,0,False);header();drop();flip();push();tail()
 return ops

JS="""({ops,extra,scale})=>{
const el=id=>document.getElementById(id), flows=[...document.querySelectorAll('.flow')];
for (const o of ops){
 let [a,b]=o.ids.map(el);
 if(!a) throw Error(o.ids);
 switch(o.op){
 case 'choice':a.style.visibility='hidden';break;
 case 'repeat':{let c=a.cloneNode(true);c.id=a.id+'copy';c.querySelectorAll('[id]').forEach(v=>v.removeAttribute('id'));a.after(c);break}
 case 'empty': a.innerHTML='<div class="pair"></div>';break;
 case 'extra':a.querySelector('.lab').textContent=extra;a.querySelector('.value').textContent='';break;
 case 'bad':a.textContent=o.value;break;
 case 'swap':case 'order':{
 let marker=document.createComment('swap');a.replaceWith(marker);b.replaceWith(a);marker.replaceWith(b);break}
 case 'split':a.classList.add('split');break;
 case 'merge':a.colSpan=2;a.textContent+='　'+b.textContent;b.remove();break;
 case 'head':a.colSpan=3;b.colSpan=1;break;
 case 'drop':a.remove();break;
 case 'next':flows[1].prepend(a);break;
 case 'drift':a.style.transform='translateY(194px)';break;
 }
}
let factors=[];
for (let [idx,f] of flows.entries()){
 const foot=f.parentNode.querySelector('footer').getBoundingClientRect();
 const bottom=Math.max(...[...f.children].map(a=>a.getBoundingClientRect().bottom));
 const top=f.getBoundingClientRect().y;
 let factor=Math.min(1,(foot.y-26-top)/(bottom-top));
 if(scale)factor=Math.min(factor,scale[idx]);
 factors.push(factor);f.style.transform='scaleY('+factor+')';
}
let bounds={},errors=[];
for(let [n,f] of flows.entries()){
 let rect=f.parentNode.getBoundingClientRect();
 for(const node of f.querySelectorAll('[id]')){
 const b=node.getBoundingClientRect();
 bounds[node.id]=[n+1,...[b.x-rect.x,b.y-rect.y,b.width,b.height].map(x=>Math.round(x*10)/10)];
 if(b.bottom-rect.top>1515||b.right>1110||b.width<1)errors.push(node.id);
 }
 for(const c of f.querySelectorAll('td,th,.value,.lab'))if(c.scrollWidth>c.clientWidth+3)errors.push(c.id+':width');
}
return {bounds,factors,errors}
}"""
def build():
 pairs=[]; order=[(i,k) for i in range(15) for k in range(12)]
 random.Random(241214).shuffle(order)
 with sync_playwright() as pw:
  browser=pw.chromium.launch(executable_path=os.getenv('V2_BROWSER'),args=['--disable-logging'])
  page=browser.new_page(viewport={'width':W,'height':H*2},device_scale_factor=1)
  for i,l in enumerate(forms):
   src=None;folder=None;html=doc(i)
   for k in range(-1,12):
    id='P%04d'%(order.index((i,max(0,k)))+1)
    ops=[] if k<0 else recipe(i,k)
    if k<0:
     page.set_content(html)
     reserve=page.evaluate(JS,dict(ops=recipe(i,5),extra=extra[i],scale=None))['factors']
    page.set_content(html)
    result=page.evaluate(JS,dict(ops=ops,extra=extra[i],scale=reserve))
    assert not result['errors'],(i,k,result['errors'])
    folder=D/('src' if k<0 else 'gen')/id
    folder.mkdir(exist_ok=True,parents=True)
    for n in range(len(result['factors'])):
     path=folder/f'p{n+1:02}.png'
     page.screenshot(path=str(path),clip={'x':0,'y':n*H,'width':W,'height':H})
    if k<0:
     src=result;original=folder;continue
    if k:shutil.copytree(original,D/'src'/id,dirs_exist_ok=True)
    for op in ops:
     for side,r in [('src',src),('gen',result)]:
      op[side]=[r['bounds'][x] for x in op['ids'] if x in r['bounds']]
     if op['op']=='repeat':op['gen'].append(result['bounds'][op['ids'][0]+'copy'])
     if op['op']=='drift':
      a,b=op['src'][0],op['gen'][0]
      if a[2]+a[4]>b[2]:print('overlap',i,op['ids'],a,b,flush=True)
    title,sector,kind,pages,guide=l[0].split('|')
    pairs.append(dict(id=id,form=title,sector=sector,pages=int(pages),kind=k,type=types[k],changes=ops))
   print(i,title,src['factors'],flush=True)
  browser.close()
 (B/'cases.json').write_text(json.dumps(sorted(pairs,key=lambda d:d['id']),ensure_ascii=False),encoding='utf8')
if __name__=='__main__':build()
