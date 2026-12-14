([i,k])=>{
scrollTo(0,0)
const pages=[...document.querySelectorAll('section.page')],ops=[],dirty=new Set(),extra={}
const list=(n,q)=>[...pages[n-1].querySelectorAll(q)]
const get=s=>{let [n,index]=s.split('.');return index[0]=='x'?extra[index]:list(n,index.startsWith('v')?'.fv':'.printed')[+index.replace('v','')]}
function rect(e){
 const p=e.closest('section.page'),r=e.getBoundingClientRect(),a=p.getBoundingClientRect()
 return [pages.indexOf(p)+1,r.x-a.x,r.y-a.y,r.width,r.height]
}
const txt=e=>e.textContent.trim().replace(/\s+/g,' ')
const desc=e=>txt(e).slice(0,32)
function log(text,keys,src,gen=src.map(r=>[...r])){
 ops.push({desc:text,keys:[...keys],src,gen})
 for(let r of src)dirty.add(r[0])
}
function fill(key,value){
 let el=get(key);el.textContent=value
 let container=el.closest('.ov,.entry')
 if(container){el.style.fontSize='10px';container.style.justifyContent='center'}
}
function add(key,x,y,w,v){
 let e=document.createElement('div');e.style.cssText='position:absolute;text-align:center;color:#14284b;font:11px/16px Malgun Gothic;white-space:nowrap;left:'+x+'px;top:'+y+'px;width:'+w+'px'
 e.textContent=v;pages[0].append(e);extra['x'+key]=e
}
if(i===0){
 const rows=[
 ['운전자금','운영','4.2','24.02.16','80,000','64,000','27.02.16'],
 ['시설자금','증축','4.5','23.06.10','120,000','96,000','28.06.10'],
 ['한도대출','매입','5.1','25.01.08','50,000','17,500','26.01.08'],
 ['무역금융','수출','4.8','24.11.22','90,000','45,000','26.11.22'],
 ['기업대출','설비','4.3','24.03.12','60,000','36,000','27.03.12']]
 rows.forEach((r,t)=>r.forEach((v,col)=>fill('1.v'+(col*12+t),v)))
}
if(i===1){
 ;['김윤서','정지훈','한채원'].forEach((v,t)=>{fill('2.v'+(5+t),v);fill('2.v'+(11+t),['1987.04.09','1978.11.21','1980.05.06'][t])})
 ;['이서진','박종원','최승호','한지훈'].forEach((v,t)=>{fill('2.v'+(33+t),v);fill('2.v'+(41+t),['1971.04.01','1980.11.03','1979.03.27','1987.07.13'][t])});fill('2.v22','60');fill('2.v23','40');fill('2.v7','');fill('2.v13','')
}
if(i===2){
 ;[['지하1층','주차장','215.50'],['지상1층','근린생활','180.20'],['지상2층','사무소','175.30'],['지상3층','사무소','175.30']].forEach((r,t)=>{
  ;['주',r[0],'철근콘크리트',r[1],r[2]].forEach((v,j)=>add(5*t+j,[90,139,209,331,441][j],451+t*26.5,[37,64,117,103,98][j],v))
 })
}
if(i===3){
 fill('1.v5','36,000,000')
 add(0,329,392,87,'15,700,000');add(1,629,392,88,'51,700,000');add(2,329,309,87,'새봄상사')
}
if(i===5){fill('1.v3','서울시 서초구 반포동');fill('1.v4','경기도 성남시 분당구');fill('2.v2','주소 변경 신고')}
if(i===6){
 add(0,144,292,58,'7층');add(1,204,292,122,'철근콘크리트');add(2,332,292,100,'아파트')
 ;[['1층','계단실','10.25'],['지하1층','주차장','24.18']].forEach((r,t)=>r.forEach((v,j)=>add(3+3*t+j,[143,333,447][j],416+31*t,[60,100,94][j],v)))
}
if(i===7){
 add(0,84,354,49,'대');add(1,139,354,69,'482.7');add(2,242,354,176,'분할');add(3,503,354,140,'2019. 04. 16.')
 add(4,503,378,140,'매매');add(5,84,402,49,'대');add(6,139,402,69,'396.5');add(7,242,402,176,'일부 도로 편입')
}
if(i===9){['김규현','이선아','서준영'].forEach((v,t)=>{fill('2.v'+(11+t*2),v);fill('2.v'+(23+t*2),[40,35,25][t])})}
if(i===10){fill('1.v1','서울시 서초구 반포동');fill('1.v2','서울시 동작구 사당동');fill('1.v4','서울시 금천구 독산동');fill('1.v3','180')}
for(const el of document.querySelectorAll('.ov:not(.hid) .fv,.entry .fv')){
 const box=el.closest('.entry,.ov')
 el.style.transformOrigin='left center';el.style.transform='none'
 const cap=Math.max(7,Math.min(13,box.clientHeight*.72))
 if(parseFloat(getComputedStyle(el).fontSize)>cap)el.style.fontSize=cap+'px'
 const w=box.clientWidth-5
 if(el.offsetWidth>w&&w>0)el.style.transform='scaleX('+w/el.offsetWidth+')'
}
if(k<0)return {}
function omit(keys,desc,tags='03'){
 const els=keys.split(' ').map(get)
 log(desc,tags,els.map(rect));els.forEach(e=>e.style.visibility='hidden')
}
function change(key,v,title,tags='2'){
 const e=get(key),r=rect(e)
 log(title+' · '+txt(e)+' → '+v,tags,[r]);e.textContent=v
 if(rect(e)[3]>r[3]*1.1)e.style.fontSize=parseFloat(getComputedStyle(e).fontSize)*r[3]/rect(e)[3]+'px'
}
function swap(a,b,title,tags){
 const l=get(a),r=get(b),x=rect(l),y=rect(r),s=txt(l),t=txt(r)
 if(s===t||!s||!t)throw Error(a+' '+b+' '+s)
 log(title+' · '+s.slice(0,22)+' ↔ '+t.slice(0,22),tags,[x,y],[[...y],[...x]])
 for(const [e,v,w] of [[l,t,x[3]],[r,s,y[3]]]){
  e.textContent=v;e.style.transform='none';e.style.transformOrigin='left center';e.style.transform='scaleX('+w/rect(e)[3]+')'
 }
}
const content=[
 [()=>omit('1.v2 1.v14 1.v26 1.v38 1.v50 1.v62 1.v74','한도대출 기록 1행 전체 누락','2'),()=>swap('1.v60','1.v61','운전자금과 시설자금의 잔액만 교환','2'),()=>omit('1.30','담보 내역의 감정가격 열 제목 누락')],
 [()=>omit('2.v6 2.v12 2.v23','실제소유자 정지훈의 성명·생년월일·지분율 누락','2'),()=>change('2.v22','90','김윤서의 지분율 오기'),()=>omit('1.7','대표자 정보의 상위 제목 소실','01')],
 [()=>omit('1.x5 1.x6 1.x7 1.x8 1.x9','지상 1층 근린생활시설 행 누락','2'),()=>change('1.x4','175.30','지하 주차장에 2층 면적 복사'),()=>omit('2.38','인허가 시기의 착공일 항목 누락')],
 [()=>swap('1.v5','1.x0','현 직장과 종전 직장 급여가 뒤바뀜','2'),()=>change('1.x1','36,000,000','급여 합계에서 한 직장 누락'),()=>omit('2.82','연금보험료 공제에서 국민연금보험료 제목 소실')],
 [()=>omit('2.2 2.3','전자금융 이체 한도 머리글 누락'),()=>omit('1.v8','이메일 연락처 입력값 누락','2'),()=>omit('2.16','출금계좌 추가 항목 소실')],
 [()=>swap('1.v3','1.v4','이전 주소와 새 주소의 소속이 반대가 됨','12'),()=>omit('2.v2','위임장에 신고 범위가 비어 있음','2'),()=>omit('2.14','대리인과 본인의 관계 항목 누락')],
 [()=>swap('1.v6','1.x5','전유 면적과 공용 계단실 면적 교환','12'),()=>omit('1.x6 1.x7 1.x8','공용 주차장 기록 누락','2'),()=>omit('2.8','다음 쪽의 공용부분 계속 표 제목 소실','01')],
 [()=>change('1.x6','482.7','도로 편입 뒤에도 이전 면적을 반복'),()=>omit('1.x4','소유권 변동원인인 매매 누락','2'),()=>omit('1.23','소유자 등록번호 항목 소실')],
 [()=>swap('1.v21','1.v22','두 금융기관의 채무 금액 교환','2'),()=>omit('1.v14','두 번째 채무의 금융기관명 누락','2'),()=>omit('2.37','확인서가 담보제공자용임을 나타내는 문구 소실','01')],
 [()=>swap('2.v12','2.v14','두 실질지배자의 납세자번호를 서로 잘못 연결','12'),()=>change('2.v27','45','세 번째 지분율 오기로 지분 합계 120%'),()=>omit('2.122','두 번째 지배자 거주관할권 라벨 소실')],
 [()=>swap('1.v2','1.v4','현거주지와 구입 예정 주소 교환','12'),()=>change('1.v3','18','전세보증금의 0 누락'),()=>omit('2.30','만기 통지 대상에서 만기도래 안내 누락')],
 [()=>omit('2.28 2.29','수집·이용 동의 문장이 빠지고 선택지만 남음','01'),()=>omit('4.19','조회 동의란의 거부 선택지 문구 누락','01'),()=>omit('5.22 5.23 5.24','사회보장급여 관련 금융재산 조회 동의 문단 누락','01')]
][i]
const [a,b,anchor,split,topic]=[
 ['1.14','1.15','1.8','1.10','당초 차입 내역'],
 ['2.51','2.52','2.49','2.53','실제소유자 인적 사항'],
 ['1.48','1.49','1.47','2.15','층별 구조와 용도'],
 ['3.20','3.21','3.21','2.14','보험료·의료비 공제 명세'],
 ['1.27','1.32','1.20','2.6','연락처와 전자금융 신청'],
 ['1.13','1.17','1.13','2.5','변경 전후 비교표'],
 ['2.15','2.16','2.14','1.26','공용부분 계속 표'],
 ['1.19','1.21','1.20','1.22','소유권 변동 이력'],
 ['1.73','1.74','1.72','1.80','부채와 담보 명세'],
 ['2.121','2.122','2.123','2.117','실질지배자 세부 정보'],
 ['1.44','1.46','1.44','2.28','임차 보증금 및 통지 신청'],
 ['4.2','4.4','4.4','3.13','제공 및 조회 약관']
][i]
function grid(){
 const q=get(anchor),[n,x,y,w,h]=rect(q),p=pages[n-1],r=p.getBoundingClientRect()
 let lines=list(n,'.printed-lines path').filter(e=>/^M[\d.]+ [\d.]+L[\d.]+ [\d.]+$/.test(e.getAttribute('d'))).map(rect).filter(([_,a,b,c,d])=>c<1&&d>14&&a>68&&a<r.width-68&&b>5&&b+d<r.height-4)
 function dist([_,a,b,c,d]){return Math.abs(a-x-w/2)+2*Math.max(0,b-y,y-b-d)}
 if(lines.length){
  const [_,a,b,c,d]=lines.sort((a,b)=>dist(a)-dist(b))[0]
  line(n,a,b,d,'white',3)
  log('‘'+desc(q)+'’ 인근 세로선 소실로 양옆 칸이 이어짐','4',[[n,a-12,b,24,d]])
 }
 const el=get(split),[m,u,v,s,t]=rect(el)
 line(m,u+s/2,v-3,t+6,'#333',1)
 log('‘'+desc(el)+'’ 라벨 중앙에 셀 구분선이 잘못 생김','4',[[m,u,v-3,s,t+6]])
}
function line(n,x,y,h,color,w){
 let e=document.createElement('div')
 e.style.cssText='position:absolute;left:'+(x-w/2)+'px;top:'+y+'px;height:'+h+'px;width:'+w+'px;background:'+color
 pages[n-1].querySelector('.printed-lines').after(e)
}
if(k===0||k===4)content.forEach(fn=>fn())
if(k===3){content[0]();content[2]()}
if(k===1||k===4)swap(a,b,topic+' 항목 위치 교환','13')
if(k===1||k>=3)grid()
const bands=[
 [1,.31,1,.61],[1,.27,2,.43],[1,.36,2,.35],[2,.32,3,.28],[1,.29,2,.19],[1,.61,2,.32],[1,.52,2,.38],[1,.28,1,.60],[1,.61,2,.29],[1,.4,2,.69],[1,.31,2,.38],[3,.32,4,.29]
][i]
function move(n,t,m,u){
 const regions=[]
 for(const [pg,y] of [[n,t],[m,u]]){
  const p=pages[pg-1],r=p.getBoundingClientRect(),H=r.height
  const spans=list(pg,'.printed,.fv,.box,.mark,div[style*="text-align:center"]').map(rect).filter(b=>b[3]>0&&b[4]>0&&b[4]<100)
  const lines=list(pg,'.printed-lines path').map(rect).filter(b=>b[3]>r.width*.45&&b[4]<1).map(b=>b[2])
  for(const o of ops) for(const b of o.gen)if(b[0]===pg)spans.push(b)
  const cuts=[]
  for(let q=42;q<H-32;q+=2){
   if(spans.some(b=>q>b[2]+1.5&&q<b[2]+b[4]-1.5))continue
   cuts.push([q,lines.some(z=>Math.abs(z-q)<1.5)?-8:0])
  }
  let start,end,best=Infinity
  for(const [s,c1] of cuts)for(const [e,c2] of cuts){
   if(e-s<H*.115||e-s>H*.26)continue
   if(n===m&&(regions.length? s<regions[0].end : e>(t+u)*H/2))continue
   const score=c1+c2+Math.abs((e+s)/2-y*H)+2*Math.abs(e-s-(regions.length?regions[0].end-regions[0].start:.19*H))
   if(score<best){start=s;end=e;best=score}
  }
  if(!start||best>H*.35)throw Error('cut '+pg+' '+best)
  const title=list(pg,'.printed').find(e=>{let b=rect(e);return b[2]>start&&b[2]+b[4]<end&&/[가-힣]{2}/.test(txt(e))})
  regions.push({pg,start,end,p,H,w:r.width,label:title?'‘'+desc(title)+'’ 포함 구역':'표 본문',copy:p.cloneNode(true)})
 }
 let [l,r]=regions
 if(n===m&&l.end>r.start)throw Error('overlap')
 for(const o of ops)for(const b of o.gen){
  const j=regions.findIndex(g=>g.pg===b[0]&&b[2]+b[4]/2>=g.start&&b[2]+b[4]/2<g.end)
  if(j<0)continue
  let from=regions[j],to=regions[1-j],f=(to.end-to.start)/(from.end-from.start)
  b[0]=to.pg;b[2]=to.start+(b[2]-from.start)*f;b[4]*=f
 }
 for(let j=0;j<2;j++){
  const g=regions[j],to=regions[1-j],h=g.end-g.start,th=to.end-to.start
  const area=v=>[v.pg,6,v.start,v.w-12,v.end-v.start]
  const layer=document.createElement('div')
  layer.style.cssText='position:absolute;overflow:hidden;left:0;top:'+to.start+'px;width:100%;height:'+th+'px;background:white'
  g.copy.querySelectorAll('.sample-mark').forEach(e=>e.remove())
  g.copy.style.transformOrigin='0 0';g.copy.style.transform='scaleY('+th/h+') translateY(-'+g.start+'px)'
  layer.append(g.copy);to.p.append(layer)
  log(g.label+(n===m?(j?'이 위로 이동':'이 아래로 이동'):'이 '+g.pg+'쪽에서 '+to.pg+'쪽으로 이동'),'56',[area(g)],[area(to)])
 }
 for(const g of regions){const mark=g.p.querySelector('.sample-mark');if(mark)g.p.append(mark)}
}
if(k>=2){
 const [n,t,m,u]=bands
 if(k===2)move(n,.25+(i%3)*.07,n,.62+(i%4)*.045)
 if(k===3)move(n,t,m,u)
 if(k===4){
  if(i===7)move(1,.39,1,.72)
  else if(i===11)move(2,.56,5,.29)
  else if(i===3)move(1,.39,2,.26)
  else move(1,.47,m===1?2:m,.58)
 }
}
for(const o of ops)for(const side of ['src','gen'])o[side]=o[side].map(([n,x,y,w,h])=>{
 const p=pages[n-1].getBoundingClientRect()
 return [n,x/p.width*1120,y/p.height*1584,w/p.width*1120,h/p.height*1584].map(v=>Math.round(v*100)/100)
})
return {ops,dirty:[...dirty]}
}
