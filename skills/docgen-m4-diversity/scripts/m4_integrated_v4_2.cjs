const V=require('./m4_diversity_v4.cjs'),W=require('./m4_representation_v4_1.cjs');
const AXES=['LA','LB','LG','GA_page','GB_page','GA_content','GB_content','group_jaccard','group_rand','representation','orientation'];
const ok=x=>typeof x==='number'&&Number.isFinite(x)&&x>=0&&x<=1,mean=a=>a.length?a.reduce((s,x)=>s+x,0)/a.length:null,eps=1e-10;
function compare(I,x,y){
 const a=I.docs[x],b=I.docs[y];if(!a||!b||a.group!==b.group)throw Error('cross frozen input or missing document');
 const v=V.pair(I,x,y),w=W.compare(I,x,y),d=w.distances||{};
 const distances={LA:v.d.LA,LB:v.d.LB,LG:v.d.LG,GA_page:v.d.GA,GB_page:v.d.GB,GA_content:d.GA_content??null,GB_content:d.GB_content??null,group_jaccard:d.group??null,group_rand:w.group?.rand_disagreement??null,representation:d.representation??null,orientation:d.orientation??null};
 // Unknown category labels must not count as confirmed representation/orientation.
 for(const [axis,field] of [['representation','representation'],['orientation','orientation']])if([a,b].some(z=>Object.values(z[field]||{}).some(t=>/^(unknown|unverified|uncertain|n\/a)$/i.test(String(t)))))distances[axis]=null;
 return {x,y,gates:[a.gate,b.gate],distances,local:v.local,global:v.global,extension:{status:w.status,group:w.group,representation:w.representation,orientation:w.orientation,normalized:w.normalized,raw:w.raw}};
}
function decision(d,axes,thresholds){if(!axes.length||new Set(axes).size!==axes.length||axes.some(k=>!AXES.includes(k)||!ok(thresholds[k])))throw Error('invalid duplicate profile');const known=axes.filter(k=>ok(d[k]));if(known.some(k=>d[k]>thresholds[k]+eps))return 'distinct';return known.length===axes.length?'duplicate':'unknown'}
function summarize(I,S){
 if(!S.profile?.reason||!['natural','control'].includes(S.mode))throw Error('scope/mode required');
 const axes=S.profile.axes,exact=Object.fromEntries(axes.map(k=>[k,0]));decision({},axes,exact);
 const near=S.near_profile;if(near){if(!near.calibration_id||!near.thresholds)throw Error('explicit calibration provenance required');decision({},axes,near.thresholds)}
 const members=S.members.map((id,i)=>{const d=I.docs[id];if(!d||d.group!==S.group)throw Error('cross set input');return {id,i,sha:d.sha,gate:d.gate}});
 const eligible=members.filter(m=>m.gate==='pilot_eligible'||S.mode==='control'&&m.gate==='baseline'),rejected=members.filter(m=>m.gate==='rejected'),n=eligible.length,N=n*(n-1)/2,rows=[];
 for(let i=0;i<n;i++)for(let j=i+1;j<n;j++){const a=eligible[i],b=eligible[j],p=compare(I,a.id,b.id);rows.push({i:a.i,j:b.i,x:a.id,y:b.id,d:p.distances,exact:decision(p.distances,axes,exact),near:near?decision(p.distances,axes,near.thresholds):null})}
 const stats={};for(const k of AXES){const r=rows.filter(z=>ok(z.d[k])),full=N>0&&r.length===N;stats[k]={measured:r.length,expected:N,coverage:N?r.length/N:null,observed_mean:mean(r.map(z=>z.d[k])),mean:full?mean(r.map(z=>z.d[k])):null,nn:full?mean(eligible.map(m=>Math.min(...r.filter(z=>z.i===m.i||z.j===m.i).map(z=>z.d[k])))):null}}
 function dup(field){let yes=rows.filter(z=>z[field]==='duplicate'),no=rows.filter(z=>z[field]==='distinct'),u=N-yes.length-no.length,dm=new Set(yes.flatMap(z=>[z.i,z.j])),possible=new Set([...dm,...rows.filter(z=>z[field]==='unknown').flatMap(z=>[z.i,z.j])]);return {duplicate_pairs:yes.length,distinct_pairs:no.length,unknown_pairs:u,coverage:N?(N-u)/N:null,pair_rate:N&&!u?yes.length/N:null,member_rate:N&&!u?dm.size/n:null,pair_rate_bounds:N?[yes.length/N,(yes.length+u)/N]:null,member_rate_bounds:N?[dm.size/n,possible.size/n]:null}}
 const coverage=N?rows.filter(z=>axes.every(k=>ok(z.d[k]))).length/N:null;
 return {id:S.id,mode:S.mode,scope:S.profile.reason,score:null,status:n<2?'insufficient_eligible':coverage===1?'scoped_research':'partial',attempted:members.length,eligible:n,rejected:rejected.length,unverified:members.length-n-rejected.length,valid_yield:members.length?n/members.length:null,profile:S.profile,full_profile_coverage:coverage,stats,exact_scoped:dup('exact'),near_scoped:near?{...dup('near'),profile:near}:null,image_duplicate_member_rate:n?eligible.filter(m=>m.sha&&eligible.some(z=>z.i!==m.i&&z.sha===m.sha)).length/n:null,members,rows};
}
function run(I){return {metric_schema_version:'docgen-5-v1',metric_id:'M4_diversity_v4_2',status:'default_research',production_status:'design_pending',score:null,scope:I.scope,engine_shas:I.engine_shas,pairs:I.pairs.map(([x,y])=>compare(I,x,y)),sets:I.sets.map(s=>summarize(I,s))}}
module.exports={compare,summarize,decision,run,AXES};if(require.main===module){const fs=require('node:fs');fs.writeFileSync(process.argv[3],JSON.stringify(run(JSON.parse(fs.readFileSync(process.argv[2],'utf8'))),null,2)+'\n')}
