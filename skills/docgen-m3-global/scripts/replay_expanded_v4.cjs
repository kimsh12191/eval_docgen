const fs=require('node:fs'),path=require('node:path');
const {compare}=require('./m3_global_ab.cjs');
const dir=path.resolve(__dirname,'../../../experiments/EVALUATION/m3_gpt_v4/expanded_v4');
const read=p=>JSON.parse(fs.readFileSync(path.join(dir,p),'utf8').replace(/^\uFEFF/,''));
let n=0;function check(id,a,b){if(JSON.stringify(a)!==JSON.stringify(b))throw Error('replay mismatch '+id);n++;}
const obs=read('natural_observations.json'),exp=read('natural_results.json').rows;
if(obs.cases.length!==24||exp.length!==24)throw Error('natural denominator');
for(let i=0;i<obs.cases.length;i++){const r=obs.cases[i];if(r.id!==exp[i].id)throw Error('identity mismatch');check(r.id,compare(obs.docs[r.reference],obs.docs[r.candidate]),exp[i].result);}
for(const id of ['health','building','family','tax','gov']){const p=read('controlled/'+id+'.json');if(p.rows.length!==12)throw Error('controlled denominator');for(const r of p.rows)check(r.id,compare(p.reference,r.document),r.result);}
if(n!==84)throw Error('total denominator');console.log('Active M3: '+n+'/84 exact matches');
