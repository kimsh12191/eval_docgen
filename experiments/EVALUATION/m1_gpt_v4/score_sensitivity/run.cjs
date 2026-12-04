const fs=require('node:fs'),path=require('node:path'),{engine}=require('../graph_matching/run.cjs');
function experiment(E,ext,pilot,fixtures){
 const f1=(t,p,n)=>2*t+p+n?2*t/(2*t+p+n):null;
 function metrics(c){
  const f=c.score,d=c.fp+c.fn;
  if(f===null)return null;
  return {raw:f,precision:c.tp+c.fp?c.tp/(c.tp+c.fp):null,recall:c.tp+c.fn?c.tp/(c.tp+c.fn):null,ops:d,exp05:.95**d,h02:Math.min(f,.98**d),h05:Math.min(f,.95**d),h10:Math.min(f,.90**d),r05:Math.min(f,1/(1+d/19)),linear05:Math.min(f,Math.max(0,1-.05*d))};
 }
 const norm=s=>String(s).normalize("NFKC").toLowerCase().replace(/[\s._·\-]/g,"");
 const alias=new Map(E.aliases.flatMap(a=>a.map(s=>[norm(s),norm(a[0])])));
 const canon=s=>alias.get(norm(s))||norm(s);
 function project(c,list){
  const groups=Object.keys(ext.forms[c.form]).sort((a,b)=>b.length-a.length),nodes=[],edges=[],map=new Map();
  for(const [i,s] of list.entries()){
   const g=groups.find(x=>s.startsWith(x+"/"))||s.slice(0,s.indexOf("/")),t=s.slice(g.length+1);
   if(!map.has(g)){let id="g"+map.size;map.set(g,id);nodes.push({id,kind:"group",type:g,role:g})}
   const id="f"+i;nodes.push({id,kind:"field",type:t,role:g});edges.push({id:"e"+i,s:id,p:"belongs_to",t:map.get(g)});
  }
  return {nodes,edges};
 }
 function wl(g,h,depth){
  const all=[g,h];
  let colors=all.map(x=>new Map(x.nodes.map(n=>[n.id,JSON.stringify([n.kind,canon(n.type)])])));
  function intern(maps){
   const tab=new Map();
   return maps.map(m=>new Map([...m].map(([id,k])=>{if(!tab.has(k))tab.set(k,String(tab.size));return [id,tab.get(k)]})));
  }
  colors=intern(colors);
  for(let k=0;k<depth;k++){
   const next=all.map((x,i)=>{
    const nei=new Map(x.nodes.map(n=>[n.id,[]]));
    for(const e of x.edges){nei.get(e.s).push(JSON.stringify(["out",e.p,colors[i].get(e.t)]));nei.get(e.t).push(JSON.stringify(["in",e.p,colors[i].get(e.s)]))}
    return new Map(x.nodes.map(n=>[n.id,JSON.stringify([colors[i].get(n.id),nei.get(n.id).sort()])]));
   });
   colors=intern(next);
  }
  const bag=(x,i)=>[...x.nodes.map(n=>JSON.stringify(["n",colors[i].get(n.id)])),...x.edges.map(e=>JSON.stringify(["e",colors[i].get(e.s),e.p,colors[i].get(e.t)]))];
  const a=bag(g,0),b=bag(h,1),cnt=new Map();for(const s of a)cnt.set(s,(cnt.get(s)||0)+1);
  let tp=0;for(const s of b)if(cnt.get(s)>0){tp++;cnt.set(s,cnt.get(s)-1)}
  return f1(tp,b.length-tp,a.length-tp);
 }
 function structural(g,h,b){
  const out={};
  for(const k of [1,2,3]){const w=wl(g,h,k);out["wl"+k]=w;for(const a of [.25,.5,1])out["mix"+k+"_"+a]=w===null||b===null?null:(1-a)*b+a*w}
  return out;
 }
 const rows=[];
 for(const c of [...ext.cases,...pilot.cases.filter(c=>c.kind!=="model_generation")]){
  const a=c.scores.A.low,b=c.scores.B.low,g=project(c,c.reference_fields),h=project(c,c.observed_candidate_fields);
  rows.push({id:c.id,kind:c.kind,partial:c.unknown.length>0||c.id==="building_register/B16",A:metrics({...a,score:a.f1}),B_schema:{...metrics({...b,score:b.f1}),...structural(g,h,b.f1)},official_B:null});
 }
 const field=ext.ladderField.map(c=>({id:c.id,count:c.field_count,missing:c.observed_missing.length,A:metrics(c.A),B_schema:metrics(c.B_schema)}));
 const pay=ext.ladderRelation.map(c=>({id:c.id,A:c.A,B_schema:c.B_schema,B_instance:metrics({tp:c.B_instance.valid,fp:0,fn:c.B_instance.invalid,score:c.B_instance.score}),note:"instance raw is validity rate, not F1"}));
 const test=fixtures.map(c=>{const z=E.audit(c.source,c.candidate,"V3_neighborhood");return {id:c.id,kind:c.kind,expected:c.expected,A:metrics(z.A),B_schema:{...metrics(z.B),...structural(c.source,c.candidate,z.B.score)},equivalence_known:!c.kind.includes("unseen")}});
 function graph(n,ng){
  const nodes=[],edges=[];
  for(let j=0;j<ng;j++)nodes.push({id:"g"+j,kind:"group",type:"role_"+j,role:"role_"+j});
  for(let i=0;i<n;i++){const j=i%ng;nodes.push({id:"f"+i,kind:"field",type:"field_"+i,role:"role_"+j});edges.push({id:"e"+i,s:"f"+i,p:"belongs_to",t:"g"+j})}
  return {nodes,edges};
 }
 const sweep=[];
 for(const n of [10,20,41,50,100,200])for(const ng of [1,Math.min(5,n),n])for(const k of [...new Set([0,1,2,5,Math.floor(n/2),n])]){
  const g=graph(n,ng),drop=new Set(Array.from({length:k},(_,i)=>"f"+i));
  const h={nodes:g.nodes.filter(x=>!drop.has(x.id)),edges:g.edges.filter(e=>!drop.has(e.s))};
  const a=metrics({tp:n-k,fp:0,fn:k,score:f1(n-k,0,k)});
  sweep.push({n,groups:ng,k,A:a,B_schema:{...a,...structural(g,h,a.raw)}});
 }
 const perfect=test.filter(x=>x.expected.A===1&&x.expected.B===1&&x.equivalence_known);
 const regressions=rows.filter(x=>!x.partial&&x.A.raw===1&&x.B_schema.raw===1);
 const invariance={known_equivalent_fixtures:perfect.length,fixture_raw_pass:perfect.filter(x=>x.A.raw===1&&x.B_schema.raw===1).length,fixture_wl_pass:perfect.filter(x=>x.B_schema["mix3_0.5"]===1).length,fixture_hybrid_pass:perfect.filter(x=>x.A.h05===1&&x.B_schema.h05===1).length,stored_perfect:regressions.length,stored_wl_pass:regressions.filter(x=>x.B_schema["mix3_0.5"]===1).length,stored_hybrid_pass:regressions.filter(x=>x.A.h05===1&&x.B_schema.h05===1).length};
 const monotonic={};
 for(const key of ["raw","mix3_0.5","h02","h05","h10","r05","linear05"]){
  let violations=0,ties=0,total=0;
  for(const n of [10,20,41,50,100,200])for(const ng of [1,Math.min(5,n),n]){
   const r=sweep.filter(x=>x.n===n&&x.groups===ng).sort((a,b)=>a.k-b.k);
   for(let i=1;i<r.length;i++){const d=r[i].B_schema[key]-r[i-1].B_schema[key];total++;if(d>1e-10)violations++;if(Math.abs(d)<1e-10)ties++}
  }
  monotonic[key]={total,violations,ties};
 }
 return {rows,field,pay,test,sweep,invariance,monotonic};
}
const read=p=>JSON.parse(fs.readFileSync(path.join(__dirname,p),'utf8'));const result=experiment(engine(),read('../results/extension.json'),read('../results/visual_pilot.json'),read('../graph_matching/fixtures.json'));fs.writeFileSync(path.join(__dirname,'recomputed.json'),JSON.stringify(result,null,2));console.log(JSON.stringify({invariance:result.invariance,monotonic:result.monotonic},null,2));
