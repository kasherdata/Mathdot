import fs from "node:fs";
const manifest=JSON.parse(fs.readFileSync("manifest.json","utf8"));
const meta=JSON.parse(fs.readFileSync("native-meta.json","utf8"));
function assert(ok,msg){if(!ok)throw Error(msg)}
assert(meta.driver==="vulkan"&&meta.method==="forward_plus"&&typeof meta.device==="string"&&meta.device.length>0&&!/llvmpipe|lavapipe|software/i.test(meta.device),"physical native device required");
assert(meta.records.length===7&&meta.records.every(r=>r.repeat_exact&&r.bytes===65536),"capture repeat/size");
let totals={valid:0,unsupported:0,one:0,two:0,meanGate:0,packedMax:0,explicitMax:0,meanMax:0,hybridMax:0,idealLevelMax:0,metadataExcess:0,nearestControl:null},failures=[];
const tol={packed:.00015,explicit:2e-6,mean:.00015,hybrid:.001,level:.003,meta:1e-5};
for(const t of manifest.textures){
 let data=fs.readFileSync("native-"+t.kind+".bin"),oracle=JSON.parse(fs.readFileSync("oracle-"+t.kind+".json","utf8"));
 assert(data.length===t.count*64&&oracle.length===t.count,"capture shape "+t.kind);
 for(let i=0;i<t.count;i++){
   let a=Array.from({length:16},(_,j)=>data.readFloatLE(i*64+j*4));
   if(a.some(z=>!Number.isFinite(z))){failures.push([t.kind,i,"nonfinite"]);continue}
   let [packed,mean,hybrid,explicitW,taps,status,tv,transport,t0,t1,t2,t3,t4,t5,nearestPacked,gate]=a,q=oracle[i];
   if(!q.valid){totals.unsupported++;if(status!==1||taps!==0)failures.push([t.kind,i,"unsupported not refused",status,taps]);continue}
   totals.valid++;if(status!==0||!(taps===1||taps===2)||!(gate===0||gate===1)){failures.push([t.kind,i,"valid refused or malformed",status,taps,gate]);continue}
   totals.one+=taps===1;totals.two+=taps===2;totals.meanGate+=gate===1;
   let T=[t0,t1,t2,t3,t4,t5],x=Math.max(0,Math.min(5,q.q[2])),k=Math.floor(x),canonicalMean=k===5?T[5]:T[k]*(1-(x-k))+T[k+1]*(x-k),nativeExpected=q.w.reduce((s,w,j)=>s+w*T[j],0);
   let errors={packed:Math.abs(packed-nativeExpected),explicit:Math.abs(explicitW-nativeExpected),mean:Math.abs(mean-canonicalMean),hybrid:Math.abs(hybrid-nativeExpected),level:Math.max(...T.map((v,j)=>Math.abs(v-q.T[j]))),meta:Math.max(...T.slice(1).map((v,j)=>Math.abs(v-T[j])-t.meta[j]))};
   totals.packedMax=Math.max(totals.packedMax,errors.packed);totals.explicitMax=Math.max(totals.explicitMax,errors.explicit);totals.meanMax=Math.max(totals.meanMax,errors.mean);totals.hybridMax=Math.max(totals.hybridMax,errors.hybrid);totals.idealLevelMax=Math.max(totals.idealLevelMax,errors.level);totals.metadataExcess=Math.max(totals.metadataExcess,errors.meta);
   for(const [name,v]of Object.entries(errors))if(v>tol[name])failures.push([t.kind,i,name,v]);
   if(gate===1&&(taps!==2||Math.min(tv,transport)>.0008501))failures.push([t.kind,i,"invalid shortcut"]);
   if(t.kind==="sampler-control"){
     if(T.some((v,j)=>Math.abs(v-j%2)>1e-6))failures.push([t.kind,i,"constant mip mismatch",T]);
     if(i===7){totals.nearestControl={packedNearest:nearestPacked,nearestExpectation:q.near,linearExpected:nativeExpected};if(Math.abs(nearestPacked-q.near)<.02)failures.push([t.kind,i,"nearest negative not detected"])}
   }
 }
}
assert(totals.valid===6720&&totals.unsupported===448&&totals.nearestControl!==null,"coverage");
console.log(JSON.stringify({totals,tolerance:tol,failures:failures.slice(0,100),failureCount:failures.length},null,2));
if(failures.length)process.exitCode=1;
