"use strict";
// Explicitly launched, internally owned disposable fixture only. No user paths or generic operations accepted.
const rl=require("node:readline");
const exact=(o,keys)=>o&&typeof o==="object"&&!Array.isArray(o)&&Object.keys(o).length===keys.length&&keys.every(k=>Object.hasOwn(o,k));
const number=(v,hi)=>typeof v==="number"&&Number.isFinite(v)&&v>=0&&v<=hi;
const token=v=>typeof v==="string"&&/^[a-f0-9]{32}$/.test(v);
const keySchema={type:"string",pattern:"^[a-f0-9]{32}$"};
const n=maximum=>({type:"number",minimum:0,maximum});
const schema=(properties)=>({type:"object",additionalProperties:false,properties,required:Object.keys(properties)});
const tools=[
 {name:"read_fixture_material",description:"Read current disposable fixture material, light, native revision and alias state.",inputSchema:schema({}),annotations:{readOnlyHint:true,openWorldHint:false}},
 {name:"apply_fixture_material",description:"One native transaction on fixed fixture only. Requires current native token. No save.",inputSchema:schema({token:keySchema,color:{type:"array",minItems:4,maxItems:4,items:n(1)},roughness:n(1),metallic:n(1),energy:n(16)}),annotations:{readOnlyHint:false,destructiveHint:false,openWorldHint:false}},
 {name:"undo_fixture_material",description:"Undo this fixture's single successful transaction using stock native undo. No save.",inputSchema:schema({token:keySchema}),annotations:{readOnlyHint:false,destructiveHint:false,openWorldHint:false}}
];

if(!process.send)throw Error("must be launched by fixed fixture test multiplexer");
let serial=0,waiting=null;
process.on("message",m=>{
 if(!waiting||!exact(m,["seq","data"])||m.seq!==waiting.seq)throw Error("bad broker reply");
 const w=waiting;waiting=null;w.resolve(m.data);
});
function native(op,args={}){
 if(waiting)throw Error("one request at a time");
 return new Promise(resolve=>{waiting={seq:++serial,resolve};process.send({seq:serial,op,args});});
}
function write(x){process.stdout.write(JSON.stringify(x)+"\n");}
const error=(id,code,message)=>({jsonrpc:"2.0",id,error:{code,message}});
function result(id,r){return {jsonrpc:"2.0",id,result:r};}
function content(id,r){return result(id,{content:[{type:"text",text:JSON.stringify(r)}],...(r.ok===false?{isError:true}:{})});}
let initialized=false,ready=false;
async function dispatch(q){
 const id=q?.id??null;
 if(q?.jsonrpc!=="2.0"||typeof q.method!=="string")return error(id,-32600,"invalid request");
 if(q.method==="initialize"&&Object.hasOwn(q,"id")&&!initialized&&q.params?.protocolVersion==="2025-11-25"){initialized=true;return result(id,{protocolVersion:"2025-11-25",capabilities:{tools:{}},serverInfo:{name:"mathdot-material-fixture",version:"0.1.0"}});}
 if(q.method==="notifications/initialized"&&!Object.hasOwn(q,"id")&&initialized){ready=true;return null;}
 if(!Object.hasOwn(q,"id"))return null;
 if(!ready)return error(id,-32002,"initialize first");
 if(q.method==="tools/list")return result(id,{tools});
 if(q.method!=="tools/call")return error(id,-32601,"unknown method");
 const p=q.params;
 if(!exact(p,["name","arguments"]))return error(id,-32602,"invalid params");
 const a=p.arguments;
 switch(p.name){
  case "read_fixture_material": if(!exact(a,[]))break;return content(id,await native("read"));
  case "apply_fixture_material":
   if(!exact(a,["token","color","roughness","metallic","energy"])||!token(a.token)||!Array.isArray(a.color)||a.color.length!==4||!a.color.every(x=>number(x,1))||!number(a.roughness,1)||!number(a.metallic,1)||!number(a.energy,16))break;
   return content(id,await native("apply",a));
  case "undo_fixture_material":if(!exact(a,["token"])||!token(a.token))break;return content(id,await native("undo",a));
  default:return error(id,-32601,"unknown fixture tool");
 }
 return error(id,-32602,"invalid fixture arguments");
}

(async()=>{
 try{
 const input=rl.createInterface({input:process.stdin,crlfDelay:Infinity});
 for await(const line of input){if(line.length>8192)throw Error("line bound");let q;try{q=JSON.parse(line);}catch{write(error(null,-32700,"parse error"));continue;}let r=await dispatch(q);if(r)write(r);}
 }catch(e){process.stderr.write(String(e)+"\n");process.exitCode=1;}
 finally{process.disconnect();}
})();
