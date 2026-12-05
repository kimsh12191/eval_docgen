const W=require('../../../../skills/docgen-m4-diversity/scripts/m4_representation_v4_1.cjs');
function audit(E,I,W){
const labels=I.labelPairs.map(([x,y,label])=>({x,y,label,group:I.docs[x].group,d:E.compare(I,x,y).distances})),stress=I.stress.map(([x,y,label])=>({x,y,label,group:I.docs[x].group,d:E.compare(I,x,y).distances}));
const coarse=['GA_content','GB_content','group_rand','representation'],thresholds=[.025,.05,.075,.1,.125,.15,.2,.25,.3];
const classify=(r,t)=>E.decision(r.d,coarse,{GA_content:t,GB_content:t,group_rand:0,representation:0});
function conf(rows,t){let tp=0,fp=0,tn=0,fn=0,unknown=0;for(const r of rows){let s=classify(r,t);if(s==='unknown')unknown++;else if(s==='duplicate')r.label?tp++:fp++;else r.label?fn++:tn++}return {tp,fp,tn,fn,unknown,precision:tp+fp?tp/(tp+fp):null,recall:tp+fn?tp/(tp+fn):null}}
function choose(rows){return thresholds.map(t=>({t,...conf(rows,t)})).sort((a,b)=>a.fp-b.fp||b.tp-a.tp||a.t-b.t)[0].t}
const cv=[...new Set(labels.map(r=>r.group))].map(group=>{let train=labels.filter(r=>r.group!==group),test=labels.filter(r=>r.group===group),t=choose(train);return {group,t,train:conf(train,t),test:conf(test,t),rows:test.map(r=>({...r,pred:classify(r,t)}))}});
const t=choose(labels),all=conf(labels,t),sweep=thresholds.map(t=>({t,...conf(labels,t)}));
const ladderRoles=['a','b','c','d','e','f'],start=[ladderRoles],ladder=Array.from({length:6},(_,i)=>{let part=[...ladderRoles.slice(0,i).map(x=>[x]),ladderRoles.slice(i)].filter(x=>x.length);return {split:i,partition:part,...W.grouping(start,part,ladderRoles)}});
return {profile:'coarse selected-global/representation only; diagnostic, not a validated template duplicate profile',axes:coarse,labels,cv,t,all,sweep,stress:stress.map(r=>({...r,pred:classify(r,t)})),ladder};
}
module.exports=audit;if(require.main===module){const fs=require('node:fs'),E=require('../../../../skills/docgen-m4-diversity/scripts/m4_integrated_v4_2.cjs');console.log(JSON.stringify(audit(E,JSON.parse(fs.readFileSync(require('node:path').join(__dirname,'observations.json'),'utf8')),W),null,2))}
