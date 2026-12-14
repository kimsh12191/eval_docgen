([kind,a,b,c,d,name,i])=>{
 window.scrollTo(0,0)
 const p=document.querySelector('section.page'), {width:W,height:H}=p.getBoundingClientRect()
 const labels=[...p.querySelectorAll('.printed')],ops=[]
 const rect=e=>e.getBoundingClientRect()
 const box=(x,y,w,h)=>[1,x*1120/W,y*1584/H,w*1120/W,h*1584/H].map(v=>Math.round(v*100)/100)
 const at=e=>{let {x,y,width:w,height:h}=rect(e);if(!w||!h)throw Error(e.outerHTML);return box(x,y,w,h)}
 const log=(desc,keys,src,gen=src)=>ops.push({desc,keys:[...keys],src,gen})
 const text=e=>e.innerText.trim().replace(/\s+/g,' ')
 if(!kind){
  const l=labels[a],r=labels[b],omit=labels[c],v=p.querySelectorAll('[data-field]')[d]
  log('‘'+text(l)+'’ ↔ ‘'+text(r)+'’ 두 라벨이 서로 바뀌고 입력 칸은 원래 자리에 남음','13',[at(l),at(r)],[at(r),at(l)])
  let left=text(l),right=text(r)
  for(const [el,t] of [[l,right],[r,left]]){
   let width=rect(el).width
   el.textContent=t;el.style.transform='none';el.style.transform='scaleX('+width/rect(el).width+')'
  }
  log('‘'+text(omit)+'’ 표기가 빠져 해당 칸의 용도가 불분명해짐','03',[at(omit)])
  omit.style.visibility='hidden'
  if(!text(v))throw Error(v.outerHTML)
  const value=text(v)
  if([0,3,4,6,7].includes(i)){
   const changed=(Number(value.replaceAll(',',''))/10).toLocaleString('en-US')
   log(name+'의 마지막 0이 빠짐 · '+value+' → '+changed,'2',[at(v)])
   v.textContent=changed
  }else if([10,14,16,17,19].includes(i)){
   log(name+' 끝 두 자리 누락 · '+value+' → '+value.slice(0,-2),'2',[at(v)])
   v.textContent=value.slice(0,-2)
  }else{
   log(name+' 입력값 ‘'+value+'’ 누락','2',[at(v)])
   v.style.visibility='hidden'
  }
 }else{
  const paths=[...p.querySelectorAll('.printed-lines path')].filter(e=>/^M[\d.]+ [\d.]+L[\d.]+ [\d.]+$/.test(e.getAttribute('d')))
  const spans=[...p.querySelectorAll('.printed,.entry,.ov,.box,.mark')].map(rect).filter(r=>r.width&&r.height)
  const horizontal=paths.map(rect).filter(r=>r.width>W*.55&&r.height<1).map(r=>r.top)
  function cut(t){
   const ys=[...horizontal,...Array.from({length:210},(_,j)=>Math.round(t*H)+j-105)]
   function cost(y){return Math.abs(y-t*H)+(horizontal.includes(y)?-25:0)+spans.filter(r=>r.y+1<y&&r.bottom-1>y).length*80}
   return ys.filter(y=>Math.abs(y-t*H)<105).sort((a,b)=>cost(a)-cost(b))[0]
  }
  const [u,m,z]=(i%2?[.22,.45,.70]:[.32,.57,.83]).map(t=>Math.round(cut(t)/2)*2)
  const delta=y=>y<u||y>=z?0:y<m?z-m:u-m
  const near=(x,y)=>labels.filter(e=>/[가-힣]{2}/.test(text(e))).sort((a,b)=>Math.hypot(rect(a).x-x,rect(a).y-y)-Math.hypot(rect(b).x-x,rect(b).y-y))[0]
  const lines=i===16?[]:paths.filter(e=>{let r=rect(e);return r.width<1&&r.height>18&&r.x>100&&r.x<W-100&&r.y>80&&r.bottom<H-60&&![u,m,z].some(y=>y>r.y&&y<r.bottom)})
  let last=-100
  for(let e of lines.sort((a,b)=>rect(b).height-rect(a).height)){
   let {x,y,height:h}=rect(e)
   if(Math.abs(x-last)<40)continue
   last=x
   log('‘'+text(near(x,y)).slice(0,22)+'’ 부근의 세로 경계선이 빠져 양옆 칸이 이어짐','4',[box(x-13,y,26,h)],[box(x-13,y+delta(y),26,h)])
   for(const other of paths){let t=rect(other);if(Math.abs(t.x-x)<1.2&&t.width<1&&t.y>=y-1&&t.bottom<=y+h+1)other.style.visibility='hidden'}
   if(ops.length===2)break
  }
  for(let t of [u,m,z]){
   if(ops.length>=2)break
   let el=i===16?labels[[27,32][ops.length]]:labels.filter(e=>rect(e).width>38&&rect(e).y>t+2&&rect(e).bottom<t+150&&text(e).length<20)[0]
   if(!el)continue
   const {x,y,width:w,height:h}=rect(el),s=document.createElement('div')
   s.style.cssText='position:absolute;left:'+(x+w/2)+'px;top:'+(y-4)+'px;height:'+(h+8)+'px;border-left:1px solid #444'
   p.append(s)
   log('‘'+text(el)+'’ 가운데에 잘못된 구분선이 생김','4',[box(x,y-4,w,h+8)],[box(x,y-4+delta(y),w,h+8)])
  }
  if(i%3===1){
   const el=labels[c],r=rect(el)
   log('구역 재배치 과정에서 ‘'+text(el)+'’ 라벨 누락','03',[at(el)],[box(r.x,r.y+delta(r.y),r.width,r.height)])
   el.style.visibility='hidden'
  }
  const area=(y,h)=>box(8,y,W-16,h)
  for(const [top,h,dy] of [[u,m-u,z-m],[m,z-m,u-m]]){
   const el=labels.find(e=>rect(e).top>=top&&rect(e).bottom<=top+h&&/[가-힣]{2}/.test(text(e)))
   log((el?'‘'+text(el).slice(0,24)+'’ 포함 ':'')+'본문 구역이 '+(dy>0?'아래':'위')+'로 이동해 순서가 바뀜','56',[area(top,h)],[area(top+dy,h)])
  }
  const f=document.createElement('div');f.style.cssText='position:absolute;inset:0'
  for(const node of [...p.children])if(!node.classList.contains('sample-mark'))f.append(node)
  for(const [y,end,dy] of [[0,u,0],[u,m,z-m],[m,z,u-m],[z,H,0]]){
   let layer=f.cloneNode(true);layer.style.clipPath='inset('+y+'px 0 '+(H-end)+'px 0)';layer.style.transform='translateY('+dy+'px)';p.append(layer)
  }
  if(p.querySelector('.sample-mark'))p.append(p.querySelector('.sample-mark'))
 }
 return ops
}
