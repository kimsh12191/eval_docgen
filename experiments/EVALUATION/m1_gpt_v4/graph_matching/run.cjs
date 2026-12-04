function engine(){
const norm=s=>String(s).normalize("NFKC").toLowerCase().replace(/[\s._·\-]/g,"");
const aliases=[["성명","이름","full name","name"],["계좌번호","account number","account no"],["주소","address"],["송금인","remitter","sender"],["수취인","beneficiary","recipient"],["전화","전화번호","phone","telephone"],["수량","quantity","qty"],["단가","unit price"],["합계금액","total amount"],["발급일","issue date"],["설정자","mortgagor"],["채무자","debtor"],["실명번호","identity number"],["상품명","product name"],["지급","earnings"],["공제","deductions"],["금액","amount"],["항목","item"],["전유부분","exclusive area"],["공용부분","common area"]];
const canon=new Map();for(const a of aliases)for(const s of a)canon.set(norm(s),norm(a[0]));
const canonical=s=>canon.get(norm(s))||norm(s);
function grams(s){s=norm(s);const g=new Set([...s].map(c=>"1:"+c));for(let i=0;i<s.length-1;i++)g.add("2:"+s.slice(i,i+2));return g}
function similarity(a,b){if(norm(a)===norm(b))return 1;const x=grams(a),y=grams(b);let n=0;for(const k of x)if(y.has(k))n++;return 2*n/(x.size+y.size||1)}
// Rectangular Hungarian, with one dummy per reference row; cardinality first then similarity.
function assign(left,right,weight,threshold=0.5){const n=left.length,m=right.length+n;if(!n)return [];const a=left.map(x=>[...right.map(y=>{const s=weight(x,y);return s>=threshold?-(n+1+s):1e6}),...Array(n).fill(0)]);const u=Array(n+1).fill(0),v=Array(m+1).fill(0),p=Array(m+1).fill(0),way=Array(m+1).fill(0);
for(let i=1;i<=n;i++){p[0]=i;let j0=0,min=Array(m+1).fill(Infinity),used=Array(m+1).fill(false);do{used[j0]=true;let i0=p[j0],delta=Infinity,j1=0;for(let j=1;j<=m;j++)if(!used[j]){let cur=a[i0-1][j-1]-u[i0]-v[j];if(cur<min[j]){min[j]=cur;way[j]=j0}if(min[j]<delta){delta=min[j];j1=j}}for(let j=0;j<=m;j++){if(used[j]){u[p[j]]+=delta;v[j]-=delta}else min[j]-=delta}j0=j1}while(p[j0]!==0);do{let j1=way[j0];p[j0]=p[j1];j0=j1}while(j0)}
const out=[];for(let j=1;j<=right.length;j++)if(p[j]&&a[p[j]-1][j-1]<0)out.push([left[p[j]-1].id,right[j-1].id]);return out}
function counts(tp,n,m){return {tp,fp:m-tp,fn:n-tp,score:n+m?2*tp/(n+m):null}}
const index=g=>new Map(g.nodes.map(x=>[x.id,x]));
function edgeBag(g){const by=index(g);return g.edges.map((e,i)=>({id:"e"+i,parts:[by.get(e.s).type,e.p,by.get(e.t).type],kinds:[by.get(e.s).kind,by.get(e.t).kind]}))}
function edgeMatch(g,h,pairs){const map=new Map(pairs),available=new Map();for(const e of h.edges){const k=JSON.stringify([e.s,e.p,e.t]);if(!available.has(k))available.set(k,[]);available.get(k).push(e.id)}const matches=[],missing=[];for(const e of g.edges){const k=JSON.stringify([map.get(e.s),e.p,map.get(e.t)]),a=available.get(k);if(map.has(e.s)&&map.has(e.t)&&a?.length)matches.push([e.id,a.pop()]);else missing.push(e.id)}return {matches,missing,extra:[...available.values()].flat()}}
function neigh(g,node){const by=index(g),a=[];for(const e of g.edges){if(e.s===node.id)a.push("out|"+e.p+"|"+canonical(by.get(e.t).type));if(e.t===node.id)a.push("in|"+e.p+"|"+canonical(by.get(e.s).type))}return a.sort().join(";")}
function audit(g,h,method,threshold=.62){const semantic=(a,b)=>a.kind===b.kind&&canonical(a.type)===canonical(b.type)?1:0;const exact=(a,b)=>a.kind===b.kind&&norm(a.type)===norm(b.type)?1:0;const lex=(a,b)=>a.kind===b.kind?similarity(a.type,b.type):0;const w=method==="V0_exact"?exact:method==="V1_lexical"?lex:semantic;const t=method==="V1_lexical"?threshold:1;
const lf=g.nodes.filter(n=>n.kind==="field"),rf=h.nodes.filter(n=>n.kind==="field"),ap=assign(lf,rf,w,t);let bp=[],em;
if(["V0_exact","V1_lexical","V1b_alias_bag"].includes(method)){const l=edgeBag(g),r=edgeBag(h),wedge=(a,b)=>a.kinds.join()===b.kinds.join()&&a.parts[1]===b.parts[1]?Math.min(...[0,2].map(i=>method==="V1_lexical"?similarity(a.parts[i],b.parts[i]):(method==="V0_exact"?norm(a.parts[i])===norm(b.parts[i]):canonical(a.parts[i])===canonical(b.parts[i]))?1:0)):0;const pairs=assign(l,r,wedge,t);em={matches:pairs,missing:l.filter(x=>!pairs.some(p=>p[0]===x.id)).map(x=>x.id),extra:r.filter(x=>!pairs.some(p=>p[1]===x.id)).map(x=>x.id)}}
else{const role=(a,b)=>canonical(a.role||"")===canonical(b.role||"");bp=assign(g.nodes,h.nodes,(a,b)=>semantic(a,b)?1+(role(a,b)?.1:0):0,1);if(method==="V3_neighborhood"){const L=index(g),R=index(h);const obj=p=>edgeMatch(g,h,p).matches.length;let best=obj(bp),changed=true,round=0;while(changed&&round++<20){changed=false;for(let i=0;i<bp.length;i++)for(let j=i+1;j<bp.length;j++){const [a,x]=bp[i],[b,y]=bp[j];if(!semantic(L.get(a),R.get(y))||!semantic(L.get(b),R.get(x)))continue;if(Number(role(L.get(a),R.get(x)))+Number(role(L.get(b),R.get(y)))>Number(role(L.get(a),R.get(y)))+Number(role(L.get(b),R.get(x))))continue;let q=bp.map(p=>p.slice());q[i][1]=y;q[j][1]=x;const score=obj(q);if(score>best){bp=q;best=score;changed=true}}}}em=edgeMatch(g,h,bp)}
const A=counts(ap.length,lf.length,rf.length),B=counts(em.matches.length,g.edges.length,h.edges.length);return {A,B,A_pairs:ap,B_node_pairs:bp,B_edge_pairs:em.matches,B_missing:em.missing,B_extra:em.extra,partial:!!(g.unknown||h.unknown),full_B:null}}
function graph(fields,groups){const nodes=[],edges=[];const groupIds=new Map();function role(s){if(!groupIds.has(s)){const id="g"+groupIds.size;groupIds.set(s,id);nodes.push({id,kind:"group",type:s,role:s})}return groupIds.get(s)}for(const [i,[r,t]] of fields.entries()){let gid=role(r),id="f"+i;nodes.push({id,kind:"field",type:t,role:r});edges.push({id:"e"+i,s:id,p:"belongs_to",t:gid})}return {nodes,edges}}
function fromCase(c,forms,which){const groups=Object.keys(forms[c.form]).sort((a,b)=>b.length-a.length);const list=which==="reference"?c.reference_fields:c.observed_candidate_fields;const g=graph(list.map(s=>{const r=groups.find(x=>s.startsWith(x+"/"))||s.slice(0,s.indexOf("/"));return [r,s.slice(r.length+1)]}));g.unknown=which==="candidate"&&c.unknown.length>0;return g}
function fromObservation(o){const nodes=[...o.groups.map(g=>({id:g.id,kind:"group",type:g.role,role:g.role})),...o.fields.map(f=>({id:f.id,kind:"field",type:f.type,role:f.role_path.join("/")}))];return {nodes,edges:o.schema_edges.map(e=>({id:e.id,s:e.source,p:e.predicate,t:e.target})),unknown:!o.complete||o.unknown.length>0}}
const methods=["V0_exact","V1_lexical","V1b_alias_bag","V2_endpoint","V3_neighborhood"];
function fixtures(){const out=[];function f(id,s,c,A,B,kind){out.push({id,kind,source:graph(s),candidate:graph(c),expected:{A,B}})}
const ref=[["송금인","성명"],["송금인","계좌번호"],["수취인","성명"],["수취인","계좌번호"]];
f("remit_alias",ref,[["Remitter","Full Name"],["Remitter","Account No."],["Beneficiary","Name"],["Beneficiary","Account Number"]],1,1,"alias_known");
f("remit_reorder",ref,[...ref].reverse(),1,1,"invariance");
f("remit_missing",ref,ref.slice(0,3),6/7,6/7,"missing");
f("remit_extra",ref,[...ref,["수취인","계좌번호"]],8/9,8/9,"duplicate");
f("remit_rehome",ref,[...ref.slice(0,3),["송금인","계좌번호"]],1,.75,"role_error");
f("mortgage_role",[["설정자","성명"],["설정자","실명번호"],["채무자","성명"]],[["설정자","성명"],["채무자","실명번호"],["채무자","성명"]],1,2/3,"role_error");
f("invoice_price", [["품목","Unit Price"],["품목","Quantity"]],[["품목","Total Price"],["품목","Quantity"]],.5,.5,"hard_negative");
f("period_direction",[["기간","Start Date"]],[["기간","End Date"]],0,0,"hard_negative");
f("tax_similar",[["세액","결정세액"],["세액","소득세"]],[["세액","차감징수세액"],["세액","소득세"]],.5,.5,"hard_negative");
f("unseen_alias",[["납세자","납부기한"]],[["납세자","납입마감일"]],1,1,"alias_unseen");
f("unseen_bilingual",[["수취은행","은행코드"]],[["Receiving bank","Bank routing code"]],1,1,"alias_unseen");
f("nested_alias",[["기업부담금","상품명"],["개인부담금","상품명"]],[["기업부담금","Product Name"],["개인부담금","Product Name"]],1,1,"alias_known");
f("blank_fields",ref,ref,1,1,"invariance");
f("empty_candidate",ref,[],0,0,"missing");
f("role_neg",[["송금인","계좌번호"]],[["수취인","계좌번호"]],1,0,"role_error");
f("multi_axis",[["주현","급여"],["종전","급여"],["합계","급여"]],[["주현","급여"],["종전","급여"],["합계","급여"]],1,1,"invariance");
// Both graphs have equal endpoint label bags, but one field has two roles while another is orphaned.
const s={nodes:[{id:"a",kind:"field",type:"주소",role:""},{id:"b",kind:"field",type:"주소",role:""},{id:"x",kind:"group",type:"채무자",role:"채무자"},{id:"y",kind:"group",type:"설정자",role:"설정자"}],edges:[{id:"e0",s:"a",p:"belongs_to",t:"x"},{id:"e1",s:"b",p:"belongs_to",t:"y"}]};
const c={nodes:s.nodes.map(n=>({...n})),edges:[{id:"e0",s:"a",p:"belongs_to",t:"x"},{id:"e1",s:"a",p:"belongs_to",t:"y"}]};
out.push({id:"edge_bag_false_pass",kind:"topology",source:s,candidate:c,expected:{A:1,B:.5}});
out.push({id:"ambiguous_order",kind:"invariance",source:s,candidate:{nodes:[s.nodes[1],s.nodes[0],...s.nodes.slice(2)],edges:s.edges},expected:{A:1,B:1}});
out.push({id:"edge_direction",kind:"topology",source:s,candidate:{nodes:s.nodes,edges:[{id:"e0",s:"x",p:"belongs_to",t:"a"},s.edges[1]]},expected:{A:1,B:.5}});
const d={nodes:[{id:"a",kind:"field",type:"금액",role:""},{id:"b",kind:"field",type:"금액",role:""},{id:"x",kind:"field",type:"통화",role:""},{id:"y",kind:"field",type:"단위",role:""}],edges:[{id:"e0",s:"a",p:"qualified_by",t:"x"},{id:"e1",s:"b",p:"qualified_by",t:"y"}]};
out.push({id:"qualifier_permutation",kind:"invariance",source:d,candidate:{nodes:[d.nodes[1],d.nodes[0],...d.nodes.slice(2)],edges:d.edges},expected:{A:1,B:1}});
out.push({id:"qualifier_collapse",kind:"topology",source:d,candidate:{nodes:d.nodes,edges:[d.edges[0],{id:"e1",s:"a",p:"qualified_by",t:"y"}]},expected:{A:1,B:.5}});
return out}
function run(extension,pilot,smoke,tests=fixtures()){const real=[...extension.cases,...pilot.cases.filter(c=>c.kind!=="model_generation")].map(c=>({id:c.id,kind:c.kind,source:fromCase(c,extension.forms,"reference"),candidate:fromCase(c,extension.forms,"candidate"),expected:{A:c.scores.A.low.f1,B:c.scores.B.low.f1},note:"already normalized paired observations; regression only; incomplete rows retain scoped lower probe"}));
const pay=smoke.results.map(c=>({id:c.candidate_id,kind:"record_ladder",source:fromObservation(c.source_observation),candidate:fromObservation(c.candidate_observation),expected:{A:1,B:1},instance:c.M1_B.instance.score}));
const rows=[...real,...pay,...tests].map(c=>({id:c.id,kind:c.kind,partition:real.includes(c)?"regression":pay.includes(c)?"instance_regression":"constructed",expected:c.expected,instance:c.instance??null,partial:!!(c.source.unknown||c.candidate.unknown),methods:Object.fromEntries(methods.map(m=>[m,audit(c.source,c.candidate,m)]))}));
const summary={};for(const part of ["regression","instance_regression","constructed"]){let subset=rows.filter(x=>x.partition===part);summary[part]={n:subset.length,methods:Object.fromEntries(methods.map(m=>[m,{A_exact:subset.filter(x=>Math.abs(x.methods[m].A.score-x.expected.A)<1e-9).length,B_exact:subset.filter(x=>Math.abs(x.methods[m].B.score-x.expected.B)<1e-9).length,both:subset.filter(x=>Math.abs(x.methods[m].A.score-x.expected.A)<1e-9&&Math.abs(x.methods[m].B.score-x.expected.B)<1e-9).length,MAE_A:subset.reduce((a,x)=>a+Math.abs(x.methods[m].A.score-x.expected.A),0)/subset.length,MAE_B:subset.reduce((a,x)=>a+Math.abs(x.methods[m].B.score-x.expected.B),0)/subset.length}]))}}
const invariance={};for(const m of methods){let n=0,changed=0;for(const c of [...real,...tests]){const v=audit(c.source,c.candidate,m),w=audit(c.source,{...c.candidate,nodes:[...c.candidate.nodes].reverse()},m),q=audit(c.candidate,c.source,m);n++;if(Math.abs(v.A.score-w.A.score)>1e-9||Math.abs(v.B.score-w.B.score)>1e-9||Math.abs(v.A.score-q.A.score)>1e-9||Math.abs(v.B.score-q.B.score)>1e-9)changed++}invariance[m]={n,changed}}
return {summary,invariance,rows}}
return {run,fixtures,audit,assign,aliases,methods}
}

module.exports = {engine};
if (require.main === module) {
// Run from graph_matching/ using Node.js 18+: node run.cjs
const fs=require('node:fs'); const path=require('node:path');
const read=p=>JSON.parse(fs.readFileSync(path.join(__dirname,p),'utf8'));
const E=engine();const result=E.run(read('../results/extension.json'),read('../results/visual_pilot.json'),read('../results/skill_smoke.json'),read('fixtures.json'));
fs.writeFileSync(path.join(__dirname,'recomputed.json'),JSON.stringify(result,null,2)); console.log(JSON.stringify({summary:result.summary,invariance:result.invariance},null,2));

}
