const fs=require('node:fs'),E=require('./m2_b_aligned.cjs'),j=JSON.parse(fs.readFileSync(require('node:path').join(__dirname,'results.json'),'utf8'));
function test(E,j){
 const eq=(a,b)=>a===b||typeof a==="number"&&typeof b==="number"&&Math.abs(a-b)<1e-10;
 const rev=m=>({x:{ref:m.x.cand,cand:m.x.ref},y:{ref:m.y.cand,cand:m.y.ref},evidence:"reversed frozen mapping"});
 const sc=z=>[z.score,z.cell_f1,z.adjacency_f1,z.geometry,z.detail?.partial_runs.score,z.detail?.T_junctions.score];
 const all=[...j.controls,...j.generation,...j.mutations].filter(r=>r.result.status==="aligned_scoped");
 const symmetry=all.map(r=>({id:r.id,pass:sc(r.result).every((v,i)=>eq(v,sc(E.compare(r.b,r.a,rev(r.alignment)))[i]))}));
 const relabel=all.map(r=>{const b={...r.b,grid:r.b.grid.map(row=>row.map(x=>"new:"+x))};return {id:r.id,pass:sc(r.result).every((v,i)=>eq(v,sc(E.compare(r.a,b,r.alignment))[i]))}});
 const group={};for(const r of j.controls)(group[r.form+"|"+r.op]??=[]).push(r);
 const ladders=Object.entries(group).map(([id,rows])=>{rows.sort((a,b)=>a.k-b.k);const monotonic=(get,strict=false)=>rows.every((r,i)=>!i||(get(r)!==null&&get(rows[i-1])!==null&&(strict?get(r)<get(rows[i-1]):get(r)<=get(rows[i-1])+1e-10)));return {id,topology_strict:monotonic(r=>r.result.score,true),runs_nonincrease:monotonic(r=>r.result.detail.partial_runs.score),junctions_nonincrease:monotonic(r=>r.result.detail.T_junctions.score)}});
 const simplify=Object.entries(j.mutations.filter(r=>/\/simplify_\d+$/.test(r.id)).reduce((a,r)=>{(a[r.id.split("/")[0]]??=[]).push(r);return a},{})).map(([id,rows])=>({id,structure:rows.every((r,i)=>!i||r.result.score<rows[i-1].result.score),runs:rows.every((r,i)=>!i||r.result.detail.partial_runs.score<=rows[i-1].result.detail.partial_runs.score),junctions:rows.every((r,i)=>!i||r.result.detail.T_junctions.score<=rows[i-1].result.detail.T_junctions.score)}));
 const warp=j.mutations.filter(r=>r.id.endsWith("simplify_1_warp")).map(r=>{const q=j.mutations.find(x=>x.id===r.id.replace("_warp",""));return {id:r.id,pass:sc(r.result).filter((_,i)=>i!==3).every((v,i)=>eq(v,sc(q.result).filter((_,i)=>i!==3)[i])),old:r.old,new:r.result.score}});
 const t={grid:Array.from({length:10},(_,r)=>Array.from({length:10},(_,c)=>`${r}:${c}`)),x_edges:Array.from({length:11},(_,i)=>i),y_edges:Array.from({length:11},(_,i)=>i)};const b=JSON.parse(JSON.stringify(t));b.grid[4][5]=b.grid[4][4];const one=E.compare(t,b,E.ordinal(t,b,"constructed regular 100-cell single merge"));
 const redundant={grid:t.grid.map(row=>[row[0],...row]),x_edges:[0,.5,...t.x_edges.slice(1)],y_edges:t.y_edges};const red=E.compare(t,redundant,E.fromCoordinates(t,redundant));
 const unmapped=E.compare(t,b,null);
 let invalid=false;try{E.compare(t,b,{x:{ref:[0,1],cand:[0,1]},y:{ref:[0,1],cand:[0,1]},evidence:"invalid"})}catch(e){invalid=true}
 return {symmetry:{pass:symmetry.filter(x=>x.pass).length,n:symmetry.length,fail:symmetry.filter(x=>!x.pass)},relabel:{pass:relabel.filter(x=>x.pass).length,n:relabel.length,fail:relabel.filter(x=>!x.pass)},ladders,simplify,warp,regular100:{a:t,b,result:one},redundant_axis:{result:red,pass:red.score===1&&red.detail.T_junctions.score===null&&red.detail.partial_runs.score===null},missing_alignment:{result:unmapped,pass:unmapped.score===null},invalid_axis_rejected:invalid};
}
const r=test(E,j);fs.writeFileSync(require('node:path').join(__dirname,'recomputed_tests.json'),JSON.stringify(r,null,2)+'\n');console.log(JSON.stringify({symmetry:r.symmetry,relabel:r.relabel,ladders:r.ladders,simplify:r.simplify,warp:r.warp},null,2));
