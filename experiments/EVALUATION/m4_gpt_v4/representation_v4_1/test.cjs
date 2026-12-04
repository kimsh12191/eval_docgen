function tests(E,I){const R=E.run(I),p=(x,y)=>R.pairs.find(r=>r.x===x&&r.y===y),T=[],c=(name,pass)=>{T.push({name,pass:!!pass});if(!pass)throw Error(name)},zero=x=>typeof x==='number'&&Math.abs(x)<1e-10;
for(const r of R.controls){c('nuisance normalized '+r.y,zero(r.distances.GA_content)&&zero(r.distances.GB_content)&&zero(r.distances.group)&&zero(r.distances.representation)&&zero(r.distances.orientation));c('page geometry detects nuisance '+r.y,r.distances.GA_page>0)}
c('health table move remains visible',p('health_ref','health_move').distances.GA_content>0&&zero(p('health_ref','health_move').distances.group));
c('health cell merge is not a representation change',zero(p('health_ref','health_merge').distances.representation));
c('building major swap remains visible',p('building_ref','building_swap').distances.GA_content>0&&zero(p('building_ref','building_swap').distances.group));
c('building within region reorder global unchanged',zero(p('building_ref','building_row_reorder').distances.GA_content));
c('employment card representation and grouping',p('emp_F','emp_R').distances.representation>0&&p('emp_F','emp_R').distances.group>0&&p('emp_F','emp_R').distances.orientation===1);
c('pay restructuring',p('pay_F','pay_R').distances.group>0&&p('pay_F','pay_R').distances.orientation===1);
c('bank split and combined amount representation',p('bank_F','bank_R').distances.group>0&&p('bank_F','bank_R').distances.representation>0);
c('building redesign group not representation',p('b2_F','b2_R').distances.group>0&&zero(p('b2_F','b2_R').distances.representation));
c('value swap distance does not imply eligibility',p('emp_F','emp_P_swap').gates[1]==='rejected'&&Object.values(p('emp_F','emp_P_swap').distances).every(x=>x===null||zero(x)));
c('missing category null',E.categories({a:'grid'},{},['a'])===null);c('invalid partition null',E.grouping([['a','a']],[['a','b']],['a','b'])===null);c('all singleton partitions zero',zero(E.grouping([['a'],['b']],[['b'],['a']],['a','b']).distance));
for(const [a,b] of [...I.pairs,...I.controlPairs]){const x=E.compare(I,a,b).distances,y=E.compare(I,b,a).distances;c('symmetric '+a+'/'+b,Object.keys(x).every(k=>x[k]===y[k]||typeof x[k]==='number'&&typeof y[k]==='number'&&Math.abs(x[k]-y[k])<1e-10))}
let bad=false;try{E.compare(I,'emp_F','bank_F')}catch{bad=true}c('cross input rejected',bad);return T}
module.exports=tests;if(require.main===module){const fs=require('node:fs'),E=require('../../../../skills/docgen-m4-diversity/scripts/m4_representation_v4_1.cjs');console.log(JSON.stringify(tests(E,JSON.parse(fs.readFileSync(require('node:path').join(__dirname,'observations.json'),'utf8'))),null,2))}
