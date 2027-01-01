"use strict";
// Trusted host binds one room capability to each already-authorized local pipe.
// This module knows no paths, processes, network, editor methods or command execution.
const id=x=>typeof x==="string"&&/^[a-zA-Z0-9_-]{1,40}$/.test(x);
const exact=(x,keys)=>x&&typeof x==="object"&&!Array.isArray(x)&&Object.keys(x).length===keys.length&&keys.every(k=>Object.hasOwn(x,k));
const allowed=["text","status","question","answer","decision","progress"];
function dispatcher(client){
 let count=0;
 return request=>{
  let rid=id(request?.id)?request.id:null;
  const fail=reason=>({id:rid,result:{ok:false,reason}});
  if(++count>128)return fail("request_limit");
  if(!rid||!exact(request,["id","op","args"]))return fail("envelope");
  let r=request.args,res;
  switch(request.op){
   case "post":
    if(!exact(r,["request","kind","text"])||!allowed.includes(r.kind))return fail("schema");
    res=client.post(r);break;
   case "claim": case "release":
    if(!exact(r,["request","resource","expectedRevision"]))return fail("schema");
    res=client.post({...r,kind:request.op});break;
   case "read":
    if(!exact(r,["after","limit"]))return fail("schema");
    res=client.read(r.after,r.limit);break;
   case "status":
    if(!exact(r,[]))return fail("schema");
    res=client.state();break;
   default:return fail("unknown_operation");
  }
  return {id:rid,result:res};
 };
}
module.exports={dispatcher};
