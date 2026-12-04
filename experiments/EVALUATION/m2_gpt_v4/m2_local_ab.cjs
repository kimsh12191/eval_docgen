// Node 18+, no dependencies. Experimental M2 local region-pair comparator.
function engine(){
 const avg=x=>x.length?x.reduce((a,b)=>a+b,0)/x.length:null;
 const f1=(t,n,m)=>n+m?2*t/(n+m):null;
 const dist=(a,b)=>Math.max(...a.map((x,i)=>Math.abs(x-b[i])));
 function norm(p,b){if(b.length!==4||!b.every(Number.isFinite)||b[2]<=b[0]||b[3]<=b[1]||p.length!==2||!p.every(Number.isFinite)||p[0]<b[0]||p[0]>b[2]||p[1]<b[1]||p[1]>b[3])throw Error("invalid frame/point");return [(p[0]-b[0])/(b[2]-b[0]),(p[1]-b[1])/(b[3]-b[1])]}
 function semantic(a,b,{complete=true,source_total=null,candidate_total=null,edges=[]}={}){
  if(!complete)return {status:"partial",score:null};
  if(a.anchor_kind!==b.anchor_kind)throw Error("inconsistent anchor kind");
  const am=new Map(a.nodes.map(n=>[n.id,n])),bm=new Map(b.nodes.map(n=>[n.id,n]));
  if(am.size!==a.nodes.length||bm.size!==b.nodes.length)throw Error("duplicate semantic ID");
  const ids=[...am.keys()].filter(k=>bm.has(k)).sort(),at=source_total??am.size,bt=candidate_total??bm.size;
  if(at<am.size||bt<bm.size)throw Error("invalid coverage denominator");
  const coverage={matched:ids.length,source_total:at,candidate_total:bt,source:at?ids.length/at:null,candidate:bt?ids.length/bt:null};
  if(!ids.length)return {status:"not_comparable",score:null,coverage};
  const ps=Object.fromEntries(ids.map(id=>[id,norm(am.get(id).p,a.frame)])),qs=Object.fromEntries(ids.map(id=>[id,norm(bm.get(id).p,b.frame)]));
  const nodes=ids.map(id=>({id,reference:ps[id],candidate:qs[id],displacement:dist(ps[id],qs[id]),score:1-dist(ps[id],qs[id])}));
  const pair=(i,j)=>{const v=ps[j].map((x,k)=>x-ps[i][k]),w=qs[j].map((x,k)=>x-qs[i][k]),d=dist(v,w);return {source:i,target:j,reference_vector:v,candidate_vector:w,displacement:d,score:1-Math.min(1,d)}};
  const pairs=[];for(let i=0;i<ids.length;i++)for(let j=i+1;j<ids.length;j++)pairs.push(pair(ids[i],ids[j]));
  const groundedEdges=edges.filter(e=>ids.includes(e.source)&&ids.includes(e.target)&&e.source!==e.target).map(e=>({...pair(e.source,e.target),predicate:e.predicate}));
  const node_score=avg(nodes.map(x=>x.score)),relation_score=avg(pairs.map(x=>x.score)),semantic_edge_score=avg(groundedEdges.map(x=>x.score));
  return {status:"compared_scope",score:Math.min(...[node_score,relation_score,semantic_edge_score].filter(x=>x!==null)),node_score,relation_score,semantic_edge_score,coverage,grounded_semantic_edges:groundedEdges.length,requested_semantic_edges:edges.length,worst_node_displacement:Math.max(...nodes.map(x=>x.displacement)),worst_pair_displacement:pairs.length?Math.max(...pairs.map(x=>x.displacement)):null,nodes,pairs,edges:groundedEdges};
 }
 function axis(v,n){if(!Array.isArray(v)||v.length!==n+1||v.some((x,i)=>!Number.isFinite(x)||(i&&x<=v[i-1])))throw Error("invalid axis");return v.map(x=>(x-v[0])/(v[n]-v[0]))}
 function cells(t){
  const g=t.grid;if(!Array.isArray(g)||!g.length||!Array.isArray(g[0])||!g[0].length||g.some(r=>r.length!==g[0].length))throw Error("invalid grid");
  const R=g.length,C=g[0].length,x=axis(t.x_edges,C),y=axis(t.y_edges,R),m=new Map();
  for(let r=0;r<R;r++)for(let c=0;c<C;c++){const k=g[r][c];if(typeof k!=="string"||!k)throw Error("invalid cell id");if(!m.has(k))m.set(k,[c,r,c+1,r+1]);else{let s=m.get(k);s[0]=Math.min(s[0],c);s[1]=Math.min(s[1],r);s[2]=Math.max(s[2],c+1);s[3]=Math.max(s[3],r+1)}}
  const out=[...m].map(([id,s])=>{for(let r=s[1];r<s[3];r++)for(let c=s[0];c<s[2];c++)if(g[r][c]!==id)throw Error("nonrectangular cell");return {id,span:s,box:[x[s[0]],y[s[1]],x[s[2]],y[s[3]]]}});
  const edges=new Set();for(let r=0;r<R;r++)for(let c=0;c<C;c++){if(c+1<C&&g[r][c]!==g[r][c+1])edges.add(JSON.stringify([g[r][c],"right",g[r][c+1]]));if(r+1<R&&g[r][c]!==g[r+1][c])edges.add(JSON.stringify([g[r][c],"below",g[r+1][c]]))}
  const index=new Map(out.map((c,i)=>[c.id,i]));return {cells:out,edges:[...edges].map(x=>JSON.parse(x)),signature:JSON.stringify(g.map(row=>row.map(k=>index.get(k))))};
 }
 const area=b=>(b[2]-b[0])*(b[3]-b[1]);
 const intersect=(a,b)=>Math.max(0,Math.min(a[2],b[2])-Math.max(a[0],b[0]))*Math.max(0,Math.min(a[3],b[3])-Math.max(a[1],b[1]));
 function physical(a,b,threshold=.5){
  if(a.kind==="unknown"||b.kind==="unknown"||a.complete===false||b.complete===false)return {status:"partial",score:null};
  if(a.kind==="non_grid"&&b.kind==="non_grid")return {status:"not_applicable",score:null};
  if(a.kind==="non_grid"||b.kind==="non_grid")return {status:"representation_changed",score:0,cell_f1:0,adjacency_f1:null,geometry:null};
  const A=cells(a),B=cells(b),l=A.cells,r=B.cells,n=l.length,m=r.length,pairs=[],events=[],near=[];
  if(A.signature===B.signature){for(let i=0;i<n;i++)pairs.push([i,i])}
  else{
   const adj=Array.from({length:n+m},()=>[]);
   for(let i=0;i<n;i++)for(let j=0;j<m;j++){const z=intersect(l[i].box,r[j].box)/Math.min(area(l[i].box),area(r[j].box));if(Math.abs(z-threshold)<1e-8)near.push([l[i].id,r[j].id]);if(z>=threshold-1e-10){adj[i].push(n+j);adj[n+j].push(i)}}
   const seen=new Set();for(let i=0;i<n+m;i++){if(seen.has(i))continue;const queue=[i],xs=[],ys=[];seen.add(i);while(queue.length){const z=queue.pop();(z<n?xs:ys).push(z<n?z:z-n);for(const q of adj[z])if(!seen.has(q)){seen.add(q);queue.push(q)}}if(xs.length===1&&ys.length===1)pairs.push([xs[0],ys[0]]);else events.push({kind:!xs.length?"extra":!ys.length?"missing":xs.length===1?"split":ys.length===1?"merge":"repartition",reference:xs.map(i=>l[i].id),candidate:ys.map(i=>r[i].id),units:xs.length===1||ys.length===1?Math.abs(xs.length-ys.length):null})}
  }
  const map=new Map(pairs.map(([i,j])=>[l[i].id,r[j].id])),be=new Set(B.edges.map(e=>JSON.stringify(e)));
  const good=A.edges.filter(([i,d,j])=>map.has(i)&&map.has(j)&&be.has(JSON.stringify([map.get(i),d,map.get(j)])));
  const cell_f1=f1(pairs.length,n,m),adjacency_f1=f1(good.length,A.edges.length,B.edges.length),disp=pairs.map(([i,j])=>l[i].box.reduce((s,v,k)=>s+Math.abs(v-r[j].box[k]),0)/4);
  return {status:near.length?"ambiguous":"compared_scope",score:near.length?null:Math.min(cell_f1,adjacency_f1??cell_f1),cell_f1:near.length?null:cell_f1,adjacency_f1:near.length?null:adjacency_f1,geometry:near.length||!disp.length?null:1-avg(disp),max_cell_displacement:disp.length?Math.max(...disp):null,reference_cells:n,candidate_cells:m,matched_cells:pairs.length,coverage_reference:pairs.length/n,coverage_candidate:pairs.length/m,reference_edges:A.edges.length,candidate_edges:B.edges.length,matched_edges:good.length,events,near,correspondence:A.signature===B.signature?"same_partition":"overlap_components",mapping:[...map]};
 }
 function template(t){
  if(!t.repeat_band)return {status:"not_declared",table:null};
  const g=t.grid,[s,e]=t.repeat_band;
  if(!Number.isInteger(s)||!Number.isInteger(e)||s<0||e>g.length||e<=s)throw Error("invalid repeat band");
  const C=cells(t);for(const c of C.cells)if(c.span[1]<e&&c.span[3]>s&&(c.span[1]<s||c.span[3]>e||c.span[3]-c.span[1]!==1))return {status:"nonuniform_or_crossing_span",table:null};
  function sig(row){let m=new Map();return JSON.stringify(row.map(k=>{if(!m.has(k))m.set(k,m.size);return m.get(k)}))}
  if(g.slice(s,e).some(r=>sig(r)!==sig(g[s])))return {status:"nonuniform_or_crossing_span",table:null};
  const keep=[...g.slice(0,s),g[s],...g.slice(e)];
  return {status:"normalized_homogeneous_repeat",table:{grid:keep,x_edges:t.x_edges,y_edges:Array.from({length:keep.length+1},(_,i)=>i)},count:e-s};
 }
 function B(a,b){
  const raw=physical(a,b);
  if(a.kind==="non_grid"||b.kind==="non_grid"||a.kind==="unknown"||b.kind==="unknown")return {...raw,instance:raw,template:null,repeat_status:"not_applicable"};
  if(a.repeat_band||b.repeat_band){
   if(a.complete===false||b.complete===false)return {...raw,instance:raw,template:null,repeat_status:"partial"};
   const x=template(a),y=template(b);
   if(x.table&&y.table){const z=physical(x.table,y.table);return {...z,geometry:null,max_cell_displacement:null,instance:raw,template:{...z,geometry:null,max_cell_displacement:null},repeat_status:"normalized",repeat_counts:[x.count,y.count],geometry_note:"Template geometry is not evaluated using ordinal row axes; instance geometry is diagnostic only."}}
   if(a.grid.length===b.grid.length&&a.repeat_band&&b.repeat_band&&JSON.stringify(a.repeat_band)===JSON.stringify(b.repeat_band))return {...raw,instance:raw,template:null,repeat_status:"exception_preserved_instance"};
   return {...raw,status:"repeat_policy_unresolved",score:null,cell_f1:null,adjacency_f1:null,geometry:null,instance:raw,template:null,repeat_status:"unresolved"};
  }
  return {...raw,instance:raw,template:null,repeat_status:"not_declared"};
 }
 function regular(x,y,merges=[],split=null,repeat_band=null){
  const xx=x.slice(),yy=y.slice(),g=Array.from({length:y.length-1},(_,r)=>Array.from({length:x.length-1},(_,c)=>`r${r}c${c}`));
  for(const [r,c,rs,cs] of merges)for(let i=r;i<r+rs;i++)for(let j=c;j<c+cs;j++)g[i][j]=g[r][c];
  if(split){const [r,c,pos]=split;xx.splice(c+1,0,pos);for(let i=0;i<g.length;i++)g[i].splice(c+1,0,i===r?"new_split":g[i][c])}
  return {grid:g,x_edges:xx,y_edges:yy,...(repeat_band?{repeat_band}:{})};
 }
 function irregular(x,y,rows){return {x_edges:x,y_edges:y,grid:rows.map((ends,r)=>{const g=[];for(let i=0;i<ends.length-1;i++)for(let j=ends[i];j<ends[i+1];j++)g[j]=`r${r}c${i}`;return g})}}
 return {semantic,physical,B,regular,irregular};
}
module.exports=engine();
if(require.main===module){const fs=require('node:fs');const p=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));const E=engine();const rows=p.rows.map(r=>({id:r.id,A:r.a?E.semantic(...r.a,r.a_options||{}):{status:'partial',score:null},B:r.b?E.B(...r.b):{status:'partial',score:null}}));fs.writeFileSync(process.argv[3],JSON.stringify({metric_id:'M2_local_ab_v1',scope:'region-pair diagnostics; no full-document score',rows},null,2)+'\n');}
