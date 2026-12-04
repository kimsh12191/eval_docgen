// frozen reproducible runner, codec 515828a179d0d6ab2030f6210d00999ab8611cc6, engine 01c543c725c55ff8434fbc8f2b1fd198ed5420c7
const c=(()=>{const module={exports:{}};// Dependency-free RGB PNG codec (8-bit noninterlaced). Tested against source RGB PNGs.
const alphabet="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
function from64(s){s=s.replace(/\s/g,"");const out=new Uint8Array(Math.floor(s.length*3/4));let n=0;for(let i=0;i<s.length;i+=4){const v=(alphabet.indexOf(s[i])<<18)|(alphabet.indexOf(s[i+1])<<12)|((alphabet.indexOf(s[i+2])&63)<<6)|(alphabet.indexOf(s[i+3])&63);out[n++]=(v>>>16)&255;if(s[i+2]!=="=")out[n++]=(v>>>8)&255;if(s[i+3]!=="=")out[n++]=v&255;}return out.subarray(0,n);}
function to64(b){const parts=[];let s="";for(let i=0;i<b.length;i+=3){const v=(b[i]<<16)|((b[i+1]||0)<<8)|(b[i+2]||0);s+=alphabet[v>>>18]+alphabet[(v>>>12)&63]+(i+1<b.length?alphabet[(v>>>6)&63]:"=")+(i+2<b.length?alphabet[v&63]:"=");if(s.length>=16384){parts.push(s);s="";}}return parts.join("")+s;}
function cat(arr){const o=new Uint8Array(arr.reduce((s,b)=>s+b.length,0));let p=0;for(const b of arr){o.set(b,p);p+=b.length;}return o}
function reverse(v,n){let r=0;while(n--){r=r*2+(v&1);v>>>=1}return r}
function huff(lengths){const count=Array(16).fill(0),next=Array(16).fill(0),table=Array.from({length:16},()=>new Map()),codes=[];for(const l of lengths)if(l)count[l]++;let c=0;for(let i=1;i<16;i++){c=(c+count[i-1])<<1;next[i]=c}for(let i=0;i<lengths.length;i++){const l=lengths[i];if(l){const v=reverse(next[l]++,l);table[l].set(v,i);codes[i]=[v,l]}}return {table,codes}}
const LB=[3,4,5,6,7,8,9,10,11,13,15,17,19,23,27,31,35,43,51,59,67,83,99,115,131,163,195,227,258],LE=[0,0,0,0,0,0,0,0,1,1,1,1,2,2,2,2,3,3,3,3,4,4,4,4,5,5,5,5,0],DB=[1,2,3,4,5,7,9,13,17,25,33,49,65,97,129,193,257,385,513,769,1025,1537,2049,3073,4097,6145,8193,12289,16385,24577],DE=[0,0,0,0,1,1,2,2,3,3,4,4,5,5,6,6,7,7,8,8,9,9,10,10,11,11,12,12,13,13];
const fixed=huff(Array.from({length:288},(_,i)=>i<=143?8:i<=255?9:i<=279?7:8)),fd=huff(Array(32).fill(5));
function inflate(b,size){let p=16,at=0;const out=new Uint8Array(size);const get=n=>{let v=0;for(let i=0;i<n;i++){if(p>=b.length*8)throw Error("deflate EOF");v|=((b[p>>3]>>(p&7))&1)<<i;p++}return v};const sym=h=>{let v=0;for(let n=1;n<=15;n++){v|=get(1)<<(n-1);if(h.table[n].has(v))return h.table[n].get(v)}throw Error("bad huffman")};let last;
do{last=get(1);const type=get(2);if(type===0){p=(p+7)&~7;const n=get(16),inv=get(16);if((n^inv)!==65535)throw Error("bad stored block");for(let i=0;i<n;i++)out[at++]=get(8);continue}let ll=fixed,dd=fd;
if(type===2){const nl=get(5)+257,nd=get(5)+1,nc=get(4)+4,order=[16,17,18,0,8,7,9,6,10,5,11,4,12,3,13,2,14,1,15],cl=Array(19).fill(0);for(let i=0;i<nc;i++)cl[order[i]]=get(3);const ch=huff(cl),ls=[];while(ls.length<nl+nd){const c=sym(ch);if(c<16)ls.push(c);else{const n=c===16?get(2)+3:c===17?get(3)+3:get(7)+11,v=c===16?ls.at(-1):0;for(let i=0;i<n;i++)ls.push(v)}}ll=huff(ls.slice(0,nl));dd=huff(ls.slice(nl));}else if(type!==1)throw Error("bad block type");
while(true){const c=sym(ll);if(c<256){if(at>=size)throw Error("inflate overflow");out[at++]=c;continue}if(c===256)break;const j=c-257;if(j<0||j>=LB.length)throw Error("length");const len=LB[j]+get(LE[j]),k=sym(dd),dist=DB[k]+get(DE[k]);if(dist>at||at+len>size||!dist)throw Error("distance");for(let i=0;i<len;i++){out[at]=out[at-dist];at++}}}while(!last);if(at!==size)throw Error("inflate size "+at+" expected "+size);return out;}
function paeth(a,b,c){const p=a+b-c,pa=Math.abs(p-a),pb=Math.abs(p-b),pc=Math.abs(p-c);return pa<=pb&&pa<=pc?a:pb<=pc?b:c}
function decode(b){const v=new DataView(b.buffer,b.byteOffset,b.byteLength);if(v.getUint32(0)!==0x89504e47)throw Error("not PNG");const w=v.getUint32(16),h=v.getUint32(20);if(b[24]!==8||b[25]!==2||b[28]!==0)throw Error("unsupported PNG format");const parts=[];for(let i=8;i+12<=b.length;){const n=v.getUint32(i),name=String.fromCharCode(...b.subarray(i+4,i+8));if(name==="IDAT")parts.push(b.subarray(i+8,i+8+n));i+=n+12;}const row=w*3,raw=inflate(cat(parts),(row+1)*h),pixels=new Uint8Array(row*h);for(let y=0;y<h;y++){const f=raw[y*(row+1)];for(let x=0;x<row;x++){const q=y*row+x,a=x>=3?pixels[q-3]:0,u=y?pixels[q-row]:0,c=y&&x>=3?pixels[q-row-3]:0;const z=f===0?0:f===1?a:f===2?u:f===3?((a+u)>>1):f===4?paeth(a,u,c):NaN;if(!Number.isFinite(z))throw Error("bad filter");pixels[q]=(raw[y*(row+1)+1+x]+z)&255;}}return {width:w,height:h,pixels}}
function adler(b){let a=1,c=0;for(let i=0;i<b.length;i++){a+=b[i];c+=a;if(i%4096===4095){a%=65521;c%=65521}}return (((c%65521)<<16)|(a%65521))>>>0}
function u32(x){return Uint8Array.of(x>>>24,(x>>>16)&255,(x>>>8)&255,x&255)}
function deflate(b){const out=[0x78,0x01];let acc=0,n=0;function put(v,k){acc|=v<<n;n+=k;while(n>=8){out.push(acc&255);acc>>>=8;n-=8}}function emit(h,i){const [v,k]=h.codes[i];put(v,k)}put(1,1);put(1,2);const head=new Int32Array(65536);head.fill(-1);const hash=i=>((b[i]*251+b[i+1])*251+b[i+2])&65535;function update(i){if(i+2<b.length)head[hash(i)]=i}let i=0;while(i<b.length){let len=0,dist=0;if(i+2<b.length){const j=head[hash(i)];if(j>=0&&i-j<=32768){const lim=Math.min(258,b.length-i);while(len<lim&&b[j+len]===b[i+len])len++;if(len>=3)dist=i-j;}}if(len>=3){let k=LB.length-1;while(LB[k]>len)k--;emit(fixed,257+k);put(len-LB[k],LE[k]);let d=DB.length-1;while(DB[d]>dist)d--;emit(fd,d);put(dist-DB[d],DE[d]);for(let t=0;t<len;t++)update(i+t);i+=len;}else{emit(fixed,b[i]);update(i);i++;}}emit(fixed,256);if(n)out.push(acc&255);return cat([Uint8Array.from(out),u32(adler(b))]);}
const ct=Uint32Array.from({length:256},(_,i)=>{let c=i;for(let j=0;j<8;j++)c=(c&1)?0xedb88320^(c>>>1):c>>>1;return c>>>0});
function crc(b){let c=0xffffffff;for(const x of b)c=ct[(c^x)&255]^(c>>>8);return(c^0xffffffff)>>>0}
function chunk(name,b){const t=Uint8Array.from([...name].map(c=>c.charCodeAt(0))),d=cat([t,b]);return cat([u32(b.length),d,u32(crc(d))]);}
function encode(im){const w=im.width,h=im.height,row=w*3,raw=new Uint8Array((row+1)*h);for(let y=0;y<h;y++){const p=y*(row+1);raw[p]=1;for(let x=0;x<row;x++)raw[p+1+x]=(im.pixels[y*row+x]-(x>=3?im.pixels[y*row+x-3]:0))&255}return cat([Uint8Array.of(137,80,78,71,13,10,26,10),chunk("IHDR",cat([u32(w),u32(h),Uint8Array.of(8,2,0,0,0)])),chunk("IDAT",deflate(raw)),chunk("IEND",new Uint8Array(0))]);}
function clone(im){return {width:im.width,height:im.height,pixels:im.pixels.slice()}}
function fill(im,b,c=[255,255,255]){const [x0,y0,x1,y1]=b;for(let y=y0;y<y1;y++)for(let x=x0;x<x1;x++){const p=(y*im.width+x)*3;im.pixels[p]=c[0];im.pixels[p+1]=c[1];im.pixels[p+2]=c[2];}}
function paste(im,src,from,to){const [x0,y0,x1,y1]=from,[a,b,c,d]=to;for(let y=b;y<d;y++)for(let x=a;x<c;x++){const sx=x0+Math.min(x1-x0-1,Math.floor((x-a)*(x1-x0)/(c-a))),sy=y0+Math.min(y1-y0-1,Math.floor((y-b)*(y1-y0)/(d-b)));const p=(y*im.width+x)*3,q=(sy*src.width+sx)*3;im.pixels[p]=src.pixels[q];im.pixels[p+1]=src.pixels[q+1];im.pixels[p+2]=src.pixels[q+2]}}
const font={"0":["111","101","101","101","111"],"1":["010","110","010","010","111"],"2":["111","001","111","100","111"],"3":["111","001","111","001","111"],"4":["101","101","111","001","001"],"5":["111","100","111","001","111"],"6":["111","100","111","101","111"],"7":["111","001","010","010","010"],"8":["111","101","111","101","111"],"9":["111","101","111","001","111"]};
function digits(im,x,y,str,scale=2){for(let i=0;i<str.length;i++){const g=font[str[i]];for(let j=0;j<5;j++)for(let k=0;k<3;k++)if(g[j][k]==="1")fill(im,[x+i*4*scale+k*scale,y+j*scale,x+i*4*scale+(k+1)*scale,y+(j+1)*scale],[30,30,30]);}}
function execute(src,ops){const im=clone(src);for(const op of ops){if(op.type==="clear")fill(im,op.box,op.color||[255,255,255]);else if(op.type==="paste")paste(im,src,op.from,op.to);else if(op.type==="line")fill(im,op.box,[50,50,50]);else if(op.type==="digits")digits(im,op.x,op.y,op.text,op.scale||2);else throw Error("bad op")}return im}
module.exports={from64,to64,decode,encode,execute,clone};

return module.exports;})();
const engine=(()=>{const module={exports:{}};const require={main:null};function mean(a){return a.length?a.reduce((s,x)=>s+x,0)/a.length:null}

function norm(d){if(!(d.width>0&&d.height>0)||!Array.isArray(d.regions)||!d.scope)throw Error("bad page");const m=new Map(),unknown=[];for(const r of d.regions){const b=r.bbox;if(!Array.isArray(b)||b.length!==4||b.some(x=>!Number.isFinite(x))||b[0]<0||b[1]<0||b[2]>d.width||b[3]>d.height||b[0]>=b[2]||b[1]>=b[3])throw Error("bad bbox");if(!r.role||!r.evidence||m.has(r.role)){unknown.push(r.role??null);continue}m.set(r.role,[b[0]/d.width,b[1]/d.height,b[2]/d.width,b[3]/d.height])}return {m,unknown}}

function intersection(a,b){return Math.max(0,Math.min(a[2],b[2])-Math.max(a[0],b[0]))*Math.max(0,Math.min(a[3],b[3])-Math.max(a[1],b[1]))}

function area(b){return (b[2]-b[0])*(b[3]-b[1])}

function iou(a,b){const i=intersection(a,b);return i/(area(a)+area(b)-i)}

function unionIoU(a,b){const all=[...a,...b];if(!all.length)return null;const xs=[...new Set(all.flatMap(r=>[r[0],r[2]]))].sort((a,b)=>a-b),ys=[...new Set(all.flatMap(r=>[r[1],r[3]]))].sort((a,b)=>a-b);let u=0,i=0;for(let x=0;x<xs.length-1;x++)for(let y=0;y<ys.length-1;y++){const cx=(xs[x]+xs[x+1])/2,cy=(ys[y]+ys[y+1])/2,contains=r=>r[0]<=cx&&cx<=r[2]&&r[1]<=cy&&cy<=r[3],aa=a.some(contains),bb=b.some(contains),s=(xs[x+1]-xs[x])*(ys[y+1]-ys[y]);if(aa||bb)u+=s;if(aa&&bb)i+=s}return u?i/u:null}

function compare(a,b,margin=.02){if(a.scope!==b.scope)throw Error("scope mismatch");const x=norm(a),y=norm(b),keys=[...x.m.keys()].filter(k=>y.m.has(k)).sort(),missing=[...x.m.keys()].filter(k=>!y.m.has(k)),extra=[...y.m.keys()].filter(k=>!x.m.has(k)),complete=a.complete_scope===true&&b.complete_scope===true&&!x.unknown.length&&!y.unknown.length&&!missing.length&&!extra.length;const nodes=keys.map(role=>{const p=x.m.get(role),q=y.m.get(role);return {role,iou:iou(p,q),edge_mae:mean(p.map((z,i)=>Math.abs(z-q[i]))),reference:p,candidate:q}});const edges=[],relations=[];const center=p=>[(p[0]+p[2])/2,(p[1]+p[3])/2];const sign=v=>v>margin?1:v< -margin?-1:0;
for(let i=0;i<keys.length;i++)for(let j=i+1;j<keys.length;j++){const u=keys[i],v=keys[j],p=x.m.get(u),q=x.m.get(v),r=y.m.get(u),s=y.m.get(v),cp=center(p),cq=center(q),cr=center(r),cs=center(s),d=cq.map((z,k)=>z-cp[k]),e=cs.map((z,k)=>z-cr[k]);const delta=Math.max(...d.map((z,k)=>Math.abs(z-e[k])));const edgeDelta=Math.max(...p.map((z,k)=>Math.abs((q[k]-z)-(s[k]-r[k]))));edges.push({roles:[u,v],reference_vector:d,candidate_vector:e,center_delta:delta,edge_alignment_delta:edgeDelta,score:1-Math.min(1,delta)});for(let k=0;k<2;k++){const before=sign(d[k]),after=sign(e[k]);if(before||after)relations.push({roles:[u,v],axis:k?"y":"x",before,after,status:before&&after?before===after?"same":"reversed":"margin_transition"})}}
const A=mean(nodes.map(n=>n.iou)),B=mean(edges.map(n=>n.score));const strict=relations.filter(r=>r.before&&r.after);return {metric:"M3_global_ab_v4_candidate",status:complete?(nodes.length?"compared_scope":"not_applicable"):"partial",scope:a.scope,coverage:{matched:keys.length,reference:a.regions.length,candidate:b.regions.length,missing,extra,unknown_reference:x.unknown,unknown_candidate:y.unknown},A:{score:complete?A:null,conditional_score:A,worst:nodes.length?Math.min(...nodes.map(n=>n.iou)):null,mean_edge_mae:mean(nodes.map(n=>n.edge_mae)),nodes},B:{score:complete?B:null,conditional_score:B,worst:edges.length?Math.min(...edges.map(n=>n.score)):null,edge_alignment_similarity:mean(edges.map(n=>1-Math.min(1,n.edge_alignment_delta))),order_agreement:mean(strict.map(r=>Number(r.status==="same"))),order_comparable:strict.length,order_reversals:relations.filter(r=>r.status==="reversed").length,margin_transitions:relations.filter(r=>r.status==="margin_transition").length,margin,edges,relations},untyped_occupancy_iou:unionIoU([...x.m.values()],[...y.m.values()]),page_aspect_ratio:{reference:a.width/a.height,candidate:b.width/b.height}}}
module.exports={compare};
if(require.main===module){const fs=require('node:fs');const data=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));const rows=data.cases.map(c=>({...c,result:compare(data.docs[c.reference],data.docs[c.candidate])}));fs.writeFileSync(process.argv[3]||'recomputed.json',JSON.stringify({rows},null,2)+'\n');}

return module.exports;})();
const configs=[
  {
    "id": "health",
    "doc": {
      "source_path": "experiments/EVALUATION/m2_3_validation_v2/real_html_v3/native_dom/health_insurance_qualification/baseline.png",
      "blob_sha": "6cf60bf9812af5f7561b8c978fc1b66c711f706a",
      "image": "validation_pack/images/health_ref.png",
      "width": 794,
      "height": 1123,
      "scope": "3 business table regions only",
      "complete_scope": true,
      "regions": [
        {
          "role": "person",
          "evidence": "성명 / 주민등록번호",
          "bbox": [
            69,
            165,
            725,
            198
          ]
        },
        {
          "role": "history",
          "evidence": "번호 / 가입자구분 / 사업장 명칭 / 자격취득일 / 자격상실일",
          "bbox": [
            69,
            216,
            725,
            472
          ]
        },
        {
          "role": "purpose",
          "evidence": "용도",
          "bbox": [
            69,
            478,
            725,
            511
          ]
        }
      ]
    },
    "src": "experiments/EVALUATION/m3_gpt_v4/validation_pack/images/health_ref.png",
    "move": "person",
    "axis": 0,
    "delta": -12,
    "resize": "history",
    "swaps": [
      [
        "person",
        "history"
      ],
      [
        "history",
        "purpose"
      ],
      [
        "person",
        "purpose"
      ]
    ],
    "value": [
      {
        "type": "clear",
        "box": [
          490,
          256,
          576,
          276
        ]
      },
      {
        "type": "digits",
        "x": 495,
        "y": 259,
        "text": "20261205"
      }
    ],
    "line": [
      175,
      345,
      176,
      375
    ]
  },
  {
    "id": "building",
    "doc": {
      "source_path": "experiments/EVALUATION/m2_3_validation_v2/real_html_v3/native_dom/building_register/baseline.png",
      "blob_sha": "81c292dee5978b7929d1a0719c5da20f93dc6509",
      "image": "validation_pack/images/building_ref.png",
      "width": 1123,
      "height": 794,
      "scope": "5 business sections, contiguous basic-info rows grouped",
      "complete_scope": true,
      "regions": [
        {
          "role": "property",
          "evidence": "고유번호 / 대지위치",
          "bbox": [
            37,
            97,
            1086,
            156
          ]
        },
        {
          "role": "exclusive",
          "evidence": "전유부분",
          "bbox": [
            37,
            156,
            562,
            262
          ]
        },
        {
          "role": "common",
          "evidence": "공용부분",
          "bbox": [
            37,
            262,
            562,
            423
          ]
        },
        {
          "role": "owner",
          "evidence": "소유자현황",
          "bbox": [
            562,
            156,
            1086,
            325
          ]
        },
        {
          "role": "price",
          "evidence": "공동주택(아파트)가격",
          "bbox": [
            562,
            325,
            1086,
            486
          ]
        }
      ]
    },
    "src": "experiments/EVALUATION/m3_gpt_v4/validation_pack/images/building_ref.png",
    "move": "exclusive",
    "axis": 0,
    "delta": -7,
    "resize": "common",
    "swaps": [
      [
        "exclusive",
        "common"
      ],
      [
        "exclusive",
        "owner"
      ],
      [
        "common",
        "price"
      ]
    ],
    "value": [
      {
        "type": "clear",
        "box": [
          632,
          376,
          704,
          398
        ]
      },
      {
        "type": "digits",
        "x": 637,
        "y": 379,
        "text": "20261205"
      }
    ],
    "line": [
      250,
      234,
      251,
      260
    ]
  },
  {
    "id": "family",
    "doc": {
      "source_path": "experiments/EVALUATION/m2_3_validation_v2/real_html_v3/native_dom/family_relation_certificate/baseline.png",
      "blob_sha": "f5637d96513e65a1cb22b928d633d52d01076d6b",
      "image": "validation_pack/images/family_ref.png",
      "width": 794,
      "height": 1123,
      "scope": "3 business table regions, caption excluded",
      "complete_scope": true,
      "regions": [
        {
          "role": "address",
          "evidence": "등록기준지",
          "bbox": [
            58,
            146,
            736,
            181
          ]
        },
        {
          "role": "self",
          "evidence": "본인",
          "bbox": [
            58,
            201,
            736,
            269
          ]
        },
        {
          "role": "family",
          "evidence": "가족사항 / 부 / 모",
          "bbox": [
            58,
            312,
            736,
            415
          ]
        }
      ]
    },
    "src": "experiments/EVALUATION/m3_gpt_v4/validation_pack/images/family_ref.png",
    "move": "self",
    "axis": 0,
    "delta": -10,
    "resize": "family",
    "swaps": [
      [
        "address",
        "self"
      ],
      [
        "self",
        "family"
      ],
      [
        "address",
        "family"
      ]
    ],
    "value": [
      {
        "type": "clear",
        "box": [
          310,
          240,
          420,
          262
        ]
      },
      {
        "type": "digits",
        "x": 315,
        "y": 245,
        "text": "20261205"
      }
    ],
    "line": [
      280,
      236,
      281,
      268
    ]
  },
  {
    "id": "tax",
    "doc": {
      "source_path": "datasets/paired/v9/gov_tax_cert/example_x1.png",
      "blob_sha": "c5b402474805adc1638007f27cdfac4044b12561",
      "image": "images/natural/gov_tax_cert/ref.png",
      "width": 794,
      "height": 1123,
      "scope": "preselected major semantic regions: gov_tax_cert",
      "complete_scope": true,
      "regions": [
        {
          "role": "title",
          "evidence": "납세증명서",
          "bbox": [
            346,
            119,
            447,
            139
          ]
        },
        {
          "role": "issue_no",
          "evidence": "발급번호 / 처리기간",
          "bbox": [
            77,
            169,
            714,
            200
          ]
        },
        {
          "role": "person",
          "evidence": "납세자 인적사항",
          "bbox": [
            77,
            208,
            714,
            286
          ]
        },
        {
          "role": "purpose",
          "evidence": "증명서의 사용목적",
          "bbox": [
            77,
            294,
            714,
            386
          ]
        },
        {
          "role": "validity",
          "evidence": "증명서의 유효기간",
          "bbox": [
            77,
            394,
            714,
            480
          ]
        },
        {
          "role": "extension",
          "evidence": "연장·유예 내역",
          "bbox": [
            77,
            488,
            714,
            658
          ]
        },
        {
          "role": "arrears",
          "evidence": "물적납세의무 체납내역",
          "bbox": [
            77,
            666,
            714,
            796
          ]
        },
        {
          "role": "certify",
          "evidence": "국세징수법 / 증명합니다",
          "bbox": [
            90,
            819,
            711,
            875
          ]
        },
        {
          "role": "contact",
          "evidence": "담당부서 / 담당자 / 연락처",
          "bbox": [
            77,
            892,
            327,
            989
          ]
        },
        {
          "role": "authority",
          "evidence": "세무서장 / 직인",
          "bbox": [
            539,
            901,
            700,
            985
          ]
        }
      ],
      "unresolved": [],
      "notes": "주요 영역 육안 확인; 장식·모든 작은 텍스트까지 포괄하지 않음"
    },
    "src": "experiments/EVALUATION/m3_gpt_v4/expanded_v4/images/natural/gov_tax_cert/ref.png",
    "move": "contact",
    "axis": 0,
    "delta": 20,
    "resize": "extension",
    "swaps": [
      [
        "person",
        "purpose"
      ],
      [
        "extension",
        "arrears"
      ],
      [
        "purpose",
        "validity"
      ]
    ],
    "value": [
      {
        "type": "digits",
        "x": 180,
        "y": 538,
        "text": "20261205"
      }
    ],
    "line": [
      197,
      563,
      198,
      593
    ]
  },
  {
    "id": "gov",
    "doc": {
      "source_path": "datasets/paired/v9/gov_building/example_x1.png",
      "blob_sha": "6bb5940f5fd9b62810af65f964b7e0438f190ce6",
      "image": "images/natural/gov_building/ref.png",
      "width": 794,
      "height": 562,
      "scope": "preselected major semantic regions: gov_building",
      "complete_scope": true,
      "regions": [
        {
          "role": "title",
          "evidence": "일반건축물대장",
          "bbox": [
            327,
            77,
            466,
            93
          ]
        },
        {
          "role": "identity",
          "evidence": "건물ID / 고유번호 / 명칭",
          "bbox": [
            55,
            105,
            737,
            128
          ]
        },
        {
          "role": "land",
          "evidence": "대지위치 / 대지면적",
          "bbox": [
            55,
            134,
            737,
            256
          ]
        },
        {
          "role": "building",
          "evidence": "건축물 현황",
          "bbox": [
            55,
            257,
            374,
            392
          ]
        },
        {
          "role": "owner",
          "evidence": "소유자 현황",
          "bbox": [
            374,
            257,
            737,
            392
          ]
        },
        {
          "role": "certify",
          "evidence": "원본내용과 틀림없음을 증명",
          "bbox": [
            55,
            398,
            309,
            409
          ]
        },
        {
          "role": "authority",
          "evidence": "특별자치시장 / 구청장 및 인",
          "bbox": [
            60,
            466,
            421,
            500
          ]
        }
      ],
      "unresolved": [],
      "notes": "주요 영역 육안 확인; 장식·모든 작은 텍스트까지 포괄하지 않음"
    },
    "src": "experiments/EVALUATION/m3_gpt_v4/expanded_v4/images/natural/gov_building/ref.png",
    "move": "authority",
    "axis": 0,
    "delta": 40,
    "resize": "building",
    "swaps": [
      [
        "identity",
        "land"
      ],
      [
        "building",
        "owner"
      ],
      [
        "land",
        "owner"
      ]
    ],
    "value": [
      {
        "type": "digits",
        "x": 68,
        "y": 322,
        "text": "20261205",
        "scale": 1
      }
    ],
    "line": [
      75,
      337,
      76,
      352
    ]
  }
];
function runner(cfg,src,c,compare){
const bg=Array.from(src.pixels.slice(0,3)),refDoc={...cfg.doc,image:"images/controlled/"+cfg.id+"/ref.png"},roles=Object.fromEntries(refDoc.regions.map(r=>[r.role,r.bbox])),plans=[],tests=[];
const assert=(name,pass)=>{tests.push({name,pass:!!pass});if(!pass)throw Error("FAIL "+name)};
const eq=(a,b,t=1e-8)=>Math.abs(a-b)<t;
const overlap=(a,b)=>Math.max(0,Math.min(a[2],b[2])-Math.max(a[0],b[0]))*Math.max(0,Math.min(a[3],b[3])-Math.max(a[1],b[1]));
function samePixels(a,b){if(a.length!==b.length)return false;for(let i=0;i<a.length;i++)if(a[i]!==b[i])return false;return true}
if(src.width!==cfg.doc.width||src.height!==cfg.doc.height)throw Error("dimension mismatch "+cfg.id);
const make=(name,group,changed,ops,meta={})=>{const cand={...refDoc,regions:refDoc.regions.map(r=>({...r,bbox:changed[r.role]||r.bbox})),image:`images/controlled/${cfg.id}/${name}.png`};plans.push({id:cfg.id+"/"+name,group,reference:cfg.id,document:cand,ops,meta})};
const mv=roles[cfg.move];
for(let n=1;n<=4;n++){const dest=mv.map((x,i)=>x+(i%2===cfg.axis?cfg.delta*n:0));const collisions=Object.entries(roles).filter(([id,b])=>id!==cfg.move&&overlap(b,dest)>0).map(([id])=>id);assert(cfg.id+" move "+n+" no declared region collision",!collisions.length);make("move_"+n,"move",{[cfg.move]:dest},[{type:"clear",box:mv,color:bg},{type:"paste",from:mv,to:dest}],{role:cfg.move,displacement_px:cfg.delta*n,axis:cfg.axis});}
for(let n=0;n<cfg.swaps.length;n++){const [a,b]=cfg.swaps[n],p=roles[a],q=roles[b];assert(cfg.id+" swap "+n+" source disjoint",overlap(p,q)===0);make("swap_"+(n+1),"swap",{[a]:q,[b]:p},[{type:"clear",box:p,color:bg},{type:"clear",box:q,color:bg},{type:"paste",from:p,to:q},{type:"paste",from:q,to:p}],{roles:[a,b],note:"exchange destination rectangles; resize to fit, nearest neighbor; preserves union, not pure translation"});}
const rr=roles[cfg.resize],cx=(rr[0]+rr[2])/2,cy=(rr[1]+rr[3])/2;
for(let n=0;n<3;n++){const scale=[.9,.75,.5][n],w=(rr[2]-rr[0])*scale/2,h=(rr[3]-rr[1])*scale/2,p=[Math.round(cx-w),Math.round(cy-h),Math.round(cx+w),Math.round(cy+h)];make("resize_"+(n+1),"resize",{[cfg.resize]:p},[{type:"clear",box:rr,color:bg},{type:"paste",from:rr,to:p}],{role:cfg.resize,scale,center_rounding:"at most 0.5px"});}
make("value_edit","local",{},cfg.value.map(o=>o.type==="clear"?{...o,color:bg}:o),{note:"synthetic numeric glyph edit, not realistic text renderer"});
make("cell_line","local",{},[{type:"line",box:cfg.line}],{note:"internal separator stroke; not claim valid cell topology or semantic preservation"});
const results=[];
for(const plan of plans){const score=compare(refDoc,plan.document);const im=c.execute(src,plan.ops),png=c.encode(im),decoded=c.decode(png);assert(plan.id+" pixels changed",!samePixels(im.pixels,src.pixels));assert(plan.id+" encode/decode lossless",samePixels(im.pixels,decoded.pixels));results.push({...plan,result:score,bytes:png.length,png});}
const moves=results.filter(r=>r.group==="move"),sizes=results.filter(r=>r.group==="resize"),swaps=results.filter(r=>r.group==="swap"),local=results.filter(r=>r.group==="local");
assert(cfg.id+" move A and B strictly decrease",moves.every((r,i)=>i===0||(r.result.A.score<moves[i-1].result.A.score&&r.result.B.score<moves[i-1].result.B.score)));
assert(cfg.id+" resize A strictly decreases",sizes.every((r,i)=>i===0||r.result.A.score<sizes[i-1].result.A.score));
assert(cfg.id+" resize B nearly invariant",sizes.every(r=>r.result.B.score>.998));
assert(cfg.id+" resize edge alignment decreases",sizes.every((r,i)=>i===0||r.result.B.edge_alignment_similarity<sizes[i-1].result.B.edge_alignment_similarity));
assert(cfg.id+" swaps union 1 and A lower",swaps.every(r=>eq(r.result.untyped_occupancy_iou,1)&&r.result.A.score<1));
assert(cfg.id+" swaps B lower and order reversal",swaps.every(r=>r.result.B.score<1&&r.result.B.order_reversals>0));
assert(cfg.id+" local A/B invariant",local.every(r=>eq(r.result.A.score,1)&&eq(r.result.B.score,1)));
return {refDoc,results,tests};
}
module.exports={configs,c,compare:engine.compare,runner};
