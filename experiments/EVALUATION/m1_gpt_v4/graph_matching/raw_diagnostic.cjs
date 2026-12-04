const fs=require('node:fs'),path=require('node:path'),{engine}=require('./run.cjs');
const E=engine(),tests=E.fixtures(),thresholds=[.25,.4,.5,.62,.8,1];
const sweep=thresholds.map(t=>{const v=tests.map(c=>({id:c.id,expected:c.expected,actual:E.audit(c.source,c.candidate,"V1_lexical",t)}));return {threshold:t,A_exact:v.filter(x=>Math.abs(x.actual.A.score-x.expected.A)<1e-9).length,B_exact:v.filter(x=>Math.abs(x.actual.B.score-x.expected.B)<1e-9).length,false_positive_A:v.filter(x=>x.actual.A.score>x.expected.A+1e-9).map(x=>x.id),false_negative_A:v.filter(x=>x.actual.A.score<x.expected.A-1e-9).map(x=>x.id)}});
const norm=s=>String(s??"").normalize("NFKC").toLowerCase().replace(/[\s._·\-]/g,"");
function project(o,mode){
const nodes=[],edges=[],roles=new Map(),groups=new Map(o.record_groups.map(g=>[g.id,g])),recs=new Map(o.records.map(r=>[r.id,r])),blocks=new Map(o.blocks.map(b=>[b.id,b])),entities=new Map(o.entities.map(e=>[e.id,e])),dedup=new Set(),excluded=[],unknown=[];
for(const f of o.fields){const x=f.observation,i=f.interpretation||{},label=x.label,typ=mode==="literal"?label:i.semantic_name||label;
if(!typ||["장번호","페이지번호","page","pagenumber"].includes(norm(typ))){excluded.push({id:f.id,reason:typ?"page_number":"missing_label_or_semantic_name"});if(!typ)unknown.push(f.id);continue}
const rec=recs.get(x.record_id),rg=groups.get(rec?.group_id),owner=entities.get(i.owner_id),block=blocks.get(rg?.block_id||x.block_id);
let roleKey,role;if(rg){roleKey="record_group:"+rg.id;role=block?.heading||"unresolved_record_group";if(!block?.heading)unknown.push(f.id)}else if(owner&&owner.interpretation?.role){roleKey="owner:"+owner.id;role=owner.interpretation.role}else {roleKey="root";role="document"}
if(rec){const key=roleKey+"|"+norm(typ);if(dedup.has(key))continue;dedup.add(key)}
if(i.status!=="resolved"||x.state==="unreadable")unknown.push(f.id);
if(!roles.has(roleKey)){const id="g"+roles.size;roles.set(roleKey,id);nodes.push({id,kind:"group",type:role,role})}
const id="f:"+f.id;nodes.push({id,kind:"field",type:typ,role,evidence_ids:x.label_evidence_ids||[],field_id:f.id});edges.push({id:"e:"+f.id,s:id,p:"belongs_to",t:roles.get(roleKey)})}
return {nodes,edges,unknown:unknown.length>0||!o.inventory_complete||!o.interpretation_complete,unknown_fields:[...new Set(unknown)],excluded}}
const saved=JSON.parse(fs.readFileSync(path.join(__dirname,'raw_diagnostic.json'),'utf8'));
const pilot=path.join(__dirname,'../../m1_validation_v2/pilot/reads');
const read=id=>JSON.parse(fs.readFileSync(path.join(pilot,id+'.json'),'utf8'));
const rows=saved.raw_projection.map(p=>{const s=project(read(p.source_id),p.mode),c=project(read(p.candidate_id),p.mode);return {form:p.form,variant:p.variant,source_id:p.source_id,candidate_id:p.candidate_id,source_pages:p.source_pages,candidate_pages:p.candidate_pages,mode:p.mode,source:s,candidate:c,methods:Object.fromEntries(E.methods.map(m=>[m,E.audit(s,c,m)]))}});
fs.writeFileSync(path.join(__dirname,'raw_recomputed.json'),JSON.stringify({sweep,raw_projection:rows},null,2));
console.log(JSON.stringify({pairs:rows.length/2,sweep},null,2));
