const {chromium}=require('playwright');const fs=require('fs');
(async()=>{const jobs=JSON.parse(fs.readFileSync(process.argv[2]));const b=await chromium.launch();
for(const j of jobs){const p=await b.newPage({viewport:{width:j.w||794,height:1123}});
try{await p.goto('file://'+j.html,{waitUntil:'load'});await p.screenshot({path:j.png,fullPage:true});}catch(e){console.log('ERR',j.html,e.message)}
await p.close();}
await b.close();})();
