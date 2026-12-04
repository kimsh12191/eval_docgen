const {compare}=require('./m3_global_ab.cjs');
const {docs,cases}=require('./validation_pack/observations.json');
const rows=cases.map(c=>({...c,result:compare(docs[c.reference],docs[c.candidate])}));
const lookup=id=>rows.find(x=>x.id===id).result;
const tests=[];
function check(name,ok){tests.push({name,pass:!!ok});if(!ok)throw Error("failed "+name)}
const eq=(a,b)=>Math.abs(a-b)<1e-9;
check("value invariance",eq(lookup("values_only").A.score,1)&&eq(lookup("values_only").B.score,1));
check("local partition invariance",eq(lookup("local_merge").A.score,1)&&eq(lookup("local_merge").B.score,1));
check("same occupancy role swap",eq(lookup("major_swap").untyped_occupancy_iou,1)&&lookup("major_swap").A.score<.8&&lookup("major_swap").B.order_reversals>0);
check("whole table move",lookup("table_move").A.score<.8&&lookup("table_move").B.score<.8);
check("within-region reorder",eq(lookup("within_region_reorder").A.score,1)&&eq(lookup("within_region_reorder").B.score,1));
check("family order swap",lookup("family_swap").B.order_reversals>0);
const make=(regions,extra={})=>({width:100,height:100,scope:"synthetic",complete_scope:true,regions:regions.map(([role,bbox])=>({role,bbox,evidence:role})),...extra});
const z=make([["a",[10,10,30,20]],["b",[10,30,30,40]],["c",[10,50,30,60]]]);
const trans=n=>make(z.regions.map(r=>[r.role,r.bbox.map((v,i)=>v+(i%2?n:0))]));
check("global translation relative invariance",eq(compare(z,trans(10)).B.score,1)&&compare(z,trans(10)).A.score<1);
check("translation A monotonic",compare(z,trans(2)).A.score>compare(z,trans(5)).A.score&&compare(z,trans(5)).A.score>compare(z,trans(10)).A.score);
const scale=make(z.regions.map(r=>[r.role,r.bbox.map(v=>2*v)]),{width:200,height:200});
check("image resolution invariant",eq(compare(z,scale).A.score,1)&&eq(compare(z,scale).B.score,1));
check("input array order invariant",eq(compare(z,{...z,regions:[...z.regions].reverse()}).A.score,1));
check("missing role withholds main",compare(z,{...z,regions:z.regions.slice(0,2)}).A.score===null&&compare(z,{...z,regions:z.regions.slice(0,2)}).coverage.missing.length===1);
check("duplicate role withholds main",compare(z,{...z,regions:[...z.regions,z.regions[0]]}).B.score===null);
check("unknown role withholds main",compare(z,{...z,regions:z.regions.map((r,i)=>i===0?{...r,role:null}:r)}).A.score===null);
check("incomplete scope withholds main",compare(z,{...z,complete_scope:false}).A.score===null);
check("single block relative N/A",compare({...z,regions:[z.regions[0]]},{...z,regions:[z.regions[0]]}).B.score===null);
check("jitter margin avoids false reversal",compare(make([["a",[10,10,20,20]],["b",[11,30,21,40]]]),make([["a",[11,10,21,20]],["b",[10,30,20,40]]])).B.order_reversals===0);
for(const r of rows){const rev=compare(docs[r.candidate],docs[r.reference]);check("symmetric "+r.id,eq(r.result.A.score,rev.A.score)&&eq(r.result.B.score,rev.B.score));}
console.log(JSON.stringify(tests,null,2));