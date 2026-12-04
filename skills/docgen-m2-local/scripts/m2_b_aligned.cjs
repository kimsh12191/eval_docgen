// Experimental M2-B v4.2: evidence-anchored common lattice and detail diagnostics.
function engine(){
const avg=a=>a.length?a.reduce((s,x)=>s+x,0)/a.length:null;
const f1=(t,n,m)=>n+m?2*t/(n+m):null;
const cmp=(a,b)=>{const A=new Set(a),B=new Set(b),tp=[...A].filter(x=>B.has(x)).length;return {score:f1(tp,A.size,B.size),tp,fn:A.size-tp,fp:B.size-tp,reference:A.size,candidate:B.size,recall:A.size?tp/A.size:null,precision:B.size?tp/B.size:null,missing:[...A].filter(x=>!B.has(x)),extra:[...B].filter(x=>!A.has(x))}};
function validate(t){const g=t.grid;if(!g?.length||!g[0]?.length||g.some(r=>r.length!==g[0].length||r.some(x=>typeof x!=="string"||!x)))throw Error("invalid grid");for(const [a,n] of [[t.x_edges,g[0].length],[t.y_edges,g.length]])if(a.length!==n+1||a.some((x,i)=>!Number.isFinite(x)||i&&x<=a[i-1]))throw Error("invalid axis");const boxes=new Map();for(let r=0;r<g.length;r++)for(let c=0;c<g[0].length;c++){const k=g[r][c],b=boxes.get(k)||[c,r,c+1,r+1];boxes.set(k,[Math.min(b[0],c),Math.min(b[1],r),Math.max(b[2],c+1),Math.max(b[3],r+1)])}for(const [id,b] of boxes)for(let r=b[1];r<b[3];r++)for(let c=b[0];c<b[2];c++)if(g[r][c]!==id)throw Error("nonrectangular cell");return boxes}
function axis(m,n,k){if(!m||m.ref.length!==n||m.cand.length!==k)throw Error("axis size");const all=[...new Set([...m.ref,...m.cand])].sort((a,b)=>a-b);for(const a of [m.ref,m.cand])if(a.some((x,i)=>!Number.isInteger(x)||i&&x<=a[i-1])||a[0]!==0||a.at(-1)!==all.at(-1))throw Error("axis order/endpoints");if(all.some((x,i)=>x!==i))throw Error("noncontiguous common axis");return all.length-1}
function fromCoordinates(a,b){const merge=(x,y)=>{const z=[...new Set([...x,...y])].sort((a,b)=>a-b);return {ref:x.map(v=>z.indexOf(v)),cand:y.map(v=>z.indexOf(v))}};return {x:merge(a.x_edges,b.x_edges),y:merge(a.y_edges,b.y_edges),evidence:"controlled shared physical axes / known mutation provenance only"}}
function ordinal(a,b,evidence){if(a.x_edges.length!==b.x_edges.length||a.y_edges.length!==b.y_edges.length)throw Error("unequal dimensions");const id=n=>Array.from({length:n},(_,i)=>i);return {x:{ref:id(a.x_edges.length),cand:id(b.x_edges.length)},y:{ref:id(a.y_edges.length),cand:id(b.y_edges.length)},evidence}}
function compare(a,b,m){
 if(a.kind==="unknown"||b.kind==="unknown"||a.complete===false||b.complete===false)return {status:"partial",score:null};
 if(a.kind==="non_grid"&&b.kind==="non_grid")return {status:"not_applicable",score:null};
 if(a.kind==="non_grid"||b.kind==="non_grid")return {status:"representation_changed",score:0};
 if(!m?.evidence)return {status:"axis_correspondence_unresolved",score:null};
 const ab=validate(a),bb=validate(b),C=axis(m.x,a.x_edges.length,b.x_edges.length),R=axis(m.y,a.y_edges.length,b.y_edges.length);
 function lift(t,boxes,side){const x=m.x[side],y=m.y[side],g=Array.from({length:R},()=>Array(C)),mapped=new Map(),geo=new Map();for(const [id,s] of boxes){const q=[x[s[0]],y[s[1]],x[s[2]],y[s[3]]];mapped.set(id,q);geo.set(id,s.map((v,i)=>{const ax=i%2?t.y_edges:t.x_edges;return (ax[v]-ax[0])/(ax.at(-1)-ax[0])}));for(let r=q[1];r<q[3];r++)for(let c=q[0];c<q[2];c++)g[r][c]=id}
 const edges=new Set(),v=Array.from({length:C+1},(_,c)=>Array.from({length:R},(_,r)=>c===0||c===C||g[r][c-1]!==g[r][c])),h=Array.from({length:R+1},(_,r)=>Array.from({length:C},(_,c)=>r===0||r===R||g[r-1][c]!==g[r][c]));
 for(let r=0;r<R;r++)for(let c=0;c<C;c++){if(c+1<C&&v[c+1][r])edges.add(JSON.stringify([g[r][c],"right",g[r][c+1]]));if(r+1<R&&h[r+1][c])edges.add(JSON.stringify([g[r][c],"below",g[r+1][c]]))}
 const runs=[],junctions=[],separators=[];
 function scan(d,i,line){let start=null;for(let j=0;j<=line.length;j++){if(line[j]&&start===null)start=j;if(!line[j]&&start!==null){const key=JSON.stringify([d,i,start,j]);separators.push(key);if(start!==0||j!==line.length)runs.push(key);start=null}}}
 for(let c=1;c<C;c++)scan("v",c,v[c]);for(let r=1;r<R;r++)scan("h",r,h[r]);
 for(let r=1;r<R;r++)for(let c=1;c<C;c++){const arms=[v[c][r-1],h[r][c],v[c][r],h[r][c-1]].map(Number);if(arms.reduce((s,x)=>s+x,0)===3)junctions.push(JSON.stringify([c,r,...arms]))}
 return {g,mapped,geo,edges:[...edges],runs,junctions,separators}}
 const A=lift(a,ab,"ref"),B=lift(b,bb,"cand"),reverse=new Map([...B.mapped].map(([id,q])=>[JSON.stringify(q),id])),pairs=[...A.mapped].flatMap(([id,q])=>reverse.has(JSON.stringify(q))?[[id,reverse.get(JSON.stringify(q))]]:[]),map=new Map(pairs);
 const good=new Set(B.edges),tp=A.edges.filter(s=>{const [i,d,j]=JSON.parse(s);return map.has(i)&&map.has(j)&&good.has(JSON.stringify([map.get(i),d,map.get(j)]))}).length;
 const cf=f1(pairs.length,ab.size,bb.size),af=f1(tp,A.edges.length,B.edges.length);
 const adj=new Map();for(let r=0;r<R;r++)for(let c=0;c<C;c++){const i="a:"+A.g[r][c],j="b:"+B.g[r][c];if(!adj.has(i))adj.set(i,new Set());if(!adj.has(j))adj.set(j,new Set());adj.get(i).add(j);adj.get(j).add(i)}
 const seen=new Set(),events=[];for(const i of adj.keys()){if(seen.has(i))continue;const queue=[i],xs=[],ys=[];seen.add(i);while(queue.length){const k=queue.pop();(k.startsWith("a:")?xs:ys).push(k.slice(2));for(const j of adj.get(k))if(!seen.has(j)){seen.add(j);queue.push(j)}}if(xs.length!==1||ys.length!==1)events.push({kind:xs.length===1?"split":ys.length===1?"merge":"repartition",reference:xs,candidate:ys})}
 const disp=pairs.map(([i,j])=>A.geo.get(i).reduce((s,v,k)=>s+Math.abs(v-B.geo.get(j)[k]),0)/4);
 const runs=cmp(A.runs,B.runs),junctions=cmp(A.junctions,B.junctions),separator=cmp(A.separators,B.separators);
 return {status:"aligned_scoped",score:Math.min(cf,af??cf),cell_f1:cf,adjacency_f1:af,geometry:disp.length?1-avg(disp):null,coverage:[pairs.length/ab.size,pairs.length/bb.size],reference_cells:ab.size,candidate_cells:bb.size,matched_cells:pairs.length,events,mapping:pairs,detail:{partial_runs:runs,T_junctions:junctions,all_runs:separator,naive_min:Math.min(cf,af??cf,runs.score??1,junctions.score??1)},common_shape:[R,C],alignment:m};
}
return {compare,fromCoordinates,ordinal,validate}
}
module.exports=engine();
if(require.main===module){const fs=require('node:fs'),E=engine(),j=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));fs.writeFileSync(process.argv[3],JSON.stringify({metric_id:'M2_B_aligned_detail_v1',rows:j.rows.map(r=>({id:r.id,result:E.compare(r.a,r.b,r.alignment)}))},null,2)+'\n')}
