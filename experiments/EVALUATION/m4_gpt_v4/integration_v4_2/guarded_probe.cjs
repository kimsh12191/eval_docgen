// Guarded near-duplicate research probe; no threshold is promoted by this audit.
const E=require('../../../../skills/docgen-m4-diversity/scripts/m4_integrated_v4_2.cjs');
function guard(E,audit){
 const axes=['GA_content','GB_content','group_rand','representation','LA','LB'];
 const thresholds={GA_content:audit.t,GB_content:audit.t,group_rand:0,representation:0,LA:.05,LB:0};
 const rows=[...audit.labels,...audit.stress].map(r=>({...r,guarded:E.decision(r.d,axes,thresholds)}));
 const summary={tp:0,tn:0,fp:0,fn:0,unknown:0};
 for(const r of rows){if(r.guarded==='unknown')summary.unknown++;else if(r.guarded==='duplicate')summary[r.label?'tp':'fp']++;else summary[r.label?'fn':'tn']++}
 return {status:'exploratory_guarded_profile_not_calibrated',axes,thresholds,summary,rows};
}
module.exports=guard;
if(require.main===module){const fs=require('node:fs'),p=require('node:path');console.log(JSON.stringify(guard(E,JSON.parse(fs.readFileSync(p.join(__dirname,'audit.json'),'utf8'))),null,2))}
