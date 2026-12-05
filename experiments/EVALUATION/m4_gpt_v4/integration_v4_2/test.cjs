function test(E,I,W,audit){const R=E.run(I),T=[],c=(name,pass)=>{T.push({name,pass:!!pass});if(!pass)throw Error(name)},eq=(a,b)=>a===b||typeof a==='number'&&typeof b==='number'&&Math.abs(a-b)<1e-10,s=id=>R.sets.find(x=>x.id===id),p=(x,y)=>E.compare(I,x,y).distances;
for(const [x,y] of I.pairs){const a=p(x,y),b=p(y,x);c('symmetric '+x+'/'+y,Object.keys(a).every(k=>eq(a[k],b[k])))}
c('group Jaccard saturation exposed',p('bank_F','bank_R').group_jaccard===1&&p('b2_F','b2_R').group_jaccard===1&&p('bank_F','bank_R').group_rand<p('b2_F','b2_R').group_rand);
c('group ladder monotonic',audit.ladder.every((z,i)=>!i||z.rand_disagreement>=audit.ladder[i-1].rand_disagreement));
c('pure exact image duplicate',s('duplicates_10').exact_scoped.member_rate===1);
c('9+1 repeats',eq(s('outlier_9_1').exact_scoped.member_rate,.9));
c('two modes repeat',s('two_modes_5_5').exact_scoped.member_rate===1);
c('three signatures',s('three_distinct').exact_scoped.member_rate===0);
c('card B unavailable, representation measured',p('emp_F','emp_R').LB===null&&p('emp_F','emp_R').representation>0);
c('local-only cell change not global change',p('family_ref','family_cell_line').LB>0&&eq(p('family_ref','family_cell_line').GA_content,0));
c('coarse duplicate false positive recorded',audit.stress.some(r=>r.y==='family_cell_line'&&r.pred==='duplicate'&&r.label===0));
c('unknown cannot be duplicate',E.decision({LA:0,LB:null},['LA','LB'],{LA:0,LB:0})==='unknown');
c('observed difference can prove distinct with other axis unknown',E.decision({LA:.2,LB:null},['LA','LB'],{LA:0,LB:0})==='distinct');
c('natural defects removed from denominator',s('emp_natural').attempted===3&&s('emp_natural').rejected===1);
c('pay unknown excluded',s('pay_natural').eligible===1&&s('pay_natural').stats.LA.mean===null);
c('unverified bank excluded',s('bank_natural').eligible===0);
c('near default unset',R.sets.every(s=>s.near_scoped===null));
const base=I.sets.find(z=>z.id==='building_control'),u=E.summarize(I,base),v=E.summarize(I,{...base,members:[...base.members].reverse()});c('set permutation invariant',Object.keys(u.stats).every(k=>eq(u.stats[k].mean,v.stats[k].mean))&&eq(u.exact_scoped.member_rate,v.exact_scoped.member_rate));
let bad=false;try{E.compare(I,'emp_F','pay_F')}catch{bad=true}c('cross input rejected',bad);
bad=false;try{E.summarize(I,{...base,near_profile:{thresholds:{}}})}catch{bad=true}c('near calibration provenance required',bad);
return T}
module.exports=test;if(require.main===module){const fs=require('node:fs'),E=require('../../../../skills/docgen-m4-diversity/scripts/m4_integrated_v4_2.cjs'),W=require('../../../../skills/docgen-m4-diversity/scripts/m4_representation_v4_1.cjs'),audit=require('./audit.cjs'),I=JSON.parse(fs.readFileSync(require('node:path').join(__dirname,'observations.json'),'utf8'));console.log(JSON.stringify(test(E,I,W,audit(E,I,W)),null,2))}
