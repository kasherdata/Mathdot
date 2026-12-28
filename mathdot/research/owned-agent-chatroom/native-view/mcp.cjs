"use strict";
const {dispatcher}=require("../dispatcher.cjs");
const exact=(x,k)=>x&&typeof x==="object"&&!Array.isArray(x)&&Object.keys(x).length===k.length&&k.every(y=>Object.hasOwn(x,y));
const token=x=>typeof x==="string"&&/^[a-zA-Z0-9_-]{1,40}$/.test(x);
const schema=(properties,required)=>({type:"object",properties,required,additionalProperties:false});
const tools=Object.freeze([
 {name:"owned_chat_post",description:"Post an inert message to the current owned synthetic room",inputSchema:schema({request:{type:"string",maxLength:40},kind:{enum:["text","status","question","answer","decision","progress"]},text:{type:"string",maxLength:1000}},["request","kind","text"])},
 {name:"owned_chat_read",description:"Read bounded room messages after a cursor",inputSchema:schema({after:{type:"integer",minimum:0},limit:{type:"integer",minimum:1,maximum:64}},["after","limit"])},
 {name:"owned_chat_status",description:"Read the current room sequence and advisory state",inputSchema:schema({},[])}
]);
function createMcp(client,enabled=false){
 const call=dispatcher(client);let phase=0,count=0;
 return message=>{
  const id=token(message?.id)?message.id:null;
  const err=(code,reason)=>({jsonrpc:"2.0",id,error:{code,message:reason}});
  const ok=result=>({jsonrpc:"2.0",id,result});
  if(++count>64)return err(-32600,"request_limit");
  if(exact(message,["jsonrpc","method"])&&message.jsonrpc==="2.0"&&message.method==="notifications/initialized"&&phase===1){phase=2;return null}
  if(!id||!exact(message,["jsonrpc","id","method","params"])||message.jsonrpc!=="2.0")return err(-32600,"invalid_envelope");
  if(message.method==="initialize"&&phase===0){
   let p=message.params;
   if(!exact(p,["protocolVersion","capabilities","clientInfo"])||p.protocolVersion!=="2025-06-18"||!exact(p.capabilities,[])||!exact(p.clientInfo,["name","version"])||!token(p.clientInfo.name)||!token(p.clientInfo.version))return err(-32602,"initialize_schema");
   phase=1;return ok({protocolVersion:"2025-06-18",capabilities:{tools:{}},serverInfo:{name:"mathdot-owned-chat-fixture",version:"0_1"}});
  }
  if(phase!==2)return err(-32600,"not_initialized");
  if(message.method==="tools/list"&&exact(message.params,[]))return ok({tools:enabled?JSON.parse(JSON.stringify(tools)):[]});
  if(message.method==="tools/call"){
   if(!enabled)return err(-32601,"disabled");
   let p=message.params;if(!exact(p,["name","arguments"]))return err(-32602,"tool_schema");
   const ops={owned_chat_post:"post",owned_chat_read:"read",owned_chat_status:"status"};
   if(!Object.hasOwn(ops,p.name))return err(-32601,"unknown_tool");
   let result=call({id,op:ops[p.name],args:p.arguments}).result;
   return ok({content:[{type:"text",text:JSON.stringify(result)}],isError:!result.ok});
  }
  return err(-32601,"unknown_method");
 };
}
module.exports={createMcp};
