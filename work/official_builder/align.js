code=>{
 const p=document.querySelector('section.page'),svg=p.querySelector('.printed-lines')
 const W=p.getBoundingClientRect().width,H=p.getBoundingClientRect().height,scale=W/svg.viewBox.baseVal.width
 const changes=[]
 function adjust(y0,y1,from,to,stay=[]){
  const map=x=>{
   for(let j=0;j<from.length;j++)if(Math.abs(x-from[j])<1.2)return to[j]
   return x
  }
  const touched=new Set()
  for(const path of svg.querySelectorAll('path')){
   const d=path.getAttribute('d')
   const out=d.replace(/M([\d.]+) ([\d.]+)H([\d.]+)V([\d.]+)H([\d.]+)Z/g,(all,x,y,r,b,l)=>{
    if((+y + +b)*scale/2<y0||(+y + +b)*scale/2>=y1)return all
    const fit=v=>map(v*scale)/scale
    return 'M'+fit(x)+' '+y+'H'+fit(r)+'V'+b+'H'+fit(l)+'Z'
   }).replace(/^M([\d.]+) ([\d.]+)L([\d.]+) ([\d.]+)$/,(all,x,y,r,b)=>{
    const cy=(+y + +b)*scale/2
    if(cy<y0||cy>=y1||Math.abs(x-r)>.01||Math.abs(y-b)<5)return all
    const v=map(x*scale)
    if(v===x*scale)return all
    touched.add(v)
    return 'M'+v/scale+' '+y+'L'+v/scale+' '+b
   })
   if(d!==out)path.setAttribute('d',out)
  }
  for(let j=0;j<from.length;j++)if(Math.abs(to[j]-from[j])>1&&!touched.has(to[j]))throw Error('missing divider '+code+' '+from[j])
  for(const e of p.querySelectorAll('.printed,.ov')){
   const x=parseFloat(e.style.left),y=parseFloat(e.style.top),w=parseFloat(e.dataset.width||e.style.width)
   if(y<y0-1||y>=y1-1||stay.includes(e.textContent.trim()))continue
   const idx=from.findIndex((r,j)=>j&&x+w/2<r&&x+w/2>=from[j-1])
   if(idx<1)continue
   let width=to[idx]-to[idx-1],old=from[idx]-from[idx-1]
   if(Math.abs(width-old)<1&&Math.abs(from[idx]-to[idx])<1)continue
   let left=to[idx-1]+(x-from[idx-1])*width/old
   if(e.classList.contains('ov')){
    e.style.width=w*width/old+'px'
    const v=e.querySelector('.fv')
    if(v&&v.getBoundingClientRect().width>w*width/old-3)v.style.transform='scaleX('+((w*width/old-3)/v.offsetWidth)+')'
   }else{
    const nw=Math.min(w,width-5)
    left=to[idx-1]+Math.min(width-nw-2,Math.max(2,(x+w/2-from[idx-1])*width/old-nw/2))
    if(nw<w)e.style.transform='scaleX('+nw/e.offsetWidth+')'
   }
   e.style.left=left+'px'
  }
 }
 function note(desc,x,y,r,b,src,gen){
  const box=[1,x*1120/W,y*1584/H,(r-x)*1120/W,(b-y)*1584/H].map(x=>+x.toFixed(2))
  changes.push({op:'align',desc:'열 정렬 · '+desc,keys:['4','3'],src:[box],gen:[box],before:src,after:gen})
 }
 if(code==='P0037'||code==='P0038'){
  let full=code==='P0038'
  const a=[151,251,311,398,469,749],b=[151,291,378,512,621,749]
  const top=[151,267,343,full?439:398,full?518:469,749]
  const bottom=[151,267,343,full?439:512,full?518:621,749]
  adjust(284,306,a,top);adjust(306,328,b,bottom)
  note('방수와 월세보증금 칸의 양쪽 선을 맞춤. '+(full?'주거형태와 월임대료까지 네 경계가 위아래로 이어짐':'오른쪽 주거형태·월임대료는 엇갈린 채 유지'),219,283,full?652:411,329,[a,b],[top,bottom])
 }
 if(code==='P0092'){
  const a=[161,347,522],b=[161,439,522]
  adjust(137,158.5,a,b)
  note('성명 입력 칸을 넓혀 아래의 주민등록지 칸과 정렬. 주민등록번호 라벨은 오른쪽으로 좁아짐',304,135,534,181,[a,b],[b,b])
 }
 if(code==='P0082'){
  const a=[154,300,446,592,737],b=[154,251,446,641,737],lower=[154,251,349,446,544,641,737]
  adjust(739,890,a,b)
  note('부채현황의 금융기관명·자금용도 칸을 좁혀 아래 담보 표의 두 경계에 맞춤. 입력된 두 행과 빈 행까지 같은 폭으로 변경',151,735,740,920,[a,lower],[b,lower])
 }
 return changes
}
