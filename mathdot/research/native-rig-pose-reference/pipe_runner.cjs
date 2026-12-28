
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
if(require.main===module){
 let chunks=[],size=0,done=false;
 const finish=(result,code)=>{if(done)return;done=true;process.stdin.pause();process.stdout.write(JSON.stringify(result)+"\n",()=>process.exit(code));};
 const refuse=()=>finish({status:"REFUSED"},2);
 process.stdin.on("data",chunk=>{
  if(done)return;
  const end=chunk.indexOf(10),data=end<0?chunk:chunk.subarray(0,end);
  size+=data.length;
  if(size>MAX)return refuse();
  chunks.push(data);
  if(end>=0){
   if(end!==chunk.length-1)return refuse();
   try {finish(evaluatePayload(JSON.parse(Buffer.concat(chunks,size).toString("utf8"))),0)}catch(_){refuse()}
  }
 });
 process.stdin.on("end",()=>{if(!done)refuse()});
 process.stdin.on("error",refuse);
}
module.exports={evaluatePayload};
