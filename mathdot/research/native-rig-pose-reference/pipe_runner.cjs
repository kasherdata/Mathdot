
"use strict";
// One newline-delimited private payload on stdin, no path/asset args or writes.
const {validate,evaluate}=require("./fit_core.cjs");
const MAX=16*1024*1024;
function evaluatePayload(payload){
 if(!payload||typeof payload!=="object"||!Number.isInteger(payload.budget)||
    payload.data?.observation_source!=="independent_native"||
    payload.data.noise_bound!==undefined)throw Error("scope");
 const train=validate(payload.data);
 if(payload.budget<2||payload.budget>train)throw Error("budget");
 return {status:"OK",metrics:evaluate(payload.data,payload.budget)};
}
const {Worker,isMainThread,parentPort,workerData}=require("node:worker_threads");
if(!isMainThread){
 try{parentPort.postMessage({result:evaluatePayload(workerData),code:0})}catch(_){parentPort.postMessage({result:{status:"REFUSED"},code:2})}
}else if(require.main===module){
 let chunks=[],size=0,done=false,worker=null;
 const timer=setTimeout(()=>finish({status:"REFUSED"},2),60000);
 function finish(result,code){if(done)return;done=true;clearTimeout(timer);process.stdin.pause();if(worker)worker.terminate().catch(()=>{});process.stdout.write(JSON.stringify(result)+"\n",()=>process.exit(code));}
 const refuse=()=>finish({status:"REFUSED"},2);
 process.stdin.on("data",chunk=>{
  if(done||worker)return;
  const end=chunk.indexOf(10),data=end<0?chunk:chunk.subarray(0,end);
  size+=data.length;if(size>MAX)return refuse();chunks.push(data);
  if(end>=0){
   if(end!==chunk.length-1)return refuse();
   try{
    const payload=JSON.parse(Buffer.concat(chunks,size).toString("utf8"));chunks=[];
    process.stdin.pause();worker=new Worker(__filename,{workerData:payload});
    worker.once("message",x=>finish(x.result,x.code));
    worker.once("error",refuse);
    worker.once("exit",()=>{if(!done)refuse()});
   }catch(_){refuse()}
  }
 });
 process.stdin.on("end",()=>{if(!done&&!worker)refuse()});
 process.stdin.on("error",refuse);
}
module.exports={evaluatePayload};
